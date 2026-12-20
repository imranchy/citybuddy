"""Facts that were read on official pages on 19 December 2026 and checked one by one.

Automatic word matches are not evidence: a page that says "not suitable for coeliacs"
also contains the word. So every place listed here was accepted after reading its excerpt.
"""

CHECKED_ON = "2026-12-19"

# OSM identifiers whose own website states that the option is offered.
BUSINESS_STATES = {
    "vegan": """node/9829534138 node/12365935635 way/494676504 node/6522033685 node/5117627153 node/6408621434
        node/14000829601 node/12848984268 node/10555385015 node/9280048351 node/5345204623 node/295340065 node/3619525785
        node/11832975814 node/5257878293 node/3977818494 node/2406157480 node/4518468940 node/11984505562 node/13460455954
        node/11255987562 node/3906190785 node/13522087059 node/9083679122 node/4735826316 node/4083267693 node/12600676127
        node/3354025081 node/3051585933 node/3120115352 way/589007438 node/10146950692 node/1968908965 way/482018642
        node/9357779508 node/1334596052 node/1357177044 node/3617600403 node/10270117696 node/4519719635 node/11558082737
        node/12029275133""",
    "vegetarian": """node/9829534138 node/9935363867 node/5117627153 node/12365935635 way/494676504 node/10611523384 node/6522033685
        node/6408621434 node/14000829601 node/14166230780 node/7866071463 node/13741160065 node/12735332438 node/6990585011
        node/11049129613 node/2568195408 node/4736055632 node/6096975104 node/9320723890 node/3619525785 node/11832975814
        node/3977818494 node/4518468940 node/4736057655 node/11984505562 node/4736083945 node/13460455954 node/9933713554
        node/3906190785 node/4735669379 node/3451906134 node/1599587669 node/4325276066 node/9083679122 node/4735092190
        node/4736055107 node/3120115352 way/589007438 node/2591451411 way/482018642 node/1334596052 node/5167993295
        node/2021471194 node/3617600403 node/4736057801 node/1390037905 node/11558082737 node/2404125167 way/694986240
        node/12600676127 node/4734598127 node/9357779508 node/11283717884 node/1968908965 node/12029275133""",
    "gluten_free": """node/4341180285 node/3347791193 node/6408621434 node/2568195408 node/295340065 node/4736055632
        node/3051585934 node/3619525785 node/3977818494 node/4736083945 node/4468898937 node/4735092190 node/3120115352
        way/589007438 node/2700452166 node/13100064896 node/1968908965 node/9355352543 node/11820115875 node/2688303788
        node/3563091093 node/2018087960 node/3172237425 node/4736057801 node/2893344704 node/12600676127 node/4325276066
        node/9083679122 node/4083267693 node/4735669379 node/11049129613 node/14287405301 node/13522087059 node/13299947601
        way/151354281 node/2406157090 node/4732669102 node/14144058808""",
    "wheelchair": """node/4397157196 node/1783770816 node/9280048351 node/4736079916 node/11379181350 node/5278605844
        node/12072302022 node/5694535316 way/182886373 node/1370040611 node/2026479832 node/246643344 relation/1642536
        node/4359242088 way/996080976 way/159512414 relation/19937306""",
}
# The whole offer, not only some dishes.
BUSINESS_STATES_ONLY = {
    "vegan": "node/13665437713 node/2591451411 node/9870407700 node/4736077761 node/4736057801",
    "gluten_free": "node/6859099911 node/10879152958 node/4086291646",
}
BUSINESS_STATES_LIMITED = {"wheelchair": "node/6432637423 way/140291012"}
# Warnings matter more than offers. These kitchens say that they are not safe for coeliacs.
BUSINESS_STATES_NO = {"gluten_free": "node/4736079146 node/12691607878 node/9761973470 node/11832975814"}

_KOSHER_URL = "https://torinoebraica.it/en/jewish-life/"
_KOSHER = {"source": "torino_ebraica", "source_url": _KOSHER_URL, "status": "certified",
           "verified_by": "Listed by the Jewish Community of Turin"}
