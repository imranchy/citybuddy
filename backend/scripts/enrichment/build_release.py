"""Merge the previous release with newly collected evidence into staging, then finalise it.

    python -m scripts.enrichment.build_release stage
    python -m scripts.enrichment.build_release finalize --approved-by "Name"

Rules: nothing is deleted, nothing is guessed, and every changed value is logged with
its old value, rule and source. Anything doubtful goes to the review queue instead.
"""

import argparse
import json
import re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from difflib import SequenceMatcher

from shapely.geometry import LineString, Point
from shapely.ops import polygonize, unary_union

from app.core.cities import get_city
from app.core.place_catalog import get_category
from scripts.enrichment import curated
from scripts.enrichment.collect_open_data import SELECTORS, load
from scripts.import_osm_places import get_address, get_description, get_localized_tag
from scripts.recovery import taxonomy
from scripts.recovery.build import DATA, DATASET_FIELDS, DIETS, OSM_LICENSE, WORSHIP, all_categories, combine, read_jsonl, write_jsonl
from scripts.recovery.duplicates import CONFIRMED, distance_metres, find_pairs
from scripts.recovery.normalize import (
    address_key, check_opening_hours, clean_text, looks_like_personal_name, match_key, normalize_address,
    normalize_website, personal_data_findings, security_findings,
)

BASE, VERSION = "2026.12.1", "2026.12.2"
SNAPSHOT = "openstreetmap_20261219"
RAW = DATA / "raw" / "open_data_20261219"
WEB = DATA / "raw" / "web_20261219"
STAGING = DATA / "staging" / VERSION
CITY = get_city("turin")
BOUNDARIES = "https://www.openstreetmap.org/ administrative boundaries, admin_level=8"
CLOSED_PREFIXES = {"disused", "abandoned", "was", "demolished", "razed", "removed"}
CLAIM_TAGS = (
    ("religion", "religion"), ("denomination", "denomination"), ("mass_times", "service_times"),
    ("service_times", "service_times"), ("wheelchair", "wheelchair"), ("toilets:wheelchair", "wheelchair_toilet"),
    ("cuisine", "cuisine"), ("fee", "fee"), ("emergency", "emergency_department"), ("drink:alcohol", "alcohol"),
)
# A tag must hold one of these to become a claim. Other values are too vague to show.
ALLOWED_VALUES = {
    "wheelchair": {"yes", "no", "limited", "designated"}, "wheelchair_toilet": {"yes", "no", "limited"},
    "fee": {"yes", "no"}, "emergency_department": {"yes", "no"}, "alcohol": {"yes", "no", "served"},
}
FOOD = {"restaurant", "cafe", "bar", "pub", "fast_food", "bakery", "ice_cream"}
# Earlier reviews kept places outside the municipality only when they matter for a visit.
WORTH_LEAVING_TURIN = {
    "museum", "attraction", "historic_site", "monument", "hospital", "railway_station", "metro_station", "airport", "viewpoint",
}
PIEDMONTESE = {"piedmontese", "piemontese", "regional"}
ITALIAN = {"italian", "pizza", "italian_pizza", "pasta", "sicilian", "sardinian", "tuscan", "roman", "emilian"}
INTERNATIONAL = {
    "chinese", "japanese", "sushi", "asian", "mexican", "indian", "american", "poke", "peruvian", "ramen", "thai", "korean",
    "turkish", "kebab", "arab", "greek", "persian", "spanish", "german", "moroccan", "lebanese", "african", "egyptian",
    "argentinian", "afghan", "brazilian", "russian", "senegalese", "colombian", "hawaiian", "swedish", "international",
    "vietnamese", "pakistani", "bangladeshi", "ethiopian", "eritrean",
}
GENERIC_WORDS = {
    "bar", "caffe", "cafe", "coffee", "ristorante", "pizzeria", "hotel", "trattoria", "osteria", "bistrot", "bistro", "pub",
    "torino", "la", "il", "lo", "le", "i", "di", "del", "della", "dell", "da", "e", "and", "the", "restaurant", "chiesa",
    "parrocchia", "giardino", "parco", "moschea", "gelateria", "farmacia", "panetteria", "pasticceria", "san", "santa", "via",
}
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
_OSM_HOURS = re.compile(r"(?:(?:Mo|Tu|We|Th|Fr|Sa|Su)(?:[-,](?:Mo|Tu|We|Th|Fr|Sa|Su))* \d\d:\d\d-\d\d:\d\d(?:; )?)+")


# --- helpers ---------------------------------------------------------------


