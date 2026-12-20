"""Find openly licensed photos on Wikimedia Commons for places that have none.

    python -m scripts.enrichment.photos collect 2026.12.2 --raw ../data/raw/photos_20261219
    python -m scripts.enrichment.photos select  2026.12.2 --raw ../data/raw/photos_20261219
    python -m scripts.enrichment.photos release 2026.12.2 --raw ../data/raw/photos_20261219 --new-version 2026.12.3 --approved-by NAME

A photo is accepted only when the place itself is identified: OpenStreetMap or Wikipedia names the
file, or the file title names the place AND the photo was taken next to it. Photos of "something
similar" are never used. Pictures from websites, Google or social media are not open and not used.
"""

import argparse
import gzip
import hashlib
import html
import json
import re
import time
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

import httpx

from app.core.overpass import USER_AGENT
from scripts.enrichment.build_release import publish
from scripts.enrichment.quality import load
from scripts.recovery.build import DATA, read_jsonl
from scripts.recovery.duplicates import distance_metres
from scripts.recovery.normalize import match_key

API = "https://commons.wikimedia.org/w/api.php"
# Wikimedia asks automated clients for a contact address. The owner approved sending the project address.
HEADERS = {"User-Agent": USER_AGENT}
OPEN_LICENCE = re.compile(r"^(cc0|cc[ -]by(-sa)?[ -]\d|public domain|pd\b|pdm|attribution$)", re.I)
# The title must also say what kind of place it shows, because streets and tram stops share names.
KIND = {
    "church": r"chies|church|basilic|santuari|duomo|cattedral|parrocc|abbazi|cappell|convent|monaster|tempio|temple|eglise|kirche|iglesia",
    "mosque": r"moschea|mosque", "synagogue": r"sinagog|synagog|tempio israel", "buddhist_temple": r"templ|tempio",
    "park": r"parco|park|giardin|garden|bosco", "garden": r"parco|park|giardin|garden|orto", "playground": r"parco|giardin|giochi",
    "museum": r"museo|museum|palazz|borgo|castell", "gallery": r"galler|fondazion|museo", "library": r"bibliotec|library",
    "theatre": r"teatr|theat", "cinema": r"cinema|teatr", "hospital": r"ospedal|hospital|clinic", "market": r"mercat|market",
    "hotel": r"hotel|albergo", "metro_station": r"metro|stazion|station", "railway_station": r"stazion|station|porta|binar",
    "sports_centre": r"palazz|palasport|palaz|piscin|stadi|arena|sport|veloc|velodr", "pharmacy": r"farmaci|pharmac",
    "cafe": r"caff|cafe|bar|pasticc|confett", "bakery": r"pasticc|panett|forno|panific|confett", "restaurant": r"ristorant|trattor|restaurant|osteri|pizz",
    "bar": r"bar\b|caff", "pub": r"pub|birr", "shopping_centre": r"centro comm|galler|shopping|mall", "tram_stop": r"$^", "public_toilet": r"$^",
}
COMMON = set("""di del della dello dei degli delle da de d l il lo la le gli i e ed a al alla in san santa santo santi sant ss s torino turin turino
chiesa parrocchia basilica cappella santuario parco giardino giardini museo palazzo villa castello monumento hotel bar caffe cafe ristorante trattoria osteria
pizzeria teatro cinema biblioteca civica piazza via corso metro stazione ospedale mercato centro casa torre fontana statua lapide area ex the of piemonte""".split())
REJECT = re.compile(r"\b(mappa|map|pianta|planimetr|logo|stemma|plan|disegno|incisione|cartolina|postcard|progetto|ritratto|portrait|funeral\w*|gabinio|secondo pia|organo|campane|mostra|archivio|serata|corteo|protest\w*|"
                    r"manifestazion\w*|concert\w*|partita|match|targa|coin|medal|1[5-8]\d\d|19[0-6]\d)\b|\.(svg|pdf|tiff?|gif|webm|ogv|djvu|stl)$", re.I)

LIMIT = 1500  # Commons categories per run
SKIP_CATEGORY = re.compile(r"people|births|deaths|alumni|players|football|juventus|torino f\.?c|events|history of|maps|coats of arms|olympic|politic|elections|"
                           r"companies|automobil|fiat|lancia|by year|\b1[5-9]\d\d\b|20\d\d|paintings|portraits|manuscript|collections? of|exhibits|objects|sculptures in the|"
                           r"egyptian|papyr|armou?r|photographs by|videos|logos|documents|music|trams of|vehicles|rolling|strikes|demonstrat|province", re.I)


def words(text: str) -> set[str]:
    return set(match_key(text).split())


@lru_cache(maxsize=None)
def name_words(name: str) -> frozenset[str]:
    return frozenset(w for w in words(name) - COMMON if len(w) > 2 or w.isdigit())