# (place key, claim type, value, extra fields). `match` finds a place that is new in this release.
EXTRA_CLAIMS = [
    ("osm:node/6522033685", "diet_kosher", "by reservation", {**_KOSHER, "evidence_excerpt": "Chalav Stam/Parve; reservations at least 24 hours before"}),
    ("osm:node/6522033685", "kosher_menu_scope", "selected meals by reservation", {**_KOSHER, "evidence_excerpt": "Reservations are always required for kosher meals"}),
    ("osm:node/1466778780", "diet_kosher", "bread, pizza and parve desserts made on site", {**_KOSHER, "evidence_excerpt": "prepared on-site under the supervision of the Community"}),
    ("osm:node/3113566336", "diet_kosher", "ice cream (Chalav Stam)", {**_KOSHER, "evidence_excerpt": "Chalav Stam; excluding any other products for sale"}),
    ("osm:node/5770048065", "diet_kosher", "ice cream (Chalav Stam)", {**_KOSHER, "evidence_excerpt": "Chalav Stam; excluding any other products for sale"}),
    ("osm:node/6419726785", "diet_kosher", "ice cream (Chalav Stam)", {**_KOSHER, "evidence_excerpt": "Chalav Stam; excluding any other products for sale"}),
    ("osm:node/7023679847", "diet_halal", "chicken only", {
        "source": "official_website", "source_url": "https://burgez.com/menu", "status": "partial",
        "evidence_excerpt": "Chicken Burgez: tenero petto di pollo halal fritto"}),
    ("osm:node/7023679847", "halal_menu_scope", "specific meat types", {
        "source": "official_website", "source_url": "https://burgez.com/menu", "status": "business_confirmed",
        "evidence_excerpt": "Only the chicken is described as halal"}),
    ("osm:node/3342111101", "diet_gluten_free", "yes", {
        "source": "official_website", "source_url": "https://www.kiplingrestaurant.com/", "status": "business_confirmed",
        "evidence_excerpt": "Most of the menu is offered gluten free"}),
    ("osm:node/3342111101", "diet_vegetarian", "yes", {
        "source": "official_website", "source_url": "https://www.kiplingrestaurant.com/", "status": "business_confirmed",
        "evidence_excerpt": "Vegetarian dishes are offered"}),
    ("osm:way/190824630", "visiting_rules", "Guided visits are free and by request only", {
        "source": "official_website", "source_url": "https://www.moscheaomar.it/visite/", "status": "business_confirmed",
        "evidence_excerpt": "Le visite, gestite dai volontari della moschea, sono gratuite"}),
    ("osm:way/190824630", "service_times", "Opens half an hour before each prayer", {
        "source": "official_website", "source_url": "https://www.moscheaomar.it/contatti/", "status": "business_confirmed",
        "evidence_excerpt": "La moschea apre ai fedeli mezz'ora prima di ogni preghiera"}),
]
_DEMIR = {"source": "2night", "source_url": "https://2night.it/8ada0b-/kebab-torino.html", "status": "third_party_reported"}
for _key in ("osm:way/451196254", "osm:way/294970304"):  # the article gives both addresses
    EXTRA_CLAIMS += [
        (_key, "diet_halal", "yes", {**_DEMIR, "evidence_excerpt": "la carne è halal"}),
        (_key, "alcohol", "no", {**_DEMIR, "status": "explicitly_negative", "evidence_excerpt": "non vengono servite bevande alcoliche"}),
    ]
# Named as halal only by delivery or review sites. Not evidence, so nobody sees these as halal.
HALAL_LEADS = {
    "osm:node/1914340757": "https://horaskebab.com/ did not answer", "osm:node/6990585013": "https://horaskebab.com/ did not answer",
    "osm:node/7785582326": "listed by a delivery platform", "osm:node/14023719853": "stated in a social media video",
    "osm:node/14024610038": "stated in a social media video", "osm:node/3809839685": "listed by a booking platform",
    "osm:node/10572800655": "listed by a booking platform", "osm:node/5497039911": "its page only says it pays attention to halal needs",
    "osm:node/3451906134": "its own website does not mention halal",
}
# Options shown by the dietary filter. Burgez stays out: only its chicken is halal.
EXTRA_DIETS = {
    "osm:node/6522033685": ["kosher"], "osm:node/1466778780": ["kosher"], "osm:node/3113566336": ["kosher"],
    "osm:node/5770048065": ["kosher"], "osm:node/6419726785": ["kosher"], "osm:node/3342111101": ["gluten_free", "vegetarian"],
    "osm:way/451196254": ["halal"], "osm:way/294970304": ["halal"],
}
EXTRA_TEXT = {
    "osm:node/6522033685": "Italian restaurant and wine bar. Kosher dairy meals are prepared by reservation at least 24 hours ahead,"
                           " under the supervision of the Turin Rabbinical Office; takeaway only on Shabbat and holidays.",
    "osm:way/190824630": "Mosque in the San Salvario district. It opens for worshippers half an hour before each prayer."
                         " Free guided visits for schools and groups are arranged on request.",
}

