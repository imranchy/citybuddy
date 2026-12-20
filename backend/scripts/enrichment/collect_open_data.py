"""Collect one dated snapshot of open data for Turin into data/raw. Never touches a database.

    python -m scripts.enrichment.collect_open_data --name open_data_20261219

Sources: OpenStreetMap through Overpass (ODbL) and Wikidata (CC0). Finished parts are
kept, so a failed run continues where it stopped.
"""

import argparse
import gzip
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from app.core.cities import get_city
from scripts.recovery.build import DATA, read_jsonl

ENDPOINTS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
)
WIKIDATA = "https://www.wikidata.org/w/api.php"
HEADERS = {"User-Agent": "TorinoTourismData/1.0 (open data research)"}
MAX_BYTES = 80_000_000

SELECTORS = {
    "food": ['["amenity"~"^(restaurant|cafe|fast_food|ice_cream|food_court)$"]["name"]', '["shop"~"^(bakery|pastry|confectionery|chocolate|deli|cheese|wine)$"]["name"]'],
    "nightlife": ['["amenity"~"^(bar|pub|nightclub|cinema|theatre|arts_centre|music_venue|concert_hall)$"]["name"]'],
    "culture": ['["tourism"~"^(museum|gallery|attraction|viewpoint|information)$"]["name"]', '["historic"]["name"]', '["amenity"="library"]["name"]'],
    "worship": ['["amenity"="place_of_worship"]["name"]', '["amenity"="prayer_room"]', '["building"="cathedral"]["name"]'],
    "stay_and_shop": ['["tourism"~"^(hotel|hostel|guest_house|apartment)$"]["name"]', '["amenity"="marketplace"]["name"]', '["shop"~"^(supermarket|mall|gift|ticket)$"]["name"]'],
    "leisure": ['["leisure"~"^(park|garden|playground|fitness_centre|sports_centre)$"]["name"]', '["amenity"="community_centre"]["name"]'],
    "services": ['["amenity"~"^(hospital|pharmacy|police|luggage_locker)$"]["name"]', '["amenity"="toilets"]["access"!~"^(private|no|customers)$"]', '["tourism"="information"]["information"="office"]'],
    "transport": ['["railway"="station"]["name"]', '["railway"="tram_stop"]["name"]', '["amenity"="bicycle_rental"]["name"]', '["public_transport"="station"]["name"]'],
}


def overpass(query: str) -> dict:
    errors = []
    for attempt in range(6):
        endpoint = ENDPOINTS[attempt % len(ENDPOINTS)]
        try:
            with httpx.stream("POST", endpoint, data={"data": query}, headers=HEADERS, timeout=200) as response:
                response.raise_for_status()
                if "json" not in response.headers.get("content-type", ""):
                    raise ValueError("not JSON")
                body = bytearray()
                for chunk in response.iter_bytes():
                    body += chunk
                    if len(body) > MAX_BYTES:
                        raise ValueError("response too large")
            payload = json.loads(body)
            if payload.get("remark"):  # Overpass reports timeouts inside a 200 response
                raise ValueError(payload["remark"][:120])
            payload["_endpoint"] = endpoint
            return payload
        except (httpx.HTTPError, ValueError) as error:
            errors.append(f"{endpoint}: {type(error).__name__} {str(error)[:80]}")
            time.sleep(3 * (attempt + 1))
    raise RuntimeError("; ".join(errors))


def save(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(payload, ensure_ascii=False).encode("utf-8"), mtime=0))


def load(path: Path) -> dict:
    return json.loads(gzip.decompress(path.read_bytes()))


def part(folder: Path, name: str, query: str) -> str:
    path = folder / f"{name}.json.gz"
    if not path.exists():
        save(path, overpass(query))
    payload = load(path)
    return f"{name}: {len(payload['elements'])} from {payload['osm3s']['timestamp_osm_base']} via {payload['_endpoint'].split('/')[2]}"


def attempt(folder: Path, name: str, query: str) -> str:
    try:
        line = part(folder, name, query)
    except RuntimeError as error:
        line = f"FAILED {name}: {error}"
    print(line[:200], flush=True)
    return line


def wikidata(folder: Path, identifiers: list[str]) -> str:
    """Labels, descriptions, website and status of the items that OSM already links to."""

    path = folder / "wikidata.json.gz"
    if not path.exists():
        entities: dict = {}
        with httpx.Client(headers=HEADERS, timeout=60) as client:
            for start in range(0, len(identifiers), 50):
                response = client.get(WIKIDATA, params={
                    "action": "wbgetentities", "format": "json", "ids": "|".join(identifiers[start:start + 50]),
                    "props": "labels|descriptions|claims|info|sitelinks", "languages": "en|it|fr|es|de",
                    "sitefilter": "enwiki|itwiki|frwiki|eswiki|dewiki", "maxlag": 5,
                }).raise_for_status().json()
                if "error" in response:
                    raise RuntimeError(response["error"].get("info"))
                entities |= response["entities"]
                time.sleep(0.5)
        save(path, {"entities": entities})
    return f"wikidata: {len(load(path)['entities'])}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", required=True)
    folder = DATA / "raw" / parser.parse_args().name
    box = get_city("turin").overpass_bounding_box
    jobs = {
        name: "[out:json][timeout:180];(" + "".join(f"nwr{s}({box});" for s in selectors) + ");out meta center;"
        for name, selectors in SELECTORS.items()
    }
    jobs["boundaries"] = f'[out:json][timeout:180];rel["boundary"="administrative"]["admin_level"="8"]({box});out geom;'
    with ThreadPoolExecutor(2) as pool:  # two at a time, to respect the public servers
        lines = list(pool.map(lambda item: attempt(folder, *item), jobs.items()))
    if any(line.startswith("FAILED") for line in lines):
        raise SystemExit("Some parts are missing. Run the command again to fetch only those.")

    # Known places that no selector returned: their tags changed, or they were deleted.
    found = {f"{e['type']}/{e['id']}" for name in SELECTORS for e in load(folder / f"{name}.json.gz")["elements"]}
    known = sorted(r["source_id"] for r in read_jsonl(DATA / "staging" / "places.jsonl") if r["source"] == "osm" and r["source_id"] not in found)
    if known:
        by_type = {kind: ",".join(k.split("/")[1] for k in known if k.startswith(kind)) for kind in ("node", "way", "relation")}
        query = "[out:json][timeout:180];(" + "".join(f"{kind}(id:{ids});" for kind, ids in by_type.items() if ids) + ");out meta center;"
        print(f"{len(known)} known places to look up;", part(folder, "known_places", query), flush=True)

    elements = [e for path in folder.glob("*.json.gz") if path.stem != "wikidata.json" for e in load(path)["elements"]]
    items = sorted({i.strip() for e in elements for i in e.get("tags", {}).get("wikidata", "").split(";") if i.strip().startswith("Q")})
    try:
        print(wikidata(folder, items))
    except httpx.HTTPStatusError as error:
        # Wikimedia asks automated clients for contact details. Respect a refusal and go on without it.
        print(f"SKIPPED wikidata: refused with HTTP {error.response.status_code}; {len(items)} linked items not read")


if __name__ == "__main__":
    main()
