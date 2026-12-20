from dataclasses import dataclass
import re
from typing import Iterable


@dataclass(frozen=True, slots=True)
class CategoryDefinition:
    """A normalized CityBuddy category and its OSM selectors."""

    key: str
    label: str
    group: str
    osm_filters: tuple[str, ...]
    image_eligible: bool = False


CATEGORY_GROUP_LABELS = {
    "food_drink": "Food & Drink",
    "culture_attractions": "Culture & Attractions",
    "nature_recreation": "Nature & Recreation",
    "nightlife": "Nightlife",
    "shopping_markets": "Shopping & Markets",
    "learning_community": "Learning & Community",
    "places_of_worship": "Places of Worship",
    "accommodation": "Accommodation",
    "transport": "Transport",
    "essential_services": "Essential Services",
}


CATEGORY_DEFINITIONS: tuple[CategoryDefinition, ...] = (
    CategoryDefinition("restaurant", "Restaurant", "food_drink", ('["amenity"="restaurant"]["name"]',)),
    CategoryDefinition("cafe", "Cafe", "food_drink", ('["amenity"="cafe"]["name"]',)),
    CategoryDefinition("bar", "Bar", "food_drink", ('["amenity"="bar"]["name"]',)),
    CategoryDefinition("pub", "Pub", "food_drink", ('["amenity"="pub"]["name"]',)),
    CategoryDefinition("fast_food", "Fast Food", "food_drink", ('["amenity"="fast_food"]["name"]',)),
    CategoryDefinition("bakery", "Bakery & Pastry Shop", "food_drink", ('["shop"~"^(bakery|pastry)$"]["name"]',)),
    CategoryDefinition("ice_cream", "Ice Cream Shop", "food_drink", ('["amenity"="ice_cream"]["name"]',)),
    CategoryDefinition("museum", "Museum", "culture_attractions", ('["tourism"="museum"]["name"]',), True),
    CategoryDefinition("gallery", "Gallery", "culture_attractions", ('["tourism"="gallery"]["name"]',), True),
    CategoryDefinition("attraction", "Attraction", "culture_attractions", ('["tourism"="attraction"]["name"]',), True),
    CategoryDefinition("theatre", "Theatre", "culture_attractions", ('["amenity"="theatre"]["name"]',), True),
    CategoryDefinition("monument", "Monument", "culture_attractions", ('["historic"="monument"]["name"]',), True),
    CategoryDefinition("historic_site", "Historic Site", "culture_attractions", ('["historic"]["name"]',), True),
    CategoryDefinition("viewpoint", "Viewpoint", "culture_attractions", ('["tourism"="viewpoint"]["name"]',), True),
    CategoryDefinition("cinema", "Cinema", "culture_attractions", ('["amenity"="cinema"]["name"]',)),
    CategoryDefinition("arts_centre", "Arts Centre", "culture_attractions", ('["amenity"="arts_centre"]["name"]',), True),
    CategoryDefinition("park", "Park", "nature_recreation", ('["leisure"="park"]["name"]',), True),
    CategoryDefinition("garden", "Garden", "nature_recreation", ('["leisure"="garden"]["name"]',), True),
    CategoryDefinition("playground", "Playground", "nature_recreation", ('["leisure"="playground"]["name"]',)),
    CategoryDefinition("fitness_centre", "Fitness Centre", "nature_recreation", ('["leisure"="fitness_centre"]["name"]',)),
    CategoryDefinition("sports_centre", "Sports Centre", "nature_recreation", ('["leisure"="sports_centre"]["name"]',)),
    CategoryDefinition("nightclub", "Nightclub", "nightlife", ('["amenity"="nightclub"]["name"]',)),
    CategoryDefinition("music_venue", "Music Venue", "nightlife", ('["amenity"="music_venue"]["name"]',), True),
    CategoryDefinition("market", "Market", "shopping_markets", ('["amenity"="marketplace"]["name"]',), True),
    CategoryDefinition("supermarket", "Supermarket", "shopping_markets", ('["shop"="supermarket"]["name"]',)),
    CategoryDefinition("shopping_centre", "Shopping Centre", "shopping_markets", ('["shop"="mall"]["name"]',), True),
    CategoryDefinition("local_specialty_shop", "Local Specialty Shop", "shopping_markets", ('["shop"~"^(deli|cheese|chocolate|confectionery|wine)$"]["name"]',)),
    CategoryDefinition("souvenir_shop", "Gift & Souvenir Shop", "shopping_markets", ('["shop"="gift"]["name"]',)),
    CategoryDefinition("library", "Library", "learning_community", ('["amenity"="library"]["name"]',), True),
    CategoryDefinition("community_centre", "Community Centre", "learning_community", ('["amenity"="community_centre"]["name"]',)),
    CategoryDefinition("tourist_information", "Tourist Information", "learning_community", ('["tourism"="information"]["information"="office"]["name"]',)),
    CategoryDefinition("church", "Church", "places_of_worship", ('["amenity"="place_of_worship"]["religion"="christian"]["name"]',), True),
    CategoryDefinition("mosque", "Mosque", "places_of_worship", ('["amenity"="place_of_worship"]["religion"="muslim"]["name"]',), True),
    CategoryDefinition("synagogue", "Synagogue", "places_of_worship", ('["amenity"="place_of_worship"]["religion"="jewish"]["name"]',), True),
    CategoryDefinition("hindu_temple", "Hindu Temple", "places_of_worship", ('["amenity"="place_of_worship"]["religion"="hindu"]["name"]',), True),
    CategoryDefinition("buddhist_temple", "Buddhist Temple", "places_of_worship", ('["amenity"="place_of_worship"]["religion"="buddhist"]["name"]',), True),
    CategoryDefinition("gurdwara", "Gurdwara", "places_of_worship", ('["amenity"="place_of_worship"]["religion"="sikh"]["name"]',), True),
    CategoryDefinition("place_of_worship", "Other Place of Worship", "places_of_worship", ('["amenity"="place_of_worship"][!"religion"]["name"]',), True),
    CategoryDefinition("hotel", "Hotel", "accommodation", ('["tourism"="hotel"]["name"]',), True),
    CategoryDefinition("hostel", "Hostel", "accommodation", ('["tourism"="hostel"]["name"]',), True),
    CategoryDefinition("guest_house", "Guesthouse & B&B", "accommodation", ('["tourism"="guest_house"]["name"]',)),
    CategoryDefinition("tourist_apartment", "Tourist Apartment", "accommodation", ('["tourism"="apartment"]["name"]',)),
    CategoryDefinition("airport", "Airport", "transport", ('["aeroway"="aerodrome"]["iata"]["name"]',)),
    CategoryDefinition("railway_station", "Railway Station", "transport", ('["railway"~"^(station|halt)$"]["station"!="subway"]["name"]',)),
    CategoryDefinition("metro_station", "Metro Station", "transport", ('["railway"="station"]["station"="subway"]["name"]',)),
    CategoryDefinition("tram_stop", "Tram Stop", "transport", ('["railway"="tram_stop"]["name"]',)),
    CategoryDefinition("bus_station", "Bus Station", "transport", ('["amenity"="bus_station"]["name"]',)),
    CategoryDefinition("transport_tickets", "Transport Tickets", "transport", ()),
    CategoryDefinition("bike_sharing", "Bicycle Rental", "transport", ('["amenity"="bicycle_rental"]["name"]',)),
    CategoryDefinition("luggage_storage", "Luggage Storage", "essential_services", ('["amenity"="luggage_locker"]["name"]',)),
    CategoryDefinition("public_toilet", "Public Toilet", "essential_services", ()),
    CategoryDefinition("pharmacy", "Pharmacy", "essential_services", ('["amenity"="pharmacy"]["name"]',)),
    CategoryDefinition("hospital", "Hospital", "essential_services", ('["amenity"="hospital"]["name"]',)),
    CategoryDefinition("emergency_service", "Police", "essential_services", ('["amenity"="police"]["name"]',)),
)