_OFFICIAL = {"attribution": "Official website of the place", "license": "Facts only, no text copied"}
NEW_PLACES = [
    {
        "source": "official_website", "source_id": "bismillahristorante.it", "source_url": "https://bismillahristorante.it/", **_OFFICIAL,
        "name": "Bismillah Bangla Restaurant", "category": "restaurant", "categories": ["international_cuisine"],
        "description": "Bangladeshi and South Asian restaurant that describes its whole menu as halal.",
        "address": "Corso Emilia 1/E", "latitude": 45.0830246, "longitude": 7.6871189, "opening_hours": "Mo-Su 08:30-23:30",
        "website": "https://bismillahristorante.it/", "dietary_options": ["halal"],
        "claims": [
            ("diet_halal", "yes", "business_confirmed", "100% halal; meat and ingredients certified halal (certifier not named)"),
            ("halal_menu_scope", "entire menu", "business_confirmed", "100% halal"),
            ("cuisine", "bangladeshi;south_asian;indian", "business_confirmed", None),
        ],
    },
    {
        "source": "official_website", "source_id": "guangmingsitorino.org", "source_url": "https://www.guangmingsitorino.org/", **_OFFICIAL,
        "name": "Tempio Guangming", "category": "buddhist_temple", "categories": [],
        "description": "Chinese Han Buddhist temple in the Mahayana tradition, founded in 2024, with regular ceremonies and study courses.",
        "address": "Via Chatillon 14/D", "latitude": 45.0945026, "longitude": 7.6898705, "opening_hours": "Mo-Su 05:00-13:00,15:00-17:30",
        "website": "https://www.guangmingsitorino.org/", "dietary_options": [], "geocoded": True,
        "claims": [("religion", "buddhist", "business_confirmed", None), ("denomination", "mahayana", "business_confirmed", None)],
    },
    {
        "source": "official_website", "source_id": "centromilarepa.net", "source_url": "https://www.centromilarepa.net/contatti.html", **_OFFICIAL,
        "name": "Centro Milarepa", "category": "buddhist_temple", "categories": [],
        "description": "Buddhist centre in the Vajrayana tradition. Check the programme before visiting.",
        "address": "Via Fratelli De Maistre 43/C", "latitude": 45.0140805, "longitude": 7.6528319, "opening_hours": None,
        "website": "https://www.centromilarepa.net/", "dietary_options": [], "geocoded": True,
        "claims": [("religion", "buddhist", "business_confirmed", None), ("denomination", "vajrayana", "business_confirmed", None)],
    },
]
# Pages of the tourism board that describe one physical place. Booking platforms are left out.
TOURISM_BOARD_PLACES = {
    "torino-piazza-castellovia-garibaldi-tourist-information": ("Ufficio del Turismo - Piazza Castello", "tourist_information"),
    "torino-piazza-carlo-felicein-front-porta-nuova-railway": ("Ufficio del Turismo - Piazza Carlo Felice", "tourist_information"),
    "torino-piazza-palazzo-di-citta-co-piu-punto-informativo": ("Ufficio del Turismo - Piazza Palazzo di Città", "tourist_information"),
    "torino-verdi-ufficio-del-turismo": ("Ufficio del Turismo - Via Verdi", "tourist_information"),
    "aeroporto-di-torino-ufficio-del-turismo": ("Ufficio del Turismo - Aeroporto di Torino", "tourist_information"),
    "baggy-lockers-luggage-storage-turin-porta-nuova": ("Baggy Lockers", "luggage_storage"),
    "deposito-bagagli-il-cuoio": ("Deposito Bagagli Il Cuoio", "luggage_storage"),
    "deposito-kipoint-torino-porta-nuova": ("Kipoint Torino Porta Nuova", "luggage_storage"),
    "lock-your-luggage": ("Lock Your Luggage", "luggage_storage"),
    "locker-for-you-store-and-enjoy-the-city": ("Locker For You", "luggage_storage"),
    "stow-and-go-torino": ("Stow&Go Torino", "luggage_storage"),
    "stow-your-bags-luggage-storage": ("Stow Your Bags", "luggage_storage"),
}
GEOCODED = {"locker-for-you-store-and-enjoy-the-city": (45.0642414, 7.6780393)}
# The two sights and the airport lie outside the search box, so their town is set by hand.
BEYOND_TURIN = {
    "way/322915733": "Caselle Torinese", "node/6316199196": "Caselle Torinese",
    "way/59175305": "Rivoli", "way/682538096": "Sant'Ambrogio di Torino",
}
DAY_TRIPS = {"way/59175305", "way/682538096"}

