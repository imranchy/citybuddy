"""TorinoBuddy tourism taxonomy. Existing category keys are unchanged.

Row format: key | en | it | fr | es | de | OSM selector. A selector on a key the
application does not know yet is a proposal for a future, approved collection.
"""

from app.core.place_catalog import CATEGORY_DEFINITIONS, DESTINATION_CATEGORIES

_TREE = {
    "food_dining|Food and dining|Ristorazione|Restauration|Gastronomía|Essen und Trinken": """
restaurant|Restaurant|Ristorante|Restaurant|Restaurante|Restaurant|
cafe|Café|Caffè|Café|Cafetería|Café|
fast_food|Fast food and street food|Fast food e cibo di strada|Restauration rapide et de rue|Comida rápida y callejera|Fast Food und Streetfood|
bakery|Bakery and pastry shop|Panetteria e pasticceria|Boulangerie et pâtisserie|Panadería y pastelería|Bäckerei und Konditorei|shop~bakery,pastry
ice_cream|Ice cream shop|Gelateria|Glacier|Heladería|Eisdiele|amenity=ice_cream
street_food|Street food|Cibo di strada|Cuisine de rue|Comida callejera|Streetfood|
piedmontese_cuisine|Piedmontese cuisine|Cucina piemontese|Cuisine piémontaise|Cocina piamontesa|Piemontesische Küche|cuisine~piedmontese,regional
italian_cuisine|Italian cuisine|Cucina italiana|Cuisine italienne|Cocina italiana|Italienische Küche|cuisine~italian,pizza
international_cuisine|International cuisine|Cucina internazionale|Cuisine internationale|Cocina internacional|Internationale Küche|""",
    "culture_attractions|Culture and attractions|Cultura e attrazioni|Culture et attractions|Cultura y atracciones|Kultur und Sehenswürdigkeiten": """
museum|Museum|Museo|Musée|Museo|Museum|
gallery|Art gallery|Galleria d'arte|Galerie d'art|Galería de arte|Kunstgalerie|
monument|Monument|Monumento|Monument|Monumento|Denkmal|
historic_site|Historic site|Sito storico|Site historique|Sitio histórico|Historische Stätte|
architectural_landmark|Architectural landmark|Architettura di rilievo|Édifice remarquable|Edificio emblemático|Architektonisches Wahrzeichen|
historic_university_site|Historic university site|Sede universitaria storica|Site universitaire historique|Sede universitaria histórica|Historischer Universitätsort|
attraction|Tourist attraction|Attrazione turistica|Attraction touristique|Atracción turística|Sehenswürdigkeit|
viewpoint|Viewpoint|Belvedere|Point de vue|Mirador|Aussichtspunkt|
library|Library|Biblioteca|Bibliothèque|Biblioteca|Bibliothek|
arts_centre|Arts centre|Centro culturale|Centre culturel|Centro cultural|Kulturzentrum|amenity=arts_centre
cultural_heritage_site|Cultural heritage site|Bene culturale|Site du patrimoine culturel|Patrimonio cultural|Kulturerbestätte|heritage=*
palace_castle|Palace or castle|Palazzo storico o castello|Palais ou château|Palacio o castillo|Palast oder Schloss|historic=castle""",
    "places_of_worship|Places of worship|Luoghi di culto|Lieux de culte|Lugares de culto|Gotteshäuser": """
church|Church|Chiesa|Église|Iglesia|Kirche|
cathedral|Cathedral|Cattedrale|Cathédrale|Catedral|Kathedrale|building=cathedral
mosque|Mosque|Moschea|Mosquée|Mezquita|Moschee|
synagogue|Synagogue|Sinagoga|Synagogue|Sinagoga|Synagoge|
hindu_temple|Hindu temple|Tempio induista|Temple hindou|Templo hindú|Hindu-Tempel|
buddhist_temple|Buddhist temple|Tempio buddhista|Temple bouddhiste|Templo budista|Buddhistischer Tempel|
gurdwara|Gurdwara|Gurdwara|Gurdwara|Gurdwara|Gurdwara|
prayer_facility|Prayer facility|Sala di preghiera|Salle de prière|Sala de oración|Gebetsraum|
place_of_worship|Other place of worship|Altro luogo di culto|Autre lieu de culte|Otro lugar de culto|Andere Gebetsstätte|
religious_heritage_site|Religious heritage site|Bene religioso storico|Patrimoine religieux|Patrimonio religioso|Religiöses Kulturerbe|historic+amenity=place_of_worship""",
    "transportation|Transportation|Trasporti|Transports|Transporte|Verkehr": """
metro_station|Metro station|Stazione della metropolitana|Station de métro|Estación de metro|U-Bahn-Station|station=subway
tram_stop|Tram stop|Fermata del tram|Arrêt de tram|Parada de tranvía|Straßenbahnhaltestelle|railway=tram_stop
bus_stop|Bus stop|Fermata dell'autobus|Arrêt de bus|Parada de autobús|Bushaltestelle|highway=bus_stop
railway_station|Railway station|Stazione ferroviaria|Gare|Estación de tren|Bahnhof|railway=station
bus_station|Bus station|Autostazione|Gare routière|Estación de autobuses|Busbahnhof|amenity=bus_station
airport|Airport|Aeroporto|Aéroport|Aeropuerto|Flughafen|aeroway=aerodrome
airport_transfer|Airport transfer|Collegamento aeroportuale|Navette aéroport|Traslado al aeropuerto|Flughafentransfer|
transport_tickets|Transport tickets|Biglietteria trasporti|Billetterie transports|Billetes de transporte|Fahrkartenverkauf|shop=ticket
bike_sharing|Bicycle rental|Noleggio biciclette|Location de vélos|Alquiler de bicicletas|Fahrradverleih|amenity=bicycle_rental""",
    "accommodation|Accommodation|Alloggi|Hébergement|Alojamiento|Unterkünfte": """
hotel|Hotel|Hotel|Hôtel|Hotel|Hotel|
hostel|Hostel|Ostello|Auberge de jeunesse|Albergue|Hostel|
guest_house|Guesthouse|Affittacamere e B&B|Maison d'hôtes|Casa de huéspedes|Gästehaus|tourism=guest_house
tourist_apartment|Tourist apartment|Appartamento turistico|Appartement de tourisme|Apartamento turístico|Ferienwohnung|tourism=apartment""",
    "shopping_markets|Shopping and markets|Shopping e mercati|Shopping et marchés|Compras y mercados|Einkaufen und Märkte": """
market|Market|Mercato|Marché|Mercado|Markt|
shopping_centre|Shopping centre|Centro commerciale|Centre commercial|Centro comercial|Einkaufszentrum|
supermarket|Supermarket|Supermercato|Supermarché|Supermercado|Supermarkt|
souvenir_shop|Souvenir shop|Negozio di souvenir|Boutique de souvenirs|Tienda de recuerdos|Souvenirladen|shop=gift
local_specialty_shop|Local specialty shop|Negozio di specialità locali|Produits du terroir|Tienda de especialidades|Feinkostladen|shop~deli,cheese,chocolate,confectionery,wine""",
    "nature_recreation|Nature and recreation|Natura e tempo libero|Nature et loisirs|Naturaleza y ocio|Natur und Erholung": """
park|Park|Parco|Parc|Parque|Park|
garden|Garden|Giardino|Jardin|Jardín|Garten|
playground|Playground|Area giochi|Aire de jeux|Parque infantil|Spielplatz|
walking_route|Walking route|Percorso a piedi|Itinéraire à pied|Ruta a pie|Wanderweg|route=hiking
day_trip|Nearby day trip|Gita nei dintorni|Excursion à proximité|Excursión cercana|Tagesausflug|
sports_centre|Sports centre|Centro sportivo|Centre sportif|Centro deportivo|Sportzentrum|
fitness_centre|Fitness centre|Palestra|Salle de sport|Gimnasio|Fitnessstudio|""",
    "entertainment_nightlife|Entertainment and nightlife|Intrattenimento e vita notturna|Divertissement et vie nocturne|Ocio y vida nocturna|Unterhaltung und Nachtleben": """
bar|Bar|Bar|Bar|Bar|Bar|
pub|Pub|Pub|Pub|Pub|Pub|
nightclub|Nightclub|Discoteca|Boîte de nuit|Discoteca|Nachtclub|
theatre|Theatre|Teatro|Théâtre|Teatro|Theater|
cinema|Cinema|Cinema|Cinéma|Cine|Kino|amenity=cinema
music_venue|Music venue|Locale per concerti|Salle de concert|Sala de conciertos|Konzertlokal|""",
    "events|Events|Eventi|Événements|Eventos|Veranstaltungen": """
festival|Festival|Festival|Festival|Festival|Festival|
exhibition|Exhibition|Mostra|Exposition|Exposición|Ausstellung|
concert|Concert|Concerto|Concert|Concierto|Konzert|
sporting_event|Sporting event|Evento sportivo|Événement sportif|Evento deportivo|Sportveranstaltung|
cultural_activity|Temporary cultural activity|Attività culturale temporanea|Activité culturelle temporaire|Actividad cultural temporal|Kulturelle Veranstaltung|""",
    "essential_services|Essential tourist services|Servizi essenziali per turisti|Services essentiels aux touristes|Servicios esenciales para turistas|Wichtige Dienste für Touristen": """
tourist_information|Tourist information|Informazioni turistiche|Office de tourisme|Información turística|Touristeninformation|
hospital|Hospital|Ospedale|Hôpital|Hospital|Krankenhaus|amenity=hospital
pharmacy|Pharmacy|Farmacia|Pharmacie|Farmacia|Apotheke|amenity=pharmacy
emergency_service|Police and emergency service|Polizia e servizi di emergenza|Police et services d'urgence|Policía y emergencias|Polizei und Notdienste|amenity=police
public_toilet|Public toilet|Bagno pubblico|Toilettes publiques|Aseo público|Öffentliche Toilette|amenity=toilets
luggage_storage|Luggage storage|Deposito bagagli|Consigne à bagages|Consigna de equipaje|Gepäckaufbewahrung|amenity=luggage_locker""",
    "local_community|Local community|Comunità locale|Vie locale|Comunidad local|Nachbarschaft": """
community_centre|Community centre|Centro comunitario|Centre communautaire|Centro comunitario|Gemeinschaftszentrum|""",
}
# Kept because the application already uses them, but of marginal tourism value.
OUTSIDE_CORE_SCOPE = {"local_community", "community_centre", "fitness_centre", "sports_centre"}

