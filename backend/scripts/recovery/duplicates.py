"""Conservative, explainable duplicate detection. It proposes; it never merges."""

from collections import defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher
from itertools import combinations
from math import asin, cos, floor, radians, sin, sqrt
from urllib.parse import urlsplit

from scripts.recovery.normalize import compare_addresses, match_key

CONFIRMED, PROBABLE, AMBIGUOUS = "confirmed", "high_confidence_probable", "ambiguous"
STRENGTH = {CONFIRMED: 3, PROBABLE: 2, AMBIGUOUS: 1}
SEARCH_METRES = 300
# Names that describe a type of place rather than identify one.
GENERIC_NAMES = {
    match_key(name) for name in (
        "Giardino pubblico", "Parco giochi", "Area giochi", "Giardino", "Parco", "Campo da calcio", "Bar", "Pizzeria",
        "Kebab", "Cappella", "Chiesa", "Mercato", "Piscina", "Palestra", "Biblioteca", "Madonnina", "Monumento ai caduti",
        "Lapide", "Area cani", "Bagno pubblico", "Farmacia", "Gelateria", "Panetteria", "Pasticceria", "Polizia Locale", "Biglietteria", "Ludoteca", "Sala del Regno dei Testimoni di Geova", "Bocciofila",
    )
}
_SIDES = {"nord", "sud", "est", "ovest", "north", "south", "east", "west", "destra", "sinistra"}


@dataclass(frozen=True, slots=True)
class PairMatch:
    first: str
    second: str
    classification: str
    distance_metres: float
    name_similarity: float
    address_match: str
    same_website: bool
    same_category: bool
    reason: str


def distance_metres(a: dict, b: dict) -> float:
    lat1, lon1, lat2, lon2 = (radians(v) for v in (a["latitude"], a["longitude"], b["latitude"], b["longitude"]))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * 6_371_008.8 * asin(sqrt(h))


def _distinguishing_words(name: str) -> set[str]:
    """Words whose difference means two places, such as "Via Roma 13" and "Via Roma 15"."""

    return {word for word in name.split() if word in _SIDES or any(char.isdigit() for char in word)}


def _website_key(url: str | None) -> str | None:
    if not url:
        return None
    parts = urlsplit(url)
    path = parts.path.rstrip("/")
    return f"{(parts.hostname or '').removeprefix('www.')}{path}?{parts.query}".casefold()


def classify_pair(a: dict, b: dict, groups: dict[str, str]) -> PairMatch | None:
    metres = distance_metres(a, b)
    if metres > SEARCH_METRES:
        return None
    name_a, name_b = match_key(a["name"]), match_key(b["name"])
    similarity = 1.0 if name_a == name_b else SequenceMatcher(None, name_a, name_b).ratio()
    address = compare_addresses(a["address"], b["address"])
    website = _website_key(a["website"])
    same_website = website is not None and website == _website_key(b["website"])
    same_category = a["category"] == b["category"]
    same_group = groups.get(a["category"]) == groups.get(b["category"])

    if not same_category and "transportation" in (groups.get(a["category"]), groups.get(b["category"])):
        return None  # stops and stations are named after each other and after nearby places
    result = None
    if name_a in GENERIC_NAMES or name_b in GENERIC_NAMES:
        if similarity == 1 and metres <= 30 and same_category:
            result = AMBIGUOUS, "Generic name shared by two very close records; may be separate features."
    elif _distinguishing_words(name_a) != _distinguishing_words(name_b):
        if similarity >= 0.75 and metres <= 50 and same_group and address != "conflict":
            result = AMBIGUOUS, "Similar name, but a number or a side (north, south...) differs; probably separate places."
    elif "playground" in {a["category"], b["category"]} and not same_category:
        if similarity >= 0.9 and metres <= 100:
            result = AMBIGUOUS, "A playground and a park or garden share a name; probably one inside the other."
    elif similarity == 1 and same_category and address != "conflict" and (
        (address == "same" and metres <= 50) or metres <= 15 or (same_website and metres <= 100)
    ):
        why = "same address" if address == "same" else "same website" if same_website else "practically the same point"
        result = CONFIRMED, f"Identical normalised name, same category and {why}."
    elif similarity >= 0.9 and same_group and metres <= 100 and address != "conflict":
        result = PROBABLE, "Near-identical name and compatible category within 100 m; no conflicting house number."
    elif similarity >= 0.9 and metres <= 100:
        why = "house numbers differ" if address == "conflict" else "categories belong to different groups"
        result = AMBIGUOUS, f"Near-identical name within 100 m, but {why}."
    elif similarity >= 0.9 and same_category and address != "conflict":
        result = AMBIGUOUS, "Near-identical name and category 100-300 m apart; may be a branch or part of a larger site."
    elif similarity >= 0.75 and metres <= 50 and same_group and address != "conflict":
        result = AMBIGUOUS, "Similar name within 50 m; may be a rename or a neighbouring business."
    elif address == "same" and same_website and metres <= 50:
        result = AMBIGUOUS, "Same address and website with different names; may be a rename or two businesses."
    if result is None:
        return None
    return PairMatch(a["key"], b["key"], result[0], round(metres, 1), round(similarity, 3), address, same_website, same_category, result[1])


