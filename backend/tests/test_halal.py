"""Rules for halal evidence. No network and no database."""

import unittest

try:
    from scripts.enrichment import halal
    from scripts.enrichment.halal_evidence import ASSESSED, CLAIMS, HALAL_TAG
except ImportError:  # requirements-data.txt is not installed
    halal = None


def place(key: str, **values) -> dict:
    return {"key": key, "name": "Istanbul Kebap", "category": "fast_food", "description": None, "categories": ["fast_food"], "city": "Torino", "address": None, "website": None,
            "opening_hours": None, "dietary_options": [], "claims": [], "latitude": 45.07, "longitude": 7.68, **values}


@unittest.skipUnless(halal, "requirements-data.txt is not installed")
class HalalRules(unittest.TestCase):
    def test_a_kebab_shop_is_a_candidate_and_never_a_halal_place(self) -> None:
        self.assertEqual(halal.matched_words(place("osm:node/1")), ["istanbul", "kebap"])
        self.assertEqual(halal.matched_words(place("osm:node/2", name="Caffè Arabica", category="cafe")), [])
        self.assertEqual(halal.classify(set(), candidate=True), "potential_candidate")
        self.assertEqual(halal.classify(set()), "unknown")

    def test_the_class_follows_the_evidence(self) -> None:
        for kinds, expected in (({"business", "third_party"}, "business_confirmed"), ({"business_partial", "third_party"}, "partial"), ({"third_party"}, "third_party_reported"),
                                ({"community"}, "community_reported"), ({"negative"}, "explicit_negative"), ({"negative", "community"}, "conflicting"), ({"certificate", "business"}, "certified_halal")):
            self.assertEqual(halal.classify(kinds, candidate=True), expected)

    def test_release_claims_stay_within_the_reviewed_evidence(self) -> None:
        for key, claims in CLAIMS.items():
            result = halal.classify({f["kind"] for f in ASSESSED[key][2]})
            statuses = {status for kind, _, status, *_ in claims if kind == "diet_halal"}
            self.assertEqual(statuses, {result}, key)
            self.assertFalse(any("zabihah" in claim[4] for claim in claims), key)
            if key in HALAL_TAG:
                self.assertIn(("diet_halal", "yes"), {claim[:2] for claim in claims})

    def test_applying_twice_adds_nothing_and_keeps_old_claims(self) -> None:
        old = {"claim_type": "diet_halal", "claim_value": "yes", "status": "third_party_reported", "source": "2night", "source_ref": "x", "source_url": "x"}
        base = [place(key, claims=[dict(old)]) for key in ("osm:way/451196254", "osm:way/294970304", "osm:node/4733619513")]
        collection = {"osm:node/7042172941": place("osm:node/7042172941", name="Sindbad")}
        once = halal.apply(base, collection)
        counts = {p["key"]: len(p["claims"]) for p in once}
        twice = halal.apply(once, collection)
        self.assertEqual(counts, {p["key"]: len(p["claims"]) for p in twice})
        self.assertIn(old, next(p for p in twice if p["key"] == "osm:way/451196254")["claims"])
        self.assertTrue(all("halal" not in p["dietary_options"] for p in twice if "bullychicken" in p["key"]))


if __name__ == "__main__":
    unittest.main()