DESTINATION_CATEGORIES = frozenset(item.key for item in CATEGORY_DEFINITIONS)
IMAGE_CATEGORIES = frozenset(item.key for item in CATEGORY_DEFINITIONS if item.image_eligible)


def get_category(tags: dict[str, str]) -> str | None:
    """Normalize OSM tags into a CityBuddy discovery category."""

    tourism = tags.get("tourism")
    if tourism in {"museum", "gallery", "attraction", "viewpoint", "hotel", "hostel", "guest_house"}:
        return tourism
    if tourism == "apartment":
        return "tourist_apartment"
    if tourism == "information" and tags.get("information") == "office":
        return "tourist_information"

    amenity = tags.get("amenity")
    if amenity == "place_of_worship":
        religion = tags.get("religion")
        building = tags.get("building")
        worship_categories = {
            "christian": "church", "muslim": "mosque", "jewish": "synagogue",
            "hindu": "hindu_temple", "buddhist": "buddhist_temple", "sikh": "gurdwara",
        }
        building_categories = {
            "church": "church", "cathedral": "church", "chapel": "church",
            "mosque": "mosque", "synagogue": "synagogue", "temple": "place_of_worship",
        }
        return worship_categories.get(religion, building_categories.get(building, "place_of_worship"))

    amenity_categories = {
        "restaurant", "cafe", "bar", "pub", "fast_food", "library", "theatre",
        "community_centre", "nightclub", "music_venue", "ice_cream", "cinema", "arts_centre",
        "bus_station", "pharmacy", "hospital",
    }
    if amenity in amenity_categories:
        return amenity
    if amenity == "marketplace":
        return "market"
    other_amenities = {
        "police": "emergency_service", "toilets": "public_toilet",
        "bicycle_rental": "bike_sharing", "luggage_locker": "luggage_storage",
    }
    if amenity in other_amenities:
        return other_amenities[amenity]

    leisure = tags.get("leisure")
    if leisure in {"park", "garden", "playground", "fitness_centre", "sports_centre"}:
        return leisure
    if tags.get("shop") == "supermarket":
        return "supermarket"
    if tags.get("shop") == "mall":
        return "shopping_centre"
    if tags.get("shop") in {"bakery", "pastry"}:
        return "bakery"
    if tags.get("shop") in {"deli", "cheese", "chocolate", "confectionery", "wine"}:
        return "local_specialty_shop"
    if tags.get("shop") == "gift":
        return "souvenir_shop"
    if tags.get("railway") == "tram_stop":
        return "tram_stop"
    if tags.get("railway") in {"station", "halt"}:
        return "metro_station" if tags.get("station") == "subway" else "railway_station"
    if tags.get("aeroway") == "aerodrome" and tags.get("iata"):
        return "airport"
    if tags.get("historic") == "monument":
        return "monument"
    if tags.get("historic"):
        return "historic_site"
    return None