def find_pairs(records: list[dict], groups: dict[str, str]) -> list[PairMatch]:
    size = 0.004  # degrees; a 3x3 neighbourhood always covers SEARCH_METRES at Turin's latitude
    cells: dict[tuple[int, int], list[int]] = defaultdict(list)
    for index, record in enumerate(records):
        cells[floor(record["latitude"] / size), floor(record["longitude"] / size)].append(index)
    pairs = []
    for (row, column), members in cells.items():
        nearby = [i for r in (-1, 0, 1) for c in (-1, 0, 1) for i in cells.get((row + r, column + c), ())]
        for i in members:
            for j in nearby:
                if i < j and (match := classify_pair(records[i], records[j], groups)):
                    pairs.append(match)
    return sorted(pairs, key=lambda p: (-STRENGTH[p.classification], p.first, p.second))


def completeness(record: dict) -> int:
    return sum(bool(record.get(f)) for f in ("address", "description", "opening_hours", "website", "operator", "dietary_options"))


def build_groups(records: list[dict], pairs: list[PairMatch]) -> list[dict]:
    """Join pairs into groups. A group is only as certain as its weakest necessary link."""

    by_key = {record["key"]: record for record in records}
    parent: dict[str, str] = {}
    weakest: dict[str, str] = {}

    def root(key: str) -> str:
        parent.setdefault(key, key)
        while parent[key] != key:
            key = parent[key]
        return key

    for pair in pairs:  # strongest first, so weak links are used only when needed
        a, b = root(pair.first), root(pair.second)
        if a != b:
            parent[b] = a
            weakest[a] = min((weakest.get(a, CONFIRMED), weakest.get(b, CONFIRMED), pair.classification), key=STRENGTH.get)
    members: dict[str, list[str]] = defaultdict(list)
    for key in parent:
        members[root(key)].append(key)
    result = []
    for head, keys in members.items():
        items = [by_key[key] for key in keys]
        # A traced building or area is preferred only to break a tie in completeness.
        canonical = max(items, key=lambda r: (r["source"] == "osm", completeness(r), not r["source_id"].startswith("node/"), r["key"]))
        kept = {key for key in keys}
        links = [pair for pair in pairs if pair.first in kept and pair.second in kept]
        conflicts = sorted({
            field for x, y in combinations(items, 2)
            for field in ("category", "address", "opening_hours", "website", "operator")
            if x[field] and y[field] and x[field] != y[field]
        })
        classification = weakest[head]
        if any(link.address_match == "conflict" for link in links):
            classification = AMBIGUOUS
        result.append({
            "classification": classification, "canonical_key": canonical["key"],
            "member_keys": sorted(keys), "pairs": links, "conflicting_fields": conflicts,
        })
    result.sort(key=lambda g: (-STRENGTH[g["classification"]], g["canonical_key"]))
    for number, group in enumerate(result, 1):
        group["group_id"] = f"DUP-{number:04d}"
    return result