def same_place_name(old: str, new: str) -> bool:
    """A spelling variant keeps the identity; a different name may be a new business."""

    a, b = match_key(old), match_key(new)
    if a.replace(" ", "") == b.replace(" ", ""):
        return True
    x, y = set(a.split()) - GENERIC_WORDS, set(b.split()) - GENERIC_WORDS
    if not x or not y or "ex" in x | y:
        return False
    if x <= y or y <= x:
        return True
    return SequenceMatcher(None, " ".join(sorted(x)), " ".join(sorted(y))).ratio() >= 0.85


def to_opening_hours(value: object) -> str | None:
    """schema.org hours as an OSM opening_hours string. None when any part is unclear."""

    items = value if isinstance(value, list) else [value]
    if items and all(isinstance(item, str) for item in items):
        text = "; ".join(items)
        return text if _OSM_HOURS.fullmatch(text) else None
    ranges: dict[str, set[str]] = defaultdict(set)
    for item in items:
        if not isinstance(item, dict) or item.get("validFrom") or item.get("name"):
            return None
        days = item.get("dayOfWeek") or []
        days = [str(day).rsplit("/", 1)[-1].capitalize() for day in ([days] if isinstance(days, str) else days)]
        opens, closes = str(item.get("opens") or ""), str(item.get("closes") or "")
        if not days or not set(days) <= set(DAYS) or opens == closes:
            return None
        if not all(re.fullmatch(r"\d\d:\d\d(:00)?", v) for v in (opens, closes)):
            return None
        closes = "24:00" if closes[:5] in {"00:00", "23:59"} else closes[:5]
        for day in days:
            ranges[day].add(f"{opens[:5]}-{closes}")
    rules: list[list] = []
    for number, day in enumerate(DAYS):
        hours = ",".join(sorted(ranges.get(day, ())))
        if hours and rules and rules[-1][2] == hours and rules[-1][1] == number - 1:
            rules[-1][1] = number
        elif hours:
            rules.append([number, number, hours])
    return "; ".join(
        (DAYS[a][:2] if a == b else f"{DAYS[a][:2]}-{DAYS[b][:2]}") + f" {hours}" for a, b, hours in rules
    ) or None


def municipalities() -> dict[str, object]:
    areas = {}
    for relation in load(RAW / "boundaries.json.gz")["elements"]:
        lines = [
            LineString([(g["lon"], g["lat"]) for g in member["geometry"]])
            for member in relation["members"] if member["type"] == "way" and member["role"] == "outer"
        ]
        areas[relation["tags"]["name"]] = unary_union(list(polygonize(lines)))
    return areas


def is_closed(tags: dict[str, str]) -> bool:
    for key in tags:
        prefix, _, rest = key.partition(":")
        if prefix in CLOSED_PREFIXES and rest in {"amenity", "shop", "tourism", "leisure"}:
            return True
    return tags.get("shop") == "vacant" or "(chiuso)" in tags.get("name", "").casefold()


def claims_from_tags(source_id: str, tags: dict[str, str], observed: str | None) -> list[dict]:
    claims: dict[str, dict] = {}
    for tag, kind in (*((tag, f"diet_{diet}") for tag, diet in DIETS.items()), *CLAIM_TAGS):
        value = clean_text(tags.get(tag))
        if not value or kind in claims or security_findings(value):
            continue
        if kind in ALLOWED_VALUES and value not in ALLOWED_VALUES[kind]:
            continue
        claims[kind] = {
            "claim_type": kind, "claim_value": value[:200],
            "status": "explicitly_negative" if value == "no" else "third_party_reported",
            "source": "osm", "source_ref": source_id, "source_url": f"https://www.openstreetmap.org/{source_id}",
            "evidence_excerpt": f"{tag}={value}"[:300], "observed_at": observed,
        }
    return list(claims.values())


def secondary_categories(tags: dict[str, str], primary: str) -> list[str]:
    """Extra categories that a tag states directly. Never derived from a name."""

    found = [category for category in all_categories(tags, primary) if category != primary]
    if primary in FOOD:
        cuisine = {part.strip() for part in (tags.get("cuisine") or "").split(";")}
        for key, words in (("piedmontese_cuisine", PIEDMONTESE), ("italian_cuisine", ITALIAN), ("international_cuisine", INTERNATIONAL)):
            if cuisine & words:
                found.append(key)
    if tags.get("historic") in {"castle", "palace", "manor"} or tags.get("castle_type") or tags.get("building") == "palace":
        found.append("palace_castle")
    if tags.get("heritage") or tags.get("heritage:operator"):
        found.append("cultural_heritage_site")
    if tags.get("amenity") == "place_of_worship" and (tags.get("historic") or tags.get("heritage")):
        found.append("religious_heritage_site")
    if tags.get("building") == "cathedral":
        found.append("cathedral")
    return list(dict.fromkeys(found))