def get_osm_filters(*, category: str | None = None, image_eligible_only: bool = False) -> tuple[str, ...]:
    """Return de-duplicated OSM filters for the discovery catalog."""

    filters: list[str] = []
    for definition in CATEGORY_DEFINITIONS:
        if category and definition.key != category:
            continue
        if image_eligible_only and not definition.image_eligible:
            continue
        for osm_filter in definition.osm_filters:
            if osm_filter not in filters:
                filters.append(osm_filter)
    return tuple(filters)


def group_categories(categories: Iterable[str]) -> list[dict[str, object]]:
    """Group available leaf categories in stable product-display order."""

    available = set(categories)
    groups: list[dict[str, object]] = []
    for group_key, group_label in CATEGORY_GROUP_LABELS.items():
        options = [
            {"key": item.key, "label": item.label}
            for item in CATEGORY_DEFINITIONS
            if item.group == group_key and item.key in available
        ]
        if options:
            groups.append({"key": group_key, "label": group_label, "categories": options})
    return groups

# Legacy exact aliases used only for deterministic compatibility with existing
# requests. New languages should be interpreted semantically by the intent model;
# do not add a new per-language category dictionary for every supported language.
CATEGORY_ALIASES_BY_LANGUAGE: dict[str, dict[str, str]] = {
    "it": {
        "ristorante": "restaurant",
        "ristoranti": "restaurant",
        "caffetteria": "cafe",
        "caffetterie": "cafe",
        "caffè": "cafe",
        "fast food": "fast_food",
        "cibo veloce": "fast_food",
        "museo": "museum",
        "musei": "museum",
        "galleria": "gallery",
        "gallerie": "gallery",
        "attrazione": "attraction",
        "attrazioni": "attraction",
        "teatro": "theatre",
        "teatri": "theatre",
        "monumento": "monument",
        "monumenti": "monument",
        "sito storico": "historic_site",
        "siti storici": "historic_site",
        "belvedere": "viewpoint",
        "parco": "park",
        "parchi": "park",
        "giardino": "garden",
        "giardini": "garden",
        "area giochi": "playground",
        "palestra": "fitness_centre",
        "centro sportivo": "sports_centre",
        "discoteca": "nightclub",
        "discoteche": "nightclub",
        "locale per concerti": "music_venue",
        "locale musicale": "music_venue",
        "mercato": "market",
        "mercati": "market",
        "supermercato": "supermarket",
        "supermercati": "supermarket",
        "centro commerciale": "shopping_centre",
        "centri commerciali": "shopping_centre",
        "biblioteca": "library",
        "biblioteche": "library",
        "casa del quartiere": "community_centre",
        "centro comunitario": "community_centre",
        "ufficio informazioni turistiche": "tourist_information",
        "chiesa": "church",
        "chiese": "church",
        "moschea": "mosque",
        "moschee": "mosque",
        "sinagoga": "synagogue",
        "sinagoghe": "synagogue",
        "tempio induista": "hindu_temple",
        "tempio buddhista": "buddhist_temple",
        "gurdwara": "gurdwara",
        "luogo di culto": "place_of_worship",
        "albergo": "hotel",
        "alberghi": "hotel",
        "ostello": "hostel",
        "ostelli": "hostel",
        "panetteria": "bakery", "panetterie": "bakery", "pasticceria": "bakery", "pasticcerie": "bakery",
        "gelateria": "ice_cream", "gelaterie": "ice_cream", "cinema": "cinema",
        "aeroporto": "airport", "stazione ferroviaria": "railway_station", "stazioni ferroviarie": "railway_station",
        "stazione della metropolitana": "metro_station", "stazione metro": "metro_station", "fermata del tram": "tram_stop",
        "autostazione": "bus_station", "deposito bagagli": "luggage_storage",
        "bagno pubblico": "public_toilet", "bagni pubblici": "public_toilet",
        "farmacia": "pharmacy", "farmacie": "pharmacy", "ospedale": "hospital", "ospedali": "hospital",
        "polizia": "emergency_service", "carabinieri": "emergency_service",
    }
}


def _normalized_category_term(value: str) -> str:
    return " ".join(value.strip().casefold().replace("_", " ").split())


def canonicalize_category(value: str) -> str | None:
    """Resolve a canonical key, English label, or configured language alias."""

    normalized = _normalized_category_term(value)
    canonical_key = normalized.replace(" ", "_")
    if canonical_key in DESTINATION_CATEGORIES:
        return canonical_key

    for definition in CATEGORY_DEFINITIONS:
        if normalized == _normalized_category_term(definition.label):
            return definition.key

    for aliases in CATEGORY_ALIASES_BY_LANGUAGE.values():
        category = aliases.get(normalized)
        if category in DESTINATION_CATEGORIES:
            return category
    return None


