"""What each source says about halal food in Turin, read one page at a time on 20 December 2026.

A finding repeats what a source states. It never follows from a cuisine, a name or a nationality.
Kinds: certificate, business, business_partial, third_party, third_party_partial, community, negative, none.
`stored` findings may become claims. Zabihah's terms forbid automated data collection, so its
listings are pointers for a person and are not copied into the database.
"""

READ_ON = "2026-12-20T03:20:00Z"
_DEMIR = "https://heyzine.com/flip-book/9703f46f9c.html"
_SINDBAD = "https://heyzine.com/flip-book/3fd0d0c5a4.html"
_BULLY = "https://bullychicken.it/menu/"
_NIGHT = "https://2night.it/8ada0b-/kebab-torino.html"
_DOMANI = ("https://www.editorialedomani.it/idee/cultura/torino-jigeenyi-ristorante-africano-porta-palazzo-"
           "lavoro-afrodiscendenti-chef-cibo-domani-bph2uyzn")
_ZABIHAH = "https://www.zabihah.com/restaurants/{}-7767-11ef-95ae-6045bdeb9f57"
_OSM = "https://www.openstreetmap.org/"


def found(kind: str, source: str, url: str, says: str, scope: str = "not stated", alcohol: str = "not stated", stored: bool = False) -> dict:
    return {"kind": kind, "source": source, "url": url, "says": says, "scope": scope, "alcohol": alcohol, "stored": stored}


def _demir(way: str) -> list[dict]:
    return [
        found("business", "Menu linked from the restaurant's website", _DEMIR, "Tutte le materie prime utilizzate e i prodotti finiti sono HALAL",
              "entire menu", "none listed on the drinks page", True),
        found("third_party", "2night article", _NIGHT, "la carne è halal", "meat", "not served", True),
        *([found("third_party", "Zabihah listing", _ZABIHAH.format("cb395c94"), "Restaurant states it serves halal food", "entire menu", "served")] if way.endswith("304") else []),
    ]


_BULLY_FINDING = found("business_partial", "Official website", _BULLY, "In tutti e due i Bully la carne è certificata halal (no certifier named); three burgers contain bacon",
                       "chicken; three burgers contain bacon", "none listed on the menu", True)


def _horas(listing: str) -> list[dict]:
    return [found("third_party", "Zabihah listing", _ZABIHAH.format(listing), "Restaurant states it serves halal food", "entire menu")]



