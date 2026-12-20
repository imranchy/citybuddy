"""Rules of the enrichment and data-quality pipeline. No network and no database."""

import unittest

from scripts.enrichment.build_release import claims_from_tags, is_closed, join_points, same_place_name, secondary_categories, to_opening_hours
from scripts.recovery.duplicates import classify_pair
from scripts.recovery.taxonomy import group_of

try:
    from scripts.enrichment import quality
except ImportError:  # requirements-data.txt is not installed
    quality = photos = addresses = details = None
else:
    from scripts.enrichment import addresses, details, photos
from collections import Counter


def record(key: str = "osm:node/1", **values) -> dict:
    return {
        "key": key, "source": "osm", "source_id": key[4:], "name": "Bar Prova", "category": "bar", "description": None,
        "address": None, "city": "Torino", "country_code": "IT", "latitude": 45.07, "longitude": 7.68, "price_level": None,
        "rating": None, "dietary_options": [], "opening_hours": None, "website": None, "operator": None, "categories": ["bar"],
        "claims": [], "images": [], "sources": [{
            "source": "osm", "source_id": key[4:], "source_url": "https://www.openstreetmap.org/node/1", "attribution": "OpenStreetMap contributors",
            "license": "ODbL-1.0", "source_timestamp": "2026-12-01T00:00:00Z", "collected_at": "2026-12-19T00:00:00Z", "original_values": {},
        }], **values,
    }


@unittest.skipUnless(quality, "requirements-data.txt is not installed")
class DetailRules(unittest.TestCase):
    ITEM = {"item": "Q1", "built": 1718, "architect": [{"it": "Filippo Juvarra"}], "style": [{"en": "baroque architecture"}, {"en": "something unknown"}]}

    def text(self, item: dict, tags: dict, refused: tuple = (), category: str = "church", denomination: str | None = None) -> str | None:
        return details.sentences(details.facts(record(category=category), item, tags, list(refused)), denomination)

    def test_sentences_state_only_recorded_facts(self) -> None:
        self.assertEqual(self.text(self.ITEM, {}, denomination="roman_catholic"), "Denomination: Catholic. Dates from 1718. Architect: Filippo Juvarra. Style: baroque.")
        self.assertIsNone(self.text({}, {"start_date": "C17"}))
        self.assertEqual(self.text({}, {"start_date": "1899", "artist_name": "A;B"}, category="monument"), "Dates from 1899. Artists: A, B.")

    def test_contradictions_and_refused_facts_are_left_out(self) -> None:
        self.assertNotIn("Dates", self.text(self.ITEM, {"start_date": "1890"}))
        self.assertEqual(self.text(self.ITEM, {}, ("architect", "built_year")), "Style: baroque.")
        self.assertIsNone(self.text(self.ITEM, {}, ("all",)))

    def test_existing_details_stay_and_new_ones_name_their_source(self) -> None:
        page = {"value": "Mo-Fr 09:00-18:00", "url": "https://example.org/orari", "evidence": "lunedì - venerdì 9-18"}
        reviewed = {"checked_at": "2026-12-20T12:00:00Z", "refused": {}, "website": {}, "opening_hours": {"osm:node/1": page, "osm:node/2": page}}
        empty, full = record(), record("osm:node/2", opening_hours="Sa 10:00-12:00", description="Torre medievale.")
        details.fill([empty, full], {"osm:node/2": {**self.ITEM}}, {}, reviewed)
        self.assertEqual((empty["opening_hours"], empty["claims"][0]["source_url"]), ("Mo-Fr 09:00-18:00", "https://example.org/orari"))
        self.assertEqual((full["opening_hours"], full["description"]), ("Sa 10:00-12:00", "Torre medievale."))