@lru_cache(maxsize=200_000)
def title_words(title: str) -> frozenset[str]:
    return frozenset(words(re.sub(r"^File:|\.\w+$", "", title).replace("_", " ")))


def names_the_place(title: str, place: dict) -> bool:
    """Every distinctive word of the place name, and the kind of place, must be in the title."""

    own = name_words(place["name"])
    if not own or not own <= title_words(title) or max(map(len, own)) < 4 or REJECT.search(title):
        return False
    kind = KIND.get(place["category"])
    return not kind or bool(re.search(kind, match_key(title))) or (len(own) >= 3 and kind != r"$^")


def full_name_in(text: str, name: str) -> bool:
    """The whole name, word for word, with at least two distinctive words or a word for the kind of place."""

    own, text = match_key(name).split(), f" {match_key(text)} "
    return len(own) >= 2 and f" {' '.join(own)} " in text and len(name_words(name)) >= 1


def repeated_names(places: list[dict]) -> set[str]:
    """Names carried by places more than 150 metres apart. A name alone cannot tell those apart."""

    groups = defaultdict(list)
    for place in places:
        groups[" ".join(sorted(name_words(place["name"])))].append(place)
    return {place["key"] for group in groups.values() for place in group if any(distance_metres(place, other) > 150 for other in group)}


class Commons:
    """Read-only client. Every answer is saved, so an interrupted run continues where it stopped."""

    def __init__(self, cache: Path) -> None:
        self.client, self.cache = httpx.Client(headers=HEADERS, timeout=30, follow_redirects=False), cache
        self.unanswered = 0
        cache.mkdir(parents=True, exist_ok=True)

    def get(self, address: str = API, **parameters: object) -> dict:
        """One polite request at a time. When Wikimedia asks us to wait, we wait and ask again."""

        saved = self.cache / (hashlib.sha256(json.dumps([address, parameters], sort_keys=True).encode()).hexdigest()[:32] + ".json")
        if saved.exists():
            return json.loads(saved.read_text(encoding="utf-8"))
        for attempt in range(8):
            response = self.client.get(address, params={"format": "json", "formatversion": 2, "maxlag": 5, **parameters})
            data = response.json() if response.status_code == 200 else {}
            if response.status_code in {429, 503} or data.get("error", {}).get("code") in {"maxlag", "ratelimited", "cirrussearch-too-busy-error"}:
                time.sleep(min(60, int(response.headers.get("retry-after", 5 * (attempt + 1)))))
                continue
            response.raise_for_status()
            if "error" in data:
                raise RuntimeError(f"Wikimedia: {data['error'].get('info')}")
            saved.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            time.sleep(0.1)
            return data
        self.unanswered += 1  # counted and reported; a later run asks again
        return {}


def osm_tags() -> dict[str, dict]:
    result = {}
    for file in (DATA / "raw" / "open_data_20261219").glob("*.json.gz"):
        with gzip.open(file, "rt", encoding="utf-8") as stream:
            data = json.load(stream)
        for element in data.get("elements", []) if isinstance(data, dict) else data:
            result[f"osm:{element.get('type')}/{element.get('id')}"] = element.get("tags") or {}
    return result


