from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CityConfig:
    """Configuration required to ingest and present a supported city."""

    key: str
    display_name: str
    country_code: str
    bounding_box: tuple[float, float, float, float]
    center: tuple[float, float]
    default_language: str
    supported_languages: tuple[str, ...]
    timezone: str
    # Neighbouring municipalities inside the search area. Their places keep their true
    # city name, and a search for this city still finds them.
    area_municipalities: tuple[str, ...] = ()

    @property
    def search_names(self) -> tuple[str, ...]:
        return tuple(name.casefold() for name in (self.display_name, *self.area_municipalities))

    @property
    def overpass_bounding_box(self) -> str:
        return ",".join(str(value) for value in self.bounding_box)


CITIES: dict[str, CityConfig] = {
    "turin": CityConfig(
        key="turin",
        display_name="Torino",
        country_code="IT",
        # South, west, north and east boundaries covering Turin.
        bounding_box=(44.9580, 7.5770, 45.1330, 7.7730),
        center=(45.0703, 7.6869),
        default_language="it",
        supported_languages=("en", "it", "es", "de", "fr", "pt", "bn"),
        timezone="Europe/Rome",
        area_municipalities=(
            "Baldissero Torinese", "Beinasco", "Borgaro Torinese", "Cambiano", "Candiolo", "Caselle Torinese",
            "Castiglione Torinese", "Collegno", "Druento", "Grugliasco", "La Loggia", "Mappano", "Moncalieri",
            "Nichelino", "Orbassano", "Pecetto Torinese", "Pianezza", "Pino Torinese", "Rivoli",
            "San Mauro Torinese", "Sant'Ambrogio di Torino", "Santena", "Settimo Torinese", "Trofarello",
            "Venaria Reale", "Vinovo",
        ),
    ),
}

CITY_ALIASES = {
    "torino": "turin",
}


def search_names(city: str) -> tuple[str, ...]:
    """Lower-case city names that a search for this city covers."""

    try:
        return get_city(city).search_names
    except ValueError:
        return (city.strip().casefold(),)


def get_city(city_key: str) -> CityConfig:
    """Return a supported city configuration by key or known alias."""

    normalized_key = city_key.strip().lower()
    normalized_key = CITY_ALIASES.get(normalized_key, normalized_key)

    try:
        return CITIES[normalized_key]
    except KeyError as error:
        available_cities = ", ".join(sorted(CITIES))
        raise ValueError(
            f"Unsupported city '{city_key}'. Available cities: "
            f"{available_cities}."
        ) from error