def osm_values(tags: dict[str, str]) -> dict:
    """Clean place fields from one OSM object."""

    website, _ = normalize_website(tags.get("website") or tags.get("contact:website") or tags.get("url"))
    hours, operator = clean_text(tags.get("opening_hours")), clean_text(tags.get("operator"))
    values = {
        "name": clean_text(get_localized_tag(tags, "name", CITY)), "category": get_category(tags),
        "address": normalize_address(get_address(tags)), "description": clean_text(get_description(tags, CITY)),
        "website": website, "opening_hours": hours if hours and check_opening_hours(hours) == "ok" and len(hours) <= 300 else None,
        "operator": None if looks_like_personal_name(operator) else operator,
    }
    if values["category"] == "public_toilet" and not values["name"]:
        values["name"] = "Bagno pubblico"
    for field in ("description", "address", "operator"):
        if values[field] and (personal_data_findings(values[field]) or security_findings(values[field])):
            values[field] = None
    return values


def blank_place(source: str, source_id: str, url: str, licence: dict, collected: str, **values) -> dict:
    return {
        "key": f"{source}:{source_id}", "source": source, "source_id": source_id, "city": "Torino", "country_code": "IT",
        "price_level": None, "rating": None, "description": None, "address": None, "opening_hours": None, "website": None,
        "operator": None, "dietary_options": [], "claims": [], "images": [], **values,
        "sources": [{
            "source": source, "source_id": source_id, "source_url": url, **licence, "source_timestamp": None,
            "collected_at": collected, "original_values": {},
        }],
    }


def ids_in(name: str) -> set[str]:
    return {f"{e['type']}/{e['id']}" for e in load(RAW / f"{name}.json.gz")["elements"]}


def join_points(places: list[dict], counts: Counter) -> list[dict]:
    """OSM maps one point per platform or per toilet door. Visitors look for one stop or facility."""

    limits = {"tram_stop": 300, "public_toilet": 30}  # metres
    result, groups = [], defaultdict(list)
    for place in places:
        if place["category"] in limits:
            name = " ".join(w for w in match_key(place["name"]).split() if w not in {"est", "ovest", "nord", "sud", "capolinea"})
            groups[place["category"], name].append(place)
        else:
            result.append(place)
    for (category, _), members in groups.items():
        while members:
            first, rest = members[0], []
            for other in members[1:]:
                if distance_metres(first, other) <= limits[category]:
                    combine(first, other)
                    counts[f"points_joined:{category}"] += 1
                else:
                    rest.append(other)
            result.append(first)
            members = rest
    return result


# --- stage -----------------------------------------------------------------