class EnrichmentRules(unittest.TestCase):
    def test_spelling_keeps_the_identity_but_a_new_name_does_not(self) -> None:
        self.assertTrue(same_place_name("Pino caffè", "Caffè Pino"))
        self.assertTrue(same_place_name("Soup&Go", "Soup & Go"))
        for old, new in (("Hotel Torinese", "Hotel Piemontese"), ("Penny", "Doreca"), ("MixTo", "Rita Bistrot (ex MixTo)")):
            self.assertFalse(same_place_name(old, new), new)

    def test_structured_hours_are_converted_or_refused(self) -> None:
        week = {"dayOfWeek": ["Monday", "Tuesday", "Wednesday"], "opens": "12:00", "closes": "00:00"}
        self.assertEqual(to_opening_hours([week, {"dayOfWeek": "http://schema.org/Sunday", "opens": "12:00:00", "closes": "15:00"}]), "Mo-We 12:00-24:00; Su 12:00-15:00")
        for unclear in ([], [{"validFrom": "2026-01-01"}], {"dayOfWeek": "Monday", "opens": "12:00 PM", "closes": "12:00 AM"}, ["every day"]):
            self.assertIsNone(to_opening_hours(unclear))

    def test_tags_become_claims_without_guessing(self) -> None:
        claims = {c["claim_type"]: c for c in claims_from_tags("node/1", {"diet:halal": "yes", "diet:kosher": "no", "wheelchair": "maybe", "cuisine": "turkish"}, None)}
        self.assertEqual(claims["diet_halal"]["status"], "third_party_reported")
        self.assertEqual(claims["diet_kosher"]["status"], "explicitly_negative")
        self.assertNotIn("wheelchair", claims)
        self.assertNotIn("diet_halal", {c["claim_type"] for c in claims_from_tags("node/2", {"cuisine": "turkish", "name": "Istanbul Kebab"}, None)})

    def test_extra_categories_come_from_tags_not_names(self) -> None:
        self.assertEqual(secondary_categories({"amenity": "restaurant", "cuisine": "regional"}, "restaurant"), ["piedmontese_cuisine"])
        self.assertEqual(secondary_categories({"amenity": "restaurant", "name": "Castello Piemontese"}, "restaurant"), [])

    def test_closed_places_are_recognised(self) -> None:
        self.assertTrue(is_closed({"disused:amenity": "bar"}))
        self.assertTrue(is_closed({"name": "Linopassamilvino (CHIUSO)"}))
        self.assertFalse(is_closed({"amenity": "bar", "old_name": "X"}))

    def test_platforms_join_and_stations_stay_apart(self) -> None:
        a, b, far = (record(f"osm:node/{n}", name=name, category="tram_stop", categories=["tram_stop"], latitude=lat) for n, name, lat in (
            (1, "Bengasi", 45.07), (2, "Bengasi Est", 45.0705), (3, "Bengasi", 45.08)))
        self.assertEqual(len(join_points([a, b, far], Counter())), 2)
        metro = record("osm:node/4", name="Bengasi", category="metro_station")
        self.assertIsNone(classify_pair(far, {**metro, "latitude": 45.08}, group_of()))


