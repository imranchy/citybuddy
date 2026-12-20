"""Add photos that a person accepted by eye. Each one shows the place itself and has an open licence.

    python -m scripts.enrichment.add_photos 2026.12.10 --raw ../data/raw/photos2_20261220 [--new-version V --approved-by NAME]

reviewed.json holds {"photos": {place key: Wikimedia file title}, "panoramax": {place key: picture id}}.
Panoramax pictures come from the published data file, and only from servers whose robots.txt allows it.
"""

import argparse
import json
from pathlib import Path

from scripts.enrichment.build_release import DATA, publish, read_jsonl
from scripts.enrichment.expand import photo
from scripts.enrichment.quality import load


def panoramax_photo(row: dict) -> dict:
    address = {asset["roles"][0]: asset["href"] for asset in row["assets"]}
    return {"source": "panoramax", "source_image_id": row["id"], "image_url": address["data"], "thumbnail_url": address["visual"],
            "source_page_url": f"{row['inst']}/?pic={row['id']}", "attribution": row["providers"][-1]["name"],
            "license": "CC BY-SA 4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0", "is_primary": True}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("version")
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--new-version")
    parser.add_argument("--approved-by")
    options = parser.parse_args()
    places, information = load(options.version)
    reviewed = json.loads((options.raw / "reviewed.json").read_text(encoding="utf-8"))
    files = {(row["key"], row["title"]): row for row in read_jsonl(options.raw / "candidates.jsonl")}
    street = {row["id"]: row for row in read_jsonl(DATA / "raw" / "panoramax_20261220" / "turin.jsonl")}
    chosen = {key: photo(files[key, title]) for key, title in reviewed["photos"].items()}
    chosen |= {key: panoramax_photo(street[picture]) for key, picture in reviewed["panoramax"].items()}
    by_key = {place["key"]: place for place in places}
    for key, image in chosen.items():
        assert not by_key[key]["images"], key
        by_key[key]["images"] = [image]
    print("added", len(chosen), "| with photo:", sum(bool(p["images"]) for p in places), "of", len(places))
    if options.new_version and options.approved_by:
        rejected = read_jsonl(DATA / "validated" / options.version / "rejected.jsonl")
        print(publish({"places": places, "visitor_information": information, "rejected": rejected}, options.new_version, options.version, options.approved_by)["counts"])


if __name__ == "__main__":
    main()