# key: (name, address, area or None, findings). Keys starting with "lead:" are not in any data release.
ASSESSED: dict[str, tuple[str, str, list[dict]]] = {
    "osm:way/451196254": ("Da Demir", "Via Frejus 4", _demir("way/451196254")),
    "osm:way/294970304": ("Da Demir", "Piazza Adriano 6f", _demir("way/294970304")),
    "official_website:bismillahristorante.it": ("Bismillah Bangla Restaurant", "Corso Emilia 1/E", [
        found("business", "Official website", "https://bismillahristorante.it/", "100% halal; certified halal ingredients (no certifier named)", "entire menu", stored=True)]),
    "osm:node/7042172941": ("Sindbad", "Via Milano 10", [
        found("business", "The restaurant's own menu", _SINDBAD, "HALAL FOOD on the menu cover; the sign in its photo also says halal in Arabic", "stated for the restaurant as a whole",
              "only alcohol-free beer on the menu", True),
        found("third_party", "OpenStreetMap tag", _OSM + "node/7042172941", "diet:halal=yes", stored=True),
        found("community", "pos.do listing and reviews", "https://pos.do/en/torino/restaurant/sindbad-torino", "Guests describe the food as halal", alcohol="listing says it is served")]),
    "official_website:belchicken.com/torino": ("Belchicken Torino", "Corso Giulio Cesare 31", [
        found("business", "Official website of the brand", "https://belchicken.com/faqs/", "all of our products are produced with 100% halal ingredients",
              "entire menu (statement for the whole brand)", stored=True)]),
    "official_website:bullychicken.it/giordano": ("Bully Chicken Giordano", "Via Giordano Bruno 210", [_BULLY_FINDING]),
    "official_website:bullychicken.it/respighi": ("Bully Chicken Respighi", "Piazza Respighi 5", [_BULLY_FINDING]),
    "osm:node/7023679847": ("Burgez", "Via Giovanni Giolitti 16", [
        found("business_partial", "Official website", "https://burgez.com/menu", "Chicken Burgez: tenero petto di pollo halal fritto", "chicken only", stored=True),
        found("third_party_partial", "Mentelocale article, 30 November 2026", "https://www.mentelocale.it/torino/149026-burgez-torna-a-torino-tra-le-novit-gli-smash-burger-veggie-e-halal.htm",
              "Chicken Burgez, con pollo halal", "chicken only")]),
    "osm:node/4733619513": ("Circolo Arci Jigeenyi", "Via Borgo Dora 3o", [
        found("third_party", "Domani newspaper, 24 February 2026", _DOMANI, "A worker says: qui la cucina è halal", "kitchen", stored=True)]),
    "osm:node/4733630385": ("Ethnic Supermarket", "Corso Giulio Cesare 31i", [
        found("third_party", "OpenStreetMap tag", _OSM + "node/4733630385", "diet:halal=yes", stored=True)]),
    "osm:node/1914340757": ("Horas Kebab", "Via Claudio Luigi Berthollet 24", _horas("cb3d995c")),
    "osm:node/6990585013": ("Horas Kebab", "Corso Vittorio Emanuele II 29a", _horas("cb3d7af5")),
    "osm:node/6654632094": ("Re Kebab", "Corso Vittorio Emanuele II 129", [
        found("third_party", "Zabihah listing", _ZABIHAH.format("cb446bc0"), "A halal certificate was seen on display; no certifier or date given", "entire menu", "served")]),
    "lead:casa-del-kebap": ("Casa del Kebap / KebaP TorinO", "Via Monginevro 71", [
        found("third_party_partial", "Zabihah listing", _ZABIHAH.format("cb4631cc"), "Some dishes are not halal", "part of the menu", "served"),
        found("third_party_partial", "pos.do listing", "https://pos.do/en/torino/restaurant/kebap-torino", "Disponiamo anche di opzioni halal", "some options")]),
    "lead:flavor-of-persia": ("Flavor of Persia", "Via San Massimo 38", [found("third_party", "Zabihah listing", _ZABIHAH.format("cb77b3c5"), "Restaurant states it serves halal food", "entire menu", "served")]),
    "lead:kashmir": ("Kashmir Ristorante Indiano & Fast Food", "Via Saluzzo 17", [found("third_party", "Zabihah listing", _ZABIHAH.format("cb3959e2"), "A halal sign was seen on display", "entire menu", "served")]),
    "lead:chicken-n-chicken-cesare": ("Chicken N Chicken", "Corso Giulio Cesare 162", [found("third_party", "Zabihah listing", _ZABIHAH.format("cb050cfa"), "Restaurant states it serves halal food", "entire menu", "not served")]),
    "osm:node/9209993596": ("Bella Istanbul", "Corso Traiano 57d", [
        found("third_party", "pos.do listing", "https://pos.do/en/corso-traiano/restaurant/bella-istanbul-2", "The menu features halal food (text written by the directory)")]),
    "osm:node/2282420099": ("Ramen", "Via Melchiorre Gioia 11a", [found("third_party", "OpenStreetMap tag, last edited February 2024", _OSM + "node/2282420099", "diet:halal=yes")]),
    "osm:node/7785582326": ("Mr Shawarma", "Via Gambasca 4b", [
        found("community", "pos.do listing and reviews", "https://pos.do/en/via-gambasca/restaurant/mr-shawarma",
              "Listing text says certified halal and names no certifier; guests say fully halal", "entire menu", "conflicting: one guest says none is sold, the listing mentions beer")]),
    "lead:morhaba": ("Morhaba", "Piazza Bengasi 16/A", [
        found("community", "pos.do listing and reviews", "https://pos.do/en/torino/restaurant/morhaba-torino", "A guest calls it a good halal restaurant", alcohol="a guest says none is served")]),
    "osm:node/13599257751": ("La Terrasanta", "Via Madama Cristina 77", [found("community", "Mapstr user note", "https://mapstr.com/place/y9ClZ9AL2f", "100% halal", "entire menu")]),
    "osm:node/320878239": ("Turkish Kebap (Istambul Kebap in OpenStreetMap)", "Corso San Martino 5f", [
        found("community", "pos.do reviews", "https://pos.do/en/torino/restaurant/turkish-kebap-5", "Two guests mention halal food")]),
    "lead:cleopatra": ("Cleopatra Pizza & Kebab", "Via Monginevro 5", [found("community", "Haliago community list", "https://haliago.com/en/restaurants-halal/torino/cleopatra-pizza-kebab-8cuZcO", "100% halal", "entire menu", "not served")]),
    "lead:ciao-pollo": ("Ciao Pollo", "Via Montebello 22/F", [found("community", "Haliago community list", "https://haliago.com/fr/restaurants-halal/torino/100-halal", "100% halal; its own website does not mention it", "entire menu", "served")]),
    "osm:node/1371723272": ("Ristorante Blu Marino", "Corso Filippo Turati", [found("negative", "OpenStreetMap tag", _OSM + "node/1371723272", "diet:halal=no", stored=True)]),
    "osm:node/9768127883": ("Paolo Bistrot", "Corso Dante Alighieri 2", [found("negative", "OpenStreetMap tag", _OSM + "node/9768127883", "diet:halal=no", stored=True)]),
    "osm:way/240470753": ("Pam", "Via Piscina", [found("negative", "OpenStreetMap tag", _OSM + "way/240470753", "diet:halal=no", stored=True)]),
    "osm:way/370421368": ("MD", "Corso Orbassano", [found("negative", "OpenStreetMap tag", _OSM + "way/370421368", "diet:halal=no", stored=True)]),
}
# Seen only in search results, in a name, or on a page that says nothing about halal.
OTHER_LEADS = {
    "lead:chicken-n-chicken-vittorio": ("Chicken N Chicken", "Corso Vittorio Emanuele II 29", "Reported as closed; the address now belongs to Horas Kebab"),
    "lead:sindbad-san-martino": ("Ristorante Sindbad HALAL", "Corso San Martino 10", "The word halal is only in the name; the directory text is generated"),
    "lead:istanbul-pizza-star": ("Istanbul Pizza Star Kebab", "Via Nizza 227", "Search result only; no readable statement"),
    "lead:owambe": ("Owambe", "Via Tolmino 50", "A menu directory uses halal as a label and also lists beer and wine"),
    "lead:easy-tavola": ("Easy@Tavola", "Via Cavour", "A search summary mentions halal dishes; the article text could not be confirmed"),
    "lead:skassasmash": ("SkassaSmash", "Via Madama Cristina 73A", "Social media video only; the official website does not mention halal"),
    "lead:dirty-fing": ("Dirty Fing Burgers", "Via Belfiore 9", "One review in a search result"),
    "lead:hala-baghdad": ("Hala Baghdad", "Via Berthollet 4bis", "A directory category without any statement"),
    "osm:node/13888371902": ("Casa tua", "Via Bologna 39f", "Social media video only"),
    "osm:node/14023719853": ("Zaatarito", "Corso San Maurizio 46/F", "Social media video only; its website is not finished"),
    "osm:node/13123756741": ("Via Beirut", "Via Bonafous 7/m", "Review site label only"),
    "osm:node/4239258465": ("Al Jazira", "Via Borgo Dora 26", "Directory category only; OpenStreetMap says no alcohol, which does not settle halal"),
    "osm:node/10572800655": ("Al Andalus", "Via Gianfrancesco Fiochetto", "Directory category only"),
    "osm:node/3451906134": ("Kirkuk Kaffé", "Via Carlo Alberto 16/BIS-18", "Its own website does not mention halal"),
    "osm:node/12717112672": ("Kebabbo", "Corso Regina Margherita", "Its own website does not mention halal"),
    "osm:node/13634000259": ("FALCO PIZZA KEBAB", "Corso Alessandro Tassoni 59f", "Its own website does not mention halal"),
}