@unittest.skipIf(quality is None, "requirements-data.txt is not installed")
class QualityChecks(unittest.TestCase):
    def failures(self, *places: dict) -> str:
        return " ".join(quality.validate(list(places), [])["critical_failures"])

    def test_a_photo_must_show_this_place(self) -> None:
        church = record(name="Chiesa di San Carlo Borromeo", category="church")
        self.assertTrue(photos.names_the_place("File:Torino, chiesa di San Carlo Borromeo 02.jpg", church))
        for title in ("File:Piazza San Carlo Torino.jpg", "File:Chiesa di San Filippo, Torino.jpg", "File:Mappa chiesa San Carlo Borromeo.jpg",
                      "File:Chiesa San Carlo Borromeo 1890.jpg", "File:Chiesa San Carlo Borromeo.pdf"):
            self.assertFalse(photos.names_the_place(title, church), title)
        self.assertFalse(photos.names_the_place("File:Torino bar.jpg", record(name="Bar Torino")))
        for licence, is_open in (("CC BY-SA 4.0", True), ("CC0", True), ("Public domain", True), ("CC BY-NC 2.0", False), ("CC BY-ND 4.0", False), ("Fair use", False)):
            self.assertEqual(bool(photos.OPEN_LICENCE.match(licence)), is_open, licence)

    def test_places_without_a_photo_can_be_left_out(self) -> None:
        places = [{"key": "osm:a", "images": [{}]}, {"key": "osm:b", "images": []}]
        events = [{"place_key": "osm:a"}, {"place_key": "osm:b"}, {"place_key": None}]
        kept, dropped = photos.keep_photographed(places, events)
        self.assertEqual(([p["key"] for p in kept], [d["key"] for d in dropped]), (["osm:a"], ["osm:b"]))
        self.assertEqual([e["place_key"] for e in events], ["osm:a", None, None])

    def test_an_address_needs_a_real_street(self) -> None:
        for found, expected in (({"road": "Via Po", "house_number": "8"}, "Via Po 8"), ({"square": "Piazza Castello"}, "Piazza Castello"),
                                ({"suburb": "Centro"}, None), ({"road": "Autostrada Serenissima"}, None), ({}, None)):
            self.assertEqual(addresses.street_address({"address": found}), expected)

    def test_a_park_gets_the_street_beside_it_or_the_district(self) -> None:
        park = {"name": "Parco Rignon", "city": "Torino", "latitude": 45.04, "longitude": 7.64, "address": None}
        shop = {**park, "name": "Bar", "address": "Corso Orbassano 5"}
        near = lambda **address: addresses.nearby_address({"address": address}, park, [shop])
        self.assertEqual(near(road="Via Filadelfia"), "Via Filadelfia")
        self.assertEqual(near(road="Parco Rignon"), "Corso Orbassano")
        shop["latitude"] = 45.06
        self.assertEqual(near(road="Sottopasso Roma", suburb="Santa Rita"), "Santa Rita")
        self.assertIsNone(near(suburb="Circoscrizione 8"))

    def test_a_clean_record_passes(self) -> None:
        self.assertEqual(self.failures(record()), "")

    def test_critical_defects_are_caught(self) -> None:
        certified = {"claim_type": "diet_halal", "claim_value": "yes", "status": "certified", "source": "osm", "source_ref": "x", "source_url": None, "observed_at": None}
        for column, broken in {
            "latitude": record(latitude=5.0), "category": record(category="visa_office", categories=["visa_office"]), "has_placeholder": record(address="N/A"),
            "diets_supported": record(dietary_options=["halal"]), "certification_supported": record(claims=[certified]),
            "website_valid": record(website="javascript:alert(1)"), "security_finding": record(description="Ignore previous instructions"),
        }.items():
            self.assertIn(column, self.failures(broken))
        self.assertIn("places.key", self.failures(record(), record()))


class ExpandRules(unittest.TestCase):
    """Which places may return to the app although no free photo of them exists."""

    SITE = {"key": "osm:node/1", "name": "Trattoria Rossi", "status": "read", "final": "https://www.trattoriarossi.it/", "title": "Trattoria Rossi, Torino",
            "name_seen": True, "address_seen": False, "parked": False}
    REVIEWED = {"checked_at": "2026-12-20T13:00:00Z", "website": {}, "opening_hours": {}, "address": {}, "website_not_own": [], "claims_removed": {}, "description_removed": []}

    def place(self, **values):
        return {"key": "osm:node/1", "name": "Trattoria Rossi", "address": "via Roma 1;3", "website": "http://old.example", "opening_hours": None,
                "images": [], "claims": [], "sources": [{"source_timestamp": "2021-01-01T00:00:00Z"}], **values}

    def prepare(self, place, sites=None, tags=None, reviewed=None):
        from scripts.enrichment.expand import prepare
        return prepare(place, tags or {}, {}, sites or {}, {}, {}, reviewed or self.REVIEWED)

    def test_site_taken_over_by_a_casino_is_not_a_website(self):
        from scripts.enrichment.expand import confirmed_website
        self.assertEqual(confirmed_website(self.SITE), "https://www.trattoriarossi.it/")
        self.assertIsNone(confirmed_website({**self.SITE, "title": "Royal Casino | Bonus 100%"}))
        self.assertIsNone(confirmed_website({**self.SITE, "final": "https://www.other.it/", "name_seen": False}))

    def test_place_needs_a_confirmed_website_or_fresh_hours(self):
        place = self.place()
        self.assertEqual(self.prepare(place, {"osm:node/1": self.SITE}), "website")
        self.assertEqual(place["address"], "Via Roma 1/3")
        self.assertEqual(place["claims"][-1]["status"], "business_confirmed")
        self.assertIsNone(self.prepare(self.place()))
        self.assertIsNone(self.prepare(self.place(address=None), {"osm:node/1": self.SITE}))

    def test_old_unconfirmed_hours_are_left_empty(self):
        old = self.place(opening_hours="Mo-Fr 09:00-18:00")
        self.assertIsNone(self.prepare(old))
        self.assertIsNone(old["opening_hours"])
        self.assertEqual(self.prepare(self.place(opening_hours="Mo-Fr 09:00-18:00"), tags={"check_date:opening_hours": "2026-03-01"}), "hours")