ATTRIBUTES = {
    "dietary": ["halal", "kosher", "vegetarian", "vegan", "gluten_free"],
    "dietary_statuses": [
        "certified", "business_confirmed", "third_party_reported", "partial",
        "conflicting", "explicitly_negative", "unverified",
    ],
    "alcohol_availability": ["serves_alcohol", "no_alcohol", "unknown"],
    "cuisine": ["local_piedmontese", "other"],
    "worship": ["religion", "denomination", "prayer_facilities", "visiting_rules", "service_times"],
    "accessibility": ["wheelchair", "wheelchair_toilet", "tactile_paving", "hearing_loop", "step_free_access"],
}
_LANGUAGES = ("en", "it", "fr", "es", "de")


def categories() -> list[dict]:
    """Flat list, parents first."""

    result = []
    for head, body in _TREE.items():
        group, *labels = head.split("|")
        result.append({
            "key": group, "parent_key": None, "labels": dict(zip(_LANGUAGES, labels, strict=True)),
            "is_assignable": False, "in_core_scope": group not in OUTSIDE_CORE_SCOPE,
        })
        for line in body.strip().splitlines():
            key, *labels, selector = line.split("|")
            result.append({
                "key": key, "parent_key": group, "labels": dict(zip(_LANGUAGES, labels, strict=True)),
                "is_assignable": True, "in_core_scope": key not in OUTSIDE_CORE_SCOPE,
                "used_by_application": key in DESTINATION_CATEGORIES,
                "proposed_osm_selector": selector or None,
            })
    return result


def group_of() -> dict[str, str]:
    return {item["key"]: item["parent_key"] for item in categories() if item["parent_key"]}


def document() -> dict:
    items = categories()
    missing = {definition.key for definition in CATEGORY_DEFINITIONS} - {item["key"] for item in items}
    if missing:
        raise ValueError(f"Application categories missing from the taxonomy: {sorted(missing)}")
    return {
        "name": "TorinoBuddy tourism taxonomy", "version": "1.1.0", "languages": list(_LANGUAGES),
        "rules": [
            "places.category holds the single primary category; place_categories holds every category.",
            "Dietary, worship and accessibility details are sourced claims, never categories.",
            "An absent claim means unknown. It is never a negative answer.",
            "Immigration, residence-permit and university administration services are out of scope.",
        ],
        "categories": items, "attributes": ATTRIBUTES,
    }