class Stage:
    def __init__(self) -> None:
        self.log: list[dict] = []
        self.queue: list[dict] = []
        self.counts: Counter[str] = Counter()
        self.places = {p["key"]: p for p in read_jsonl(DATA / "validated" / BASE / "places.jsonl")}
        self.base_keys = set(self.places)
        self.owner = {f"{s['source']}:{s['source_id']}": key for key, p in self.places.items() for s in p["sources"]}
        self.rejected = [row["key"] for row in read_jsonl(DATA / "validated" / BASE / "rejected.jsonl")]
        self.areas = municipalities()
        self.elements, self.snapshot_time = {}, ""
        for name in (*SELECTORS, "known_places", "beyond_turin"):
            payload = load(RAW / f"{name}.json.gz")
            self.snapshot_time = max(self.snapshot_time, payload["osm3s"]["timestamp_osm_base"])
            for element in payload["elements"]:
                self.elements[f"{element['type']}/{element['id']}"] = element

    def find(self, key: str) -> dict | None:
        return self.places.get(self.owner.get(key, key))

    def change(self, place: dict, field: str, value: object, rule: str, source: str) -> None:
        old = place[field]
        if value == old:
            return
        self.log.append({
            "key": place["key"], "name": place["name"], "field": field, "original_value": old, "corrected_value": value,
            "rule": rule, "source": source,
        })
        place["sources"][0]["original_values"].setdefault(f"release_{BASE}", {}).setdefault(field, old)
        place[field] = value
        self.counts[f"changed:{field}"] += 1

    def ask(self, place: dict, issue: str, current: object, proposed: object, advice: str, url: str, priority: str = "P3") -> None:
        self.queue.append({
            "priority": priority, "key": place["key"], "name": place["name"], "category": place["category"], "issue": issue,
            "current_value": current, "proposed_value": proposed, "recommended_decision": advice, "evidence_url": url,
        })

    def add_claims(self, place: dict, claims: list[dict]) -> None:
        stored = {(c["claim_type"], c["source"], c["source_ref"]): i for i, c in enumerate(place["claims"])}
        for claim in claims:
            identity = (claim["claim_type"], claim["source"], claim["source_ref"])
            if identity in stored:
                place["claims"][stored[identity]] = claim
            else:
                stored[identity] = len(place["claims"])
                place["claims"].append(claim)
                self.counts[f"claim_added:{claim['source']}:{claim['claim_type']}"] += 1

    # OpenStreetMap: known places

    def refresh_known(self) -> None:
        for place in self.places.values():
            identifier = place["source_id"]
            url = f"https://www.openstreetmap.org/{identifier}"
            element = self.elements.get(identifier)
            tags = (element or {}).get("tags", {})
            closed = is_closed(tags)
            if closed or not get_category(tags):
                state = "reported closed" if closed else "no longer mapped as this kind of place" if element else "no longer in the source"
                self.add_claims(place, [{
                    "claim_type": "operational_status", "claim_value": state, "status": "third_party_reported", "source": "osm",
                    "source_ref": identifier, "source_url": url, "evidence_excerpt": None, "observed_at": self.snapshot_time,
                }])
                self.ask(place, "may_be_closed", "listed as open", state, "remove" if closed else "check, then remove", url, "P1")
                continue
            new, observed = osm_values(tags), element["timestamp"]
            source = next(s for s in place["sources"] if s["source_id"] == identifier)
            source["original_values"][SNAPSHOT] = {
                **{f: tags[f] for f in ("name", "opening_hours") if tags.get(f)}, "category": new["category"],
                "address": new["address"], "website": tags.get("website") or tags.get("contact:website"),
            }
            source["source_timestamp"], source["collected_at"] = observed, self.snapshot_time
            renamed = new["name"] and new["name"] != place["name"]
            if renamed and identifier not in curated.SAME_PLACE_RENAMED and not same_place_name(place["name"], new["name"]):
                self.ask(place, "source_shows_another_business", place["name"], f"{new['name']} ({new['category']})",
                         "replace after checking", url, "P1")
                continue
            if renamed:
                self.change(place, "name", new["name"], "newer spelling or name in the same source record", url)
            extra = secondary_categories(tags, new["category"])
            if new["category"] != place["category"] and place["category"] not in extra:
                old = place["category"]
                self.change(place, "category", new["category"], "category changed in the same source record", url)
                place["categories"] = [new["category"], *(c for c in place["categories"] if c not in (new["category"], old))]
            for field in ("opening_hours", "website", "address"):
                if new[field] and not place[field]:
                    self.change(place, field, new[field], "gap filled from the same source record", url)
                elif new[field] and not (field == "address" and len(new[field]) < len(place[field])):
                    self.change(place, field, new[field], "newer value in the same source record", url)
            if new["description"] and (not place["description"] or place["description"].startswith("Offers ")):
                self.change(place, "description", new["description"], "derived from the current cuisine or description tag", url)
            if new["operator"] and not place["operator"]:
                self.change(place, "operator", new["operator"], "gap filled from the same source record", url)
            claims = claims_from_tags(identifier, tags, observed)
            stated = {claim["claim_type"] for claim in claims}
            for claim in place["claims"]:
                stale = claim["source"] == "osm" and claim["source_ref"] == identifier and claim["claim_type"] not in stated
                if stale and claim["status"] != "unverified":
                    claim["status"] = "unverified"
                    self.counts["claim_no_longer_in_source"] += 1
            self.add_claims(place, claims)
            options = set(place["dietary_options"])
            for tag, diet in DIETS.items():
                if tags.get(tag) in {"yes", "only"}:
                    options.add(diet)
                elif tags.get(tag):
                    options.discard(diet)
            self.change(place, "dietary_options", sorted(options), "dietary tags of the same source record", url)
            place["categories"] += [c for c in secondary_categories(tags, place["category"]) if c not in place["categories"]]

    def town(self, place: dict) -> str | None:
        point = Point(place["longitude"], place["latitude"])
        return next((name for name, area in self.areas.items() if area.contains(point)), None)

    def assign_towns(self) -> None:
        for place in self.places.values():
            town = self.town(place)
            if town and town != place["city"]:
                self.change(place, "city", town, "the point lies inside this municipality's boundary", BOUNDARIES)

    # OpenStreetMap: new places

    def skip_reason(self, identifier: str, tags: dict, values: dict, town: str | None) -> str | None:
        category, by_hand = values["category"], identifier in curated.BEYOND_TURIN
        if category is None or not values["name"] or is_closed(tags):
            return "no supported category, name or current status"
        other_faith = category in WORSHIP and tags.get("religion") not in (None, "christian")
        if town != "Torino" and not by_hand and category not in WORTH_LEAVING_TURIN and not other_faith:
            return "outside the municipality and not a visitor destination"
        if category == "arts_centre" and not (values["website"] or tags.get("wikidata")):
            return "social club or centre without any reference"
        if tags.get("access") in {"private", "no"} or (category in WORSHIP and not tags.get("religion")):
            return "private, or worship without a stated religion"
        if security_findings(json.dumps(tags, ensure_ascii=False)):
            return "security hint"
        if looks_like_personal_name(values["name"]) and category in {"arts_centre", "tourist_apartment"}:
            return "name may be a private person"
        return None

    def new_from_osm(self) -> list[dict]:
        found, beyond = [], ids_in("beyond_turin")
        for identifier, element in sorted(self.elements.items()):
            if f"osm:{identifier}" in self.owner or f"osm:{identifier}" in self.rejected:
                continue
            if identifier in beyond and identifier not in curated.BEYOND_TURIN:
                continue
            tags, point = element.get("tags", {}), element.get("center") or element
            values = osm_values(tags)
            place = blank_place(
                "osm", identifier, f"https://www.openstreetmap.org/{identifier}", OSM_LICENSE, self.snapshot_time,
                latitude=point.get("lat"), longitude=point.get("lon"), **values,
            )
            town = curated.BEYOND_TURIN.get(identifier) or self.town(place)
            if reason := self.skip_reason(identifier, tags, values, town):
                self.counts[f"candidate_skipped:{reason}"] += 1
                continue
            place["city"] = town
            place["categories"] = [values["category"], *secondary_categories(tags, values["category"])]
            if identifier in curated.DAY_TRIPS:
                place["categories"].append("day_trip")
            place["claims"] = claims_from_tags(identifier, tags, element["timestamp"])
            place["dietary_options"] = sorted(diet for tag, diet in DIETS.items() if tags.get(tag) in {"yes", "only"})
            place["sources"][0] |= {
                "source_timestamp": element["timestamp"],
                "original_values": {SNAPSHOT: {f: tags[f] for f in ("name", "opening_hours", "website", "cuisine") if f in tags}},
            }
            found.append(place)
        return join_points(found, self.counts)

    # Official pages

    def new_from_official_pages(self) -> list[dict]:
        collected, found = f"{curated.CHECKED_ON}T22:00:00+00:00", []
        fields = ("name", "category", "description", "address", "latitude", "longitude", "opening_hours", "website", "dietary_options")
        for item in curated.NEW_PLACES:
            licence = {"attribution": item["attribution"], "license": item["license"]}
            place = blank_place(item["source"], item["source_id"], item["source_url"], licence, collected, **{f: item[f] for f in fields})
            place["categories"] = [item["category"], *item["categories"]]
            place["claims"] = [{
                "claim_type": kind, "claim_value": value, "status": status, "source": item["source"], "source_ref": item["source_url"],
                "source_url": item["source_url"], "evidence_excerpt": excerpt, "observed_at": collected,
            } for kind, value, status, excerpt in item["claims"]]
            original = {"official_page_20261219": {f: item[f] for f in ("name", "address", "opening_hours")}}
            if item.get("geocoded"):
                original["coordinates"] = "geocoded from the stated address with OpenStreetMap Nominatim (ODbL-1.0)"
            place["sources"][0]["original_values"] = original
            found.append(place)
        for page in read_jsonl(WEB / "turismo_torino.jsonl"):
            slug = page["url"].rsplit("/", 1)[-1]
            if slug not in curated.TOURISM_BOARD_PLACES or page["status"] != "read":
                continue
            name, category = curated.TOURISM_BOARD_PLACES[slug]
            data = next(o for o in page["objects"] if o.get("address"))
            latitude, longitude = curated.GEOCODED.get(slug) or (data["geo"]["latitude"], data["geo"]["longitude"])
            street = clean_text(data["address"].get("streetAddress", "").replace(",", ""))
            place = blank_place(
                "turismo_torino", slug[:100], page["url"],
                {"attribution": "Turismo Torino e Provincia", "license": "Facts only, no text copied"}, page["collected_at"],
                name=name, category=category, categories=[category], address=street, latitude=float(latitude), longitude=float(longitude),
                opening_hours=to_opening_hours(data.get("openingHoursSpecification") or []), website=page["url"],
                city=clean_text(data["address"].get("addressLocality")) or "Torino",
            )
            place["sources"][0]["original_values"] = {"official_page_20261219": {"name": page["title"], "address": street}}
            found.append(place)
        return found

    def claim(self, place: dict, kind: str, value: str, status: str, source: str, url: str, excerpt: str | None, observed: str,
              verified_by: str | None = None) -> None:
        row = {
            "claim_type": kind, "claim_value": value, "status": status, "source": source, "source_ref": url, "source_url": url,
            "evidence_excerpt": excerpt, "observed_at": observed,
        }
        if verified_by:
            row |= {"verified_by": verified_by, "verified_at": observed}
        self.add_claims(place, [row])
        for other in place["claims"]:
            if other["claim_type"] != kind or other is row or other["status"] == "unverified":
                continue
            if (other["claim_value"] == "no") != (value == "no"):
                self.ask(place, f"sources_disagree:{kind}", f"{other['source']}: {other['claim_value']}", f"{source}: {value}",
                         "trust the business; ask it when in doubt", url, "P2")

    def add_official_statements(self) -> None:
        pages = {row["key"].removeprefix("osm:"): row for row in read_jsonl(WEB / "osm_sites.jsonl")}
        stronger = defaultdict(set)
        for group in (curated.BUSINESS_STATES_ONLY, curated.BUSINESS_STATES_NO):
            for topic, identifiers in group.items():
                stronger[topic] |= set(identifiers.split())
        for group, value, status in (
            (curated.BUSINESS_STATES, "yes", "business_confirmed"), (curated.BUSINESS_STATES_ONLY, "only", "business_confirmed"),
            (curated.BUSINESS_STATES_LIMITED, "limited", "partial"), (curated.BUSINESS_STATES_NO, "no", "explicitly_negative"),
        ):
            for topic, identifiers in group.items():
                for identifier in identifiers.split():
                    place = self.find(f"osm:{identifier}")
                    if place is None:
                        self.counts["official_statement_without_place"] += 1
                        continue
                    if value == "yes" and identifier in stronger[topic]:
                        continue
                    statement = next(s for s in pages[identifier]["statements"] if s["topic"] == topic)
                    kind = "wheelchair" if topic == "wheelchair" else f"diet_{topic}"
                    self.claim(place, kind, value, status, "official_website", statement["url"], statement["excerpt"][:240],
                               pages[identifier]["checked_at"])
                    if (topic, value) == ("vegan", "only"):
                        self.claim(place, "diet_vegetarian", "yes", status, "official_website", statement["url"],
                                   "Follows from the fully vegan offer", pages[identifier]["checked_at"])
                    if topic != "wheelchair":
                        options = set(place["dietary_options"])
                        if value == "no":
                            options.discard(topic)
                        else:
                            options |= {topic, *(["vegetarian"] if (topic, value) == ("vegan", "only") else [])}
                        self.change(place, "dietary_options", sorted(options), "stated on the website of the business", statement["url"])
        for key, kind, value, extra in curated.EXTRA_CLAIMS:
            self.claim(self.find(key), kind, value, extra["status"], extra["source"], extra["source_url"], extra["evidence_excerpt"],
                       f"{curated.CHECKED_ON}T22:00:00+00:00", extra.get("verified_by"))
        page_of = {key: extra["source_url"] for key, _, _, extra in reversed(curated.EXTRA_CLAIMS)}
        for key, diets in curated.EXTRA_DIETS.items():
            place = self.find(key)
            self.change(place, "dietary_options", sorted({*place["dietary_options"], *diets}),
                        "stated by the business, the supervising authority or a named publication", page_of[key])
        for key, text in curated.EXTRA_TEXT.items():
            self.change(self.find(key), "description", text, "written from the official page", page_of[key])

    def add_business_details(self) -> None:
        for page in read_jsonl(WEB / "osm_sites.jsonl"):
            place = self.find(page["key"])
            if page["status"] != "read" or place is None:
                continue
            here = []
            for item in page.get("business", []):
                address = item.get("address")
                address = address[0] if isinstance(address, list) and address else address
                if not isinstance(address, dict) or not address.get("streetAddress"):
                    continue
                town = match_key(address.get("addressLocality")).replace("turin", "torino").replace("torinoo", "torino")
                if town == match_key(place["city"]):
                    here.append((re.sub(r"\s*,\s*", " ", clean_text(address["streetAddress"])), item))
            if len({match_key(street) for street, _ in here}) != 1:  # none, or several branches
                continue
            street, item = here[0]
            ours, theirs = address_key(place["address"]), address_key(street)
            if ours and theirs and not set(ours[0].split()[1:]) & set(theirs[0].split()):
                self.counts["official_page_for_another_address"] += 1
                continue
            usable = any(ch.isdigit() for ch in street) and not re.match(r"\d", street) and len(street) <= 80
            if not place["address"] and usable and not personal_data_findings(street):
                self.change(place, "address", street.title() if street.isupper() else street, "stated on the website of the business", page["url"])
            hours = to_opening_hours(item.get("openingHoursSpecification") or item.get("openingHours") or [])
            if not hours or check_opening_hours(hours) != "ok":
                continue
            if not place["opening_hours"]:
                self.change(place, "opening_hours", hours, "stated on the website of the business", page["url"])
            elif place["opening_hours"].replace(" ", "") != hours.replace(" ", ""):
                self.ask(place, "opening_hours_differ_from_official_site", place["opening_hours"], hours,
                         "use the official hours after checking", page["url"])

    def tidy(self) -> None:
        for place in self.places.values():
            for field in ("name", "address", "description", "opening_hours", "website", "operator"):
                if place[field]:
                    cleaned = clean_text(re.sub("[\u200b-\u200f\u2060\ufeff\u00ad]", " ", place[field]))
                    self.change(place, field, cleaned, "invisible characters and repeated spaces removed", "formatting rule")

    def flag_websites(self) -> None:
        for key, reason in curated.HALAL_LEADS.items():
            place = self.find(key)
            self.ask(place, "halal_status_unconfirmed", "unknown", reason, "ask the business", place["sources"][0]["source_url"], "P2")
        for page in read_jsonl(WEB / "osm_sites.jsonl"):
            place, reason = self.find(page["key"]), page.get("reason") or ""
            if place and page["status"] == "failed" and ("could not be resolved" in reason or "404" in reason):
                self.ask(place, "website_not_reachable", page["url"], reason, "look for a current website", page["url"], "P4")

    # Merging

    def add_new(self, candidates: list[dict]) -> list[dict]:
        """Attach identical records, hold doubtful ones, add the rest."""

        by_key = {record["key"]: record for record in (*self.places.values(), *candidates)}
        report, held, merged = [], set(), {}
        for pair in find_pairs(list(by_key.values()), taxonomy.group_of()):  # strongest first
            if pair.first in self.base_keys and pair.second in self.base_keys:
                continue  # decided in the previous release
            kept, other = (pair.second, pair.first) if pair.second in self.base_keys else (pair.first, pair.second)
            kept, other = merged.get(kept, kept), merged.get(other, other)
            if kept == other or other in self.base_keys or kept in held:
                continue
            a, b = by_key[kept], by_key[other]
            decision = "merge" if pair.classification == CONFIRMED else "hold new record"
            if decision == "merge":
                combine(a, b)
                merged[other] = kept
                flagged = [c for c in a["claims"] if c["claim_type"] == "operational_status"]
                if flagged:  # the source only replaced its object, so the place still exists
                    a["claims"] = [c for c in a["claims"] if c["claim_type"] != "operational_status"]
                    self.queue = [row for row in self.queue if (row["key"], row["issue"]) != (kept, "may_be_closed")]
                    self.counts["source_object_replaced"] += 1
            elif other not in held:
                held.add(other)
                self.ask(b, "possible_duplicate_not_added", f"not in the database; close to {kept} ({a['name']})", b["name"],
                         "add or merge after checking", b["sources"][0]["source_url"])
            report.append({
                "decision": decision, "classification": pair.classification, "kept_key": kept, "kept_name": a["name"],
                "other_key": other, "other_name": b["name"], "kept_category": a["category"], "other_category": b["category"],
                "distance_metres": pair.distance_metres, "name_similarity": pair.name_similarity, "reason": pair.reason,
            })
        for record in candidates:
            if record["key"] in held:
                continue
            if record["key"] not in merged:
                self.places[record["key"]] = record
                self.counts[f"added:{record['category']}"] += 1
            for source in record["sources"]:
                self.owner[f"{source['source']}:{source['source_id']}"] = merged.get(record["key"], record["key"])
        return report

    def visitor_information(self) -> list[dict]:
        rows, today = [], date.fromisoformat(curated.CHECKED_ON)
        base = {"place_key": None, "attribution": None, "collected_at": f"{curated.CHECKED_ON}T22:00:00+00:00"}
        for page in read_jsonl(WEB / "turismo_torino.jsonl"):
            event = next((o for o in page.get("objects", []) if o.get("startDate") and o.get("endDate")), None)
            if page["kind"] != "event" or not event or event["endDate"][:10] < today.isoformat():
                continue
            slug = page["url"].rsplit("/", 1)[-1]
            category = (
                "exhibition" if slug in curated.EXHIBITIONS else "concert" if slug in curated.CONCERTS
                else "festival" if slug in curated.FESTIVALS else "cultural_activity"
            )
            rows.append({
                **base, "kind": "event", "title": clean_text(event["name"]), "category_key": category, "details": {},
                "valid_from": event["startDate"][:10], "valid_to": event["endDate"][:10], "check_again_after": event["endDate"][:10],
                "source": "turismo_torino", "source_ref": page["url"], "source_url": page["url"],
                "attribution": "Turismo Torino e Provincia", "collected_at": page["collected_at"],
            })
        for item in curated.EXTRA_INFORMATION:
            rows.append({
                **base, **item, "check_again_after": item["valid_to"] or (today + timedelta(days=90)).isoformat(),
                "source": "official_website", "source_ref": f"{item['source_url']}#{match_key(item['title']).replace(' ', '-')}"[:500],
            })
        return rows