_OWN = {"attribution": "Official website of the place", "license": "Facts only, no text copied"}
_BULLY_HOURS = "Mo-Fr 12:00-15:00,18:00-22:30; Sa,Su 12:00-22:30"
# New to every release: (source id, page, licence, values, details shown on the official page).
NEW_PLACES = [
    ("bullychicken.it/giordano", _BULLY, _OWN, {
        "name": "Bully Chicken Giordano", "address": "Via Giordano Bruno 210", "latitude": 45.0306657, "longitude": 7.6550733, "website": "https://bullychicken.it/", "opening_hours": _BULLY_HOURS,
        "description": "Italian fried and grilled chicken in the Lingotto area. The business says its chicken is halal; three of its burgers contain bacon."}, {"phone": "+393533706467", "temporary_closure": "2026-12-21 to 2027-01-06"}),
    # The website gives rounded coordinates for this branch, so the house number was looked up in OpenStreetMap.
    ("bullychicken.it/respighi", _BULLY, _OWN, {
        "name": "Bully Chicken Respighi", "address": "Piazza Respighi 5", "latitude": 45.0926943, "longitude": 7.7039884, "website": "https://bullychicken.it/", "opening_hours": _BULLY_HOURS,
        "description": "Italian fried and grilled chicken in Barriera di Milano, opened in September 2026. The business says its chicken is halal; three of its burgers contain bacon."}, {"phone": "+393533706467", "temporary_closure": "2026-12-21 to 2027-01-06"}),
    ("belchicken.com/torino", "https://belchicken.com/restaurants/", _OWN, {
        "name": "Belchicken Torino", "address": "Corso Giulio Cesare 31", "latitude": 45.0837279, "longitude": 7.6879802, "website": "https://belchicken.com/",
        "description": "Branch of a Belgian fried chicken chain near Porta Palazzo. The brand says that all its products use halal ingredients."}, {}),
]
# Taken from the full collection, where it waited for a confirmed detail. Its menu is now read.
FROM_COLLECTION = {"osm:node/7042172941": {
    "website": _SINDBAD, "description": "Egyptian restaurant with kebab, falafel and pizza, open since 1994. Its own menu says that the food is halal."}}