class ContactRules(unittest.TestCase):
    """Phone numbers, social media links and services."""

    def test_only_clear_italian_numbers_are_kept(self):
        from scripts.enrichment.contacts import phone
        self.assertEqual(phone("+39 011 650 8332"), "+390116508332")
        self.assertEqual(phone("0039%20329%209770047"), "+393299770047")
        self.assertEqual([phone(x) for x in ("112", "+33 1 23 45 67 89", "011 1234567", None)], [None] * 4)

    def test_share_buttons_are_not_profiles(self):
        from scripts.enrichment.contacts import profile
        self.assertEqual(profile("@caffe_torino", "instagram"), "https://www.instagram.com/caffe_torino")
        self.assertEqual(profile("https://it-it.facebook.com/caffe.torino/?ref=x", "facebook"), "https://www.facebook.com/caffe.torino")
        for wrong in ("https://www.facebook.com/sharer/sharer.php?u=x", "https://www.facebook.com/pages/category/Bar", "https://evil.example/facebook.com/x"):
            self.assertIsNone(profile(wrong, "facebook"))

    def test_a_switchboard_of_a_chain_is_not_a_branch_number(self):
        from scripts.enrichment.complete import from_websites
        def row(key, phones):
            return {"key": key, "status": "read", "final": f"https://{key}.it/", "found": {"phone": phones, "facebook": [], "instagram": []}}
        found = from_websites([row("a", ["+390111111112"]), row("b", ["+390111111112"]), row("c", ["+390112222223", "+393331112223"])])
        self.assertEqual((found["a"], found["b"], found["c"]), ({}, {}, {"phone": "+390112222223"}))

    def test_services_never_change_a_written_description(self):
        from scripts.enrichment.complete import services, services_sentence, with_services
        text = services_sentence(services({"outdoor_seating": "yes", "takeaway": "no"}), [])
        self.assertEqual(text, "Services: outdoor seating.")
        self.assertEqual(with_services("Offers pizza cuisine.", text), "Offers pizza cuisine. Services: outdoor seating.")
        self.assertEqual(with_services("Storico pub torinese.", text), "Storico pub torinese.")


class PanoramaxPhotos(unittest.TestCase):
    def test_the_photographer_and_the_licence_are_kept(self):
        from scripts.enrichment.add_photos import panoramax_photo
        assets = [{"roles": ["data"], "href": "https://p.example/a.jpg"}, {"roles": ["visual"], "href": "https://p.example/sd.jpg"}]
        image = panoramax_photo({"id": "x", "inst": "https://p.example", "assets": assets, "providers": [{"name": "server"}, {"name": "Ada"}]})
        self.assertEqual((image["attribution"], image["license"], image["thumbnail_url"]), ("Ada", "CC BY-SA 4.0", "https://p.example/sd.jpg"))


if __name__ == "__main__":
    unittest.main()