# --- commands --------------------------------------------------------------


def stage() -> dict:
    work = Stage()
    work.refresh_known()
    duplicates = work.add_new([*work.new_from_official_pages(), *work.new_from_osm()])
    work.assign_towns()
    work.add_official_statements()
    work.add_business_details()
    work.tidy()
    work.flag_websites()
    places = [{field: place[field] for field in DATASET_FIELDS} for _, place in sorted(work.places.items())]
    write_jsonl(STAGING / "places.jsonl", places)
    write_jsonl(STAGING / "visitor_information.jsonl", work.visitor_information())
    write_jsonl(STAGING / "transformations.jsonl", work.log)
    write_jsonl(STAGING / "review_queue.jsonl", work.queue)
    write_jsonl(STAGING / "duplicates.jsonl", duplicates)
    write_jsonl(STAGING / "rejected.jsonl", [{"key": key} for key in work.rejected])
    summary = {
        "places_before": len(work.base_keys), "places": len(places), "source_snapshot": work.snapshot_time,
        "counts": dict(sorted(work.counts.items())), "review_queue": dict(Counter(row["issue"] for row in work.queue)),
        "duplicates": dict(Counter(row["decision"] for row in duplicates)),
    }
    (STAGING / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    return summary


def finalize(approved_by: str) -> dict:
    data = {name: read_jsonl(STAGING / f"{name}.jsonl") for name in ("places", "visitor_information", "rejected")}
    return publish(data, VERSION, BASE, approved_by)


def publish(data: dict[str, list[dict]], version: str, based_on: str, approved_by: str) -> dict:
    """Refuses to write a release while any critical data-quality check fails."""

    from scripts.enrichment import quality

    result = quality.validate(data["places"], data["visitor_information"])
    if result["critical_failures"]:
        raise SystemExit(f"Not released. Critical checks failed: {result['critical_failures']}")
    output = DATA / "validated" / version
    data["categories"] = [
        {field: item[field] for field in ("key", "parent_key", "labels", "is_assignable", "in_core_scope")} for item in taxonomy.categories()
    ]
    files = {f"{name}.jsonl": write_jsonl(output / f"{name}.jsonl", rows) for name, rows in data.items()}
    places = data["places"]
    manifest = {
        "version": version, "based_on": based_on, "approved_by": approved_by,
        "approved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "test_only": False, "files": files,
        "counts": {
            "places": len(places), "rejected": len(data["rejected"]), "merged_away": sum(len(p["sources"]) - 1 for p in places),
            "images": sum(len(p["images"]) for p in places), "claims": sum(len(p["claims"]) for p in places),
            "visitor_information": len(data["visitor_information"]),
        },
        "quality_checks": {"passed": result["passed"], "failed_non_blocking": result["warnings"]},
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("stage")
    commands.add_parser("finalize").add_argument("--approved-by", required=True)
    arguments = parser.parse_args()
    result = stage() if arguments.command == "stage" else finalize(arguments.approved_by)
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