# (claim type, value, status, source, page, evidence)
CLAIMS = {
    **{key: [("diet_halal", "yes", "business_confirmed", "official_website", _DEMIR, "Tutte le materie prime utilizzate e i prodotti finiti sono HALAL"),
             ("halal_menu_scope", "entire menu", "business_confirmed", "official_website", _DEMIR, "Tutte le materie prime utilizzate e i prodotti finiti sono HALAL")]
       for key in ("osm:way/451196254", "osm:way/294970304")},
    "osm:node/7042172941": [
        ("diet_halal", "yes", "business_confirmed", "official_website", _SINDBAD, "HALAL FOOD, on the cover of the menu"),
        ("halal_menu_scope", "stated for the restaurant as a whole, not dish by dish", "business_confirmed", "official_website", _SINDBAD, "HALAL FOOD, on the cover of the menu"),
        ("alcohol", "only alcohol-free beer on the menu", "business_confirmed", "official_website", _SINDBAD, "BIRRA ANALCOLICA is the only beer on the drinks page")],
    "official_website:belchicken.com/torino": [
        ("diet_halal", "yes", "business_confirmed", "official_website", "https://belchicken.com/faqs/", "all of our products are produced with 100% halal ingredients"),
        ("halal_menu_scope", "entire menu (statement for the whole brand)", "business_confirmed", "official_website", "https://belchicken.com/faqs/", "all of our products are produced with 100% halal ingredients")],
    **{f"official_website:bullychicken.it/{branch}": [
        ("diet_halal", "chicken only", "partial", "official_website", _BULLY, "In tutti e due i Bully la carne è certificata halal; no certifier is named"),
        ("halal_menu_scope", "specific meat types; three burgers contain bacon", "business_confirmed", "official_website", "https://bullychicken.it/blog/fried-chicken-turin/", "three burgers come with crispy bacon"),
        ("cuisine", "chicken;burger", "business_confirmed", "official_website", _BULLY, "chicken burgers, strips and wings")]
       for branch in ("giordano", "respighi")},
    "osm:node/4733619513": [
        ("diet_halal", "yes", "third_party_reported", "domani", _DOMANI, "A worker quoted in the article: qui la cucina è halal"),
        ("halal_menu_scope", "kitchen, as described in a newspaper article", "third_party_reported", "domani", _DOMANI, "qui la cucina è halal")],
}
HALAL_TAG = {"osm:node/7042172941", "official_website:belchicken.com/torino", "osm:node/4733619513"}  # partial offers stay out of the filter