def collect(places: list[dict], raw: Path) -> None:
    raw.mkdir(parents=True, exist_ok=True)
    commons, tags, found = Commons(raw / "responses"), osm_tags(), defaultdict(list)
    missing = [p for p in places if not p["images"]]

    def add(place: dict, title: str, how: str) -> None:
        found[place["key"]].append({"title": title.replace("_", " "), "how": how})

    articles = defaultdict(dict)
    for place in missing:
        tag = tags.get(place["key"], {})
        if (file := tag.get("wikimedia_commons", "")).startswith("File:"):
            add(place, file, "OpenStreetMap names this file")
        if ":" in (article := tag.get("wikipedia", "")):
            language, title = article.split(":", 1)
            if re.fullmatch(r"[a-z]{2,3}", language):
                articles[language].setdefault(title.split("#")[0].replace("_", " "), []).append(place)
    for language, titles in articles.items():
        names = list(titles)
        for start in range(0, len(names), 40):
            data = commons.get(f"https://{language}.wikipedia.org/w/api.php", action="query", titles="|".join(names[start:start + 40]), prop="pageimages", piprop="name", pilicense="free", pilimit=50, redirects=1)
            query = data.get("query", {})
            moved = {r["to"]: r["from"] for r in [*query.get("redirects", []), *query.get("normalized", [])]}
            for page in query.get("pages", []):
                for place in titles.get(page["title"]) or titles.get(moved.get(page["title"], ""), []):
                    if page.get("pageimage"):
                        add(place, f"File:{page['pageimage']}", "lead photo of the Wikipedia article that OpenStreetMap links to this place")
    print("linked files:", len(found), flush=True)

    linked = [p for p in missing if re.fullmatch(r"Q\d+", tags.get(p["key"], {}).get("wikidata", "")) and p["key"] not in found]
    for place in linked:
        item = tags[place["key"]]["wikidata"]
        data = commons.get(action="query", list="search", srsearch=f"haswbstatement:P180={item}|P6243={item} filetype:bitmap", srnamespace=6, srlimit=15)
        for hit in data.get("query", {}).get("search", []):
            add(place, hit["title"], f"depicts {item}, the item OpenStreetMap links to this place")
    print("after depicts search:", len(found), flush=True)

    grid, step = {}, 0.0065  # about 700 m; the search radius covers each cell
    cells = {(int(p["latitude"] / step), int(p["longitude"] / step / 1.4)) for p in missing if p["category"] not in {"tram_stop", "public_toilet"}}
    for row, column in sorted(cells):
        data = commons.get(action="query", list="geosearch", gscoord=f"{(row + .5) * step:.6f}|{(column + .5) * step * 1.4:.6f}", gsradius=520, gsnamespace=6, gslimit=500)
        grid.update({hit["title"]: (hit["lat"], hit["lon"]) for hit in data.get("query", {}).get("geosearch", [])})
    (raw / "geotagged.json").write_text(json.dumps(grid, ensure_ascii=False), encoding="utf-8")
    print("cells:", len(cells), "geotagged files:", len(grid), flush=True)
    for place in missing:
        for title, (latitude, longitude) in grid.items():
            if abs(latitude - place["latitude"]) < .003 and abs(longitude - place["longitude"]) < .004 and names_the_place(title, place):
                add(place, title, "title names the place and the photo was taken nearby")

    # Commons sorts photos by place: "Churches in Turin" > "San Lorenzo (Turin)". Walk that tree.
    seen, level = {"Category:Turin"}, ["Category:Turin"]
    for _ in range(5):
        following = []
        for category in level:
            data = commons.get(action="query", list="categorymembers", cmtitle=category, cmtype="subcat|file", cmlimit=500)
            members = [m["title"] for m in data.get("query", {}).get("categorymembers", [])]
            files = [t for t in members if t.startswith("File:")]
            name = category.removeprefix("Category:")
            for place in missing:
                if files and names_the_place(f"File:{name}.jpg", place):
                    for title in files[:15]:
                        add(place, title, f"in the Commons category {name}")
                for title in files:
                    if names_the_place(title, place):
                        add(place, title, "title names the place, filed under Turin")
            for title in members:
                if title.startswith("Category:") and title not in seen and len(seen) < LIMIT and not SKIP_CATEGORY.search(title):
                    seen.add(title)
                    following.append(title)
        level = following
        print("categories read:", len(seen) - len(level), "waiting:", len(level), "places:", len(found), flush=True)
    print("places with candidates:", len(found), flush=True)

    details, titles = {}, sorted({c["title"] for items in found.values() for c in items})
    for start in range(0, len(titles), 40):
        data = commons.get(action="query", titles="|".join(titles[start:start + 40]), prop="imageinfo|coordinates", iiprop="url|size|mime|extmetadata", iiurlwidth=960, iiextmetadatalanguage="en", colimit=50)
        moved = {n["to"]: n["from"] for n in data.get("query", {}).get("normalized", [])}
        for page in data.get("query", {}).get("pages", []):
            if page.get("imageinfo"):
                details[moved.get(page["title"], page["title"])] = details[page["title"]] = {"title": page["title"], "info": page["imageinfo"][0], "coordinates": (page.get("coordinates") or [None])[0]}
    with (raw / "candidates.jsonl").open("w", encoding="utf-8", newline="\n") as file:
        for key, items in found.items():
            for item in items:
                if item["title"] in details:
                    file.write(json.dumps({"key": key, **item, **details[item["title"]]}, ensure_ascii=False) + "\n")
    print("done; questions without an answer:", commons.unanswered, flush=True)


def plain(value: str | None) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", str(value or ""))).split())