# The source renamed these places; the new name belongs to the same place.
SAME_PLACE_RENAMED = {"node/4733974235", "way/256484072", "node/2375940698", "node/4596535000", "node/9582972803", "node/13342547634"}

EXHIBITIONS = {
    "banksy-street-is-the-museum", "fan-ho-il-maestro-della-fotografia-di-hong-kong", "gabriele-basilico-paesaggio-industriale-olivetti",
    "giorgio-de-chirico", "lightning-mc-queen-at-the-museum", "marisa-merz-la-danza-delle-ore",
    "star-trek-60-sessant-anni-verso-il-futuro", "still-image-fotografie-di-jessica-lange",
}
CONCERTS = {"gigi-d-alessio-inalpi-arena-2026", "irama-in-concerto-2026", "il-volo-in-tour", "jingle-quartet-concert-to-mark-the-lighting-of-the-christmas-tree"}
FESTIVALS = {"sotto18-film-festival-2026", "luci-dartista", "natale-a-torino-2026-tutta-un-altra-luce", "christmas-village-in-turin-2026-27"}
EXTRA_INFORMATION = [
    {"kind": "event", "title": "Roberto Capucci. Vestire le muse", "category_key": "exhibition", "valid_from": "2026-11-06", "valid_to": "2027-02-28",
     "source_url": "https://www.fondazioneaccorsi-ometto.it/", "details": {"venue": "Museo Accorsi-Ometto"}},
    {"kind": "event", "title": "A tavolaaa!", "category_key": "exhibition", "valid_from": "2026-10-28", "valid_to": "2027-01-10",
     "source_url": "https://www.fondazioneaccorsi-ometto.it/", "details": {"venue": "Museo Accorsi-Ometto"}},
    {"kind": "event", "title": "Salone Internazionale del Libro di Torino, XXXIX edition", "category_key": "festival", "valid_from": "2027-05-13", "valid_to": "2027-05-17",
     "source_url": "https://www.salonelibro.it/", "details": {}},
    {"kind": "price", "title": "Torino+Piemonte Card", "category_key": "transport_tickets", "valid_from": "2025-03-03", "valid_to": None,
     "source_url": "https://turismotorino.org/en/visit/plan-your-trip/tourist-products/torino-piemonte-card",
     "details": {"currency": "EUR", "prices": {"24 hours (up to three free entries)": 29.90, "48 hours": 39.90, "72 hours": 45.90, "120 hours": 52.90, "72 hours junior, age 12-17": 18.90}}},
    {"kind": "price", "title": "GTT City 100 ticket, contactless payment", "category_key": "transport_tickets", "valid_from": None, "valid_to": None,
     "source_url": "https://www.gtt.to.it/cms/en/in-evidenza",
     "details": {"currency": "EUR", "prices": {"100 minutes, urban and suburban lines, one metro ride": 1.90}}},
    {"kind": "schedule", "title": "Friday prayers at the Omar Ibn al-Khattab mosque", "category_key": None, "valid_from": None, "valid_to": None,
     "place_key": "osm:way/190824630", "source_url": "https://www.moscheaomar.it/",
     "details": {"first_shift_starts": "12:30", "second_shift_starts": "13:30", "note": "Times can change slightly; check the official site. The sermon is in Arabic."}},
]