# Where the search went: (source, address, type, access and terms, use).
SOURCES = [
    ("Official websites and menus of restaurants", "see source_url in halal_verification_report.csv", "official", "Public pages; robots.txt respected", "Facts with a link; short quotations as evidence"),
    ("OpenStreetMap", "https://www.openstreetmap.org/copyright", "open data", "ODbL 1.0", "Places, cuisine and diet:halal tags"),
    ("2night", "https://2night.it/8ada0b-/kebab-torino.html", "article", "No open licence; one fact with credit", "Da Demir, already recorded earlier"),
    ("Domani", "https://www.editorialedomani.it/", "newspaper", "No open licence; one fact with credit", "Circolo Arci Jigeenyi"),
    ("Mentelocale", "https://www.mentelocale.it/torino/", "local news", "No open licence", "Confirms the recorded Burgez claim; not stored"),
    ("Zabihah", "https://www.zabihah.com/", "halal directory", "Terms forbid automated data collection", "Eight listings read one by one as pointers; not stored in the database"),
    ("Haliago", "https://haliago.com/fr/restaurants-halal/torino", "community list", "Public pages", "Leads only"),
    ("pos.do", "https://pos.do/", "directory with guest reviews", "Public pages, five seconds between requests", "Leads only; part of the text is written by the directory"),
    ("Mapstr", "https://mapstr.com/", "community map", "Public pages", "Leads only"),
    ("Swipein", "https://www.swipein.restaurant/", "directory", "Public pages", "Not used as evidence; its text is generated"),
    ("Sluurpy, Piatti.menu", "https://www.sluurpy.it/torino/halal", "directories", "Public pages", "Labels without statements; leads only"),
    ("Guida Torino", "https://www.guidatorino.com/?p=1835", "city guide", "No open licence", "Confirms that places exist; says nothing about halal"),
    ("TableJourney", "https://tablejourney.com/italy/turin/dietary/halal/", "directory", "Public pages", "Copies Zabihah and mixes up names; not used as evidence"),
    ("Halalfoodle, HalalFoodNearMe, HalalTrip, laterrasanta.it", "robots.txt of each site", "directories and one restaurant", "Automated reading not allowed", "Not read"),
    ("Gambero Rosso, Restaurant Guru, Spotted by Locals", "HTTP 403", "press and directories", "Refused the reader", "Not read; the refusal was not bypassed"),
    ("TripAdvisor, Yelp, Just Eat, Facebook, TikTok, Instagram", "search results only", "reviews and social media", "Pages were not opened", "Names used as leads only"),
    ("Halal certification bodies", "web search", "official registers", "No public list of certified restaurants in Turin was found", "No place is recorded as certified"),
]