def select(places: list[dict], raw: Path, blocked: set[str]) -> dict[str, dict]:
    """The best acceptable photo per place, as rows for place_images."""

    by_key, options, rejected, repeated = {p["key"]: p for p in places}, defaultdict(list), Counter(), repeated_names(places)
    for row in read_jsonl(raw / "candidates.jsonl"):
        place, info = by_key[row["key"]], row["info"]
        about = {k: plain(v.get("value")) for k, v in info.get("extmetadata", {}).items()}
        licence, point = about.get("LicenseShortName", ""), row["coordinates"]
        metres = distance_metres(place, {"latitude": point["lat"], "longitude": point["lon"]}) if point else None
        here = metres is not None and metres <= 200
        named, linked = names_the_place(row["title"], place), "OpenStreetMap" in row["how"] or "depicts" in row["how"]
        trusted = row["how"].startswith(("OpenStreetMap", "lead photo"))
        text = row["how"] if row["how"].startswith("in the Commons category") else row["title"]
        by_name = full_name_in(text, place["name"]) and (here or row["key"] not in repeated)
        reason = (
            "not an open licence" if not OPEN_LICENCE.match(licence) or about.get("Restrictions") in {"personality"} else
            "not a photo" if info.get("mime") not in {"image/jpeg", "image/png", "image/webp"} or REJECT.search(row["title"]) else
            "too small" if min(info["width"], info["height"]) < 350 or info["width"] < 480 else
            "rejected by eye" if f"{row['key']}|{row['title']}" in blocked or row["title"] in blocked or row["key"] in blocked else
            "taken elsewhere" if metres is not None and metres > (600 if linked else 200) else
            "not clearly this place" if not (trusted or by_name or (here and (named or linked))) else None
        )
        if reason:
            rejected[reason] += 1
            continue
        ratio = info["width"] / info["height"]
        score = (trusted * 4 + named * 3 + (metres is not None) * 1 + (1 <= ratio <= 2) * 2 - bool(re.search(r"intern|interior|dettagl|detail|altar|dipint|affresc|nott|night", row["title"], re.I)) * 3, -(metres or 0))
        options[row["key"]].append((score, {
            "source": "wikimedia_commons", "source_image_id": row["title"], "image_url": info["url"].split("?")[0], "thumbnail_url": (info.get("thumburl") or info["url"]).split("?")[0],
            "source_page_url": info["descriptionurl"], "attribution": (about.get("Artist") or about.get("Credit") or "Wikimedia Commons contributor")[:300], "license": licence,
            "license_url": about.get("LicenseUrl") or None, "is_primary": True,
        }, row["how"]))
    chosen = {key: max(items, key=lambda item: item[0]) for key, items in options.items()}
    uses = Counter(item[1]["source_image_id"] for item in chosen.values())
    print("rejected files:", dict(rejected), "| shared photos:", sum(n > 1 for n in uses.values()))
    return {key: {"image": image, "how": how} for key, (_, image, how) in chosen.items()}


def keep_photographed(places: list[dict], information: list[dict]) -> tuple[list[dict], list[dict]]:
    """Places with a photo, and the keys of the others. Events stay, without a link to a place that left."""

    kept, dropped = [p for p in places if p["images"]], [{"key": p["key"], "reason": "no verified photo"} for p in places if not p["images"]]
    left = {row["key"] for row in dropped}
    for item in information:
        if item.get("place_key") in left:
            item["place_key"] = None
    return kept, dropped


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("collect", "select", "release"))
    parser.add_argument("version")
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--new-version")
    parser.add_argument("--approved-by")
    parser.add_argument("--only-with-photos", action="store_true", help="Leave places without a photo out of the new release.")
    options = parser.parse_args()
    places, information = load(options.version)
    if options.command == "collect":
        collect(places, options.raw)
        return
    if options.command == "release":
        if not options.new_version or not options.approved_by:
            parser.error("release needs --new-version and --approved-by")
        selected = {row["key"]: row["image"] for row in read_jsonl(options.raw / "selected.jsonl")}
        for place in places:
            if place["key"] in selected and not place["images"]:
                place["images"] = [selected[place["key"]]]
        moved_file = options.raw / "moved_files.json"  # {place key: new addresses} for files renamed on Commons
        moved = json.loads(moved_file.read_text(encoding="utf-8")) if moved_file.exists() else {}
        for place in places:
            if place["key"] in moved:
                place["images"][0].update(moved[place["key"]])
        rejected = read_jsonl(DATA / "validated" / options.version / "rejected.jsonl")
        if options.only_with_photos:
            places, dropped = keep_photographed(places, information)
            rejected += dropped
        data = {"places": places, "visitor_information": information, "rejected": rejected}
        print(json.dumps(publish(data, options.new_version, options.version, options.approved_by)["counts"]))
        return
    blocked_file = options.raw / "rejected_by_eye.txt"
    blocked = set(blocked_file.read_text(encoding="utf-8").splitlines()) if blocked_file.exists() else set()
    chosen, by_key = select(places, options.raw, blocked), {p["key"]: p for p in places}
    with (options.raw / "selected.jsonl").open("w", encoding="utf-8", newline="\n") as file:
        for key, item in sorted(chosen.items()):
            file.write(json.dumps({"key": key, "name": by_key[key]["name"], "category": by_key[key]["category"], **item}, ensure_ascii=False) + "\n")
    print(len(chosen), Counter(by_key[k]["category"] for k in chosen).most_common(), Counter(i["how"][:30] for i in chosen.values()))


if __name__ == "__main__":
    main()
