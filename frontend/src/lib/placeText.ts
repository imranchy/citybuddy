// Words that belong to places: categories, food, opening hours and card texts.
// Names, addresses and original descriptions come from the data and stay as they are.
import type { Language } from "@/types/language";

const CATEGORIES: Record<Language, Record<string, string>> = {
  "en": {
    "airport": "Airport",
    "arts_centre": "Arts centre",
    "attraction": "Tourist attraction",
    "bakery": "Bakery and pastry shop",
    "bar": "Bar",
    "bike_sharing": "Bicycle rental",
    "buddhist_temple": "Buddhist temple",
    "bus_station": "Bus station",
    "cafe": "Café",
    "church": "Church",
    "cinema": "Cinema",
    "community_centre": "Community centre",
    "emergency_service": "Police and emergency service",
    "fast_food": "Fast food and street food",
    "fitness_centre": "Fitness centre",
    "gallery": "Art gallery",
    "garden": "Garden",
    "guest_house": "Guesthouse",
    "gurdwara": "Gurdwara",
    "hindu_temple": "Hindu temple",
    "historic_site": "Historic site",
    "hospital": "Hospital",
    "hostel": "Hostel",
    "hotel": "Hotel",
    "ice_cream": "Ice cream shop",
    "library": "Library",
    "local_specialty_shop": "Local specialty shop",
    "luggage_storage": "Luggage storage",
    "market": "Market",
    "metro_station": "Metro station",
    "monument": "Monument",
    "mosque": "Mosque",
    "museum": "Museum",
    "music_venue": "Music venue",
    "nightclub": "Nightclub",
    "park": "Park",
    "pharmacy": "Pharmacy",
    "place_of_worship": "Other place of worship",
    "playground": "Playground",
    "pub": "Pub",
    "public_toilet": "Public toilet",
    "railway_station": "Railway station",
    "restaurant": "Restaurant",
    "shopping_centre": "Shopping centre",
    "souvenir_shop": "Souvenir shop",
    "sports_centre": "Sports centre",
    "supermarket": "Supermarket",
    "synagogue": "Synagogue",
    "theatre": "Theatre",
    "tourist_apartment": "Tourist apartment",
    "tourist_information": "Tourist information",
    "tram_stop": "Tram stop",
    "transport_tickets": "Transport tickets",
    "viewpoint": "Viewpoint"
  },
  "it": {
    "airport": "Aeroporto",
    "arts_centre": "Centro culturale",
    "attraction": "Attrazione turistica",
    "bakery": "Panetteria e pasticceria",
    "bar": "Bar",
    "bike_sharing": "Noleggio biciclette",
    "buddhist_temple": "Tempio buddhista",
    "bus_station": "Autostazione",
    "cafe": "Caffè",
    "church": "Chiesa",
    "cinema": "Cinema",
    "community_centre": "Centro comunitario",
    "emergency_service": "Polizia e servizi di emergenza",
    "fast_food": "Fast food e cibo di strada",
    "fitness_centre": "Palestra",
    "gallery": "Galleria d'arte",
    "garden": "Giardino",
    "guest_house": "Affittacamere e B&B",
    "gurdwara": "Gurdwara",
    "hindu_temple": "Tempio induista",
    "historic_site": "Sito storico",
    "hospital": "Ospedale",
    "hostel": "Ostello",
    "hotel": "Hotel",
    "ice_cream": "Gelateria",
    "library": "Biblioteca",
    "local_specialty_shop": "Negozio di specialità locali",
    "luggage_storage": "Deposito bagagli",
    "market": "Mercato",
    "metro_station": "Stazione della metropolitana",
    "monument": "Monumento",
    "mosque": "Moschea",
    "museum": "Museo",
    "music_venue": "Locale per concerti",
    "nightclub": "Discoteca",
    "park": "Parco",
    "pharmacy": "Farmacia",
    "place_of_worship": "Altro luogo di culto",
    "playground": "Area giochi",
    "pub": "Pub",
    "public_toilet": "Bagno pubblico",
    "railway_station": "Stazione ferroviaria",
    "restaurant": "Ristorante",
    "shopping_centre": "Centro commerciale",
    "souvenir_shop": "Negozio di souvenir",
    "sports_centre": "Centro sportivo",
    "supermarket": "Supermercato",
    "synagogue": "Sinagoga",
    "theatre": "Teatro",
    "tourist_apartment": "Appartamento turistico",
    "tourist_information": "Informazioni turistiche",
    "tram_stop": "Fermata del tram",
    "transport_tickets": "Biglietteria trasporti",
    "viewpoint": "Belvedere"
  },
  "es": {
    "airport": "Aeropuerto",
    "arts_centre": "Centro cultural",
    "attraction": "Atracción turística",
    "bakery": "Panadería y pastelería",
    "bar": "Bar",
    "bike_sharing": "Alquiler de bicicletas",
    "buddhist_temple": "Templo budista",
    "bus_station": "Estación de autobuses",
    "cafe": "Cafetería",
    "church": "Iglesia",
    "cinema": "Cine",
    "community_centre": "Centro comunitario",
    "emergency_service": "Policía y emergencias",
    "fast_food": "Comida rápida y callejera",
    "fitness_centre": "Gimnasio",
    "gallery": "Galería de arte",
    "garden": "Jardín",
    "guest_house": "Casa de huéspedes",
    "gurdwara": "Gurdwara",
    "hindu_temple": "Templo hindú",
    "historic_site": "Sitio histórico",
    "hospital": "Hospital",
    "hostel": "Albergue",
    "hotel": "Hotel",
    "ice_cream": "Heladería",
    "library": "Biblioteca",
    "local_specialty_shop": "Tienda de especialidades",
    "luggage_storage": "Consigna de equipaje",
    "market": "Mercado",
    "metro_station": "Estación de metro",
    "monument": "Monumento",
    "mosque": "Mezquita",
    "museum": "Museo",
    "music_venue": "Sala de conciertos",
    "nightclub": "Discoteca",
    "park": "Parque",
    "pharmacy": "Farmacia",
    "place_of_worship": "Otro lugar de culto",
    "playground": "Parque infantil",
    "pub": "Pub",
    "public_toilet": "Aseo público",
    "railway_station": "Estación de tren",
    "restaurant": "Restaurante",
    "shopping_centre": "Centro comercial",
    "souvenir_shop": "Tienda de recuerdos",
    "sports_centre": "Centro deportivo",
    "supermarket": "Supermercado",
    "synagogue": "Sinagoga",
    "theatre": "Teatro",
    "tourist_apartment": "Apartamento turístico",
    "tourist_information": "Información turística",
    "tram_stop": "Parada de tranvía",
    "transport_tickets": "Billetes de transporte",
    "viewpoint": "Mirador"
  },
  "de": {
    "airport": "Flughafen",
    "arts_centre": "Kulturzentrum",
    "attraction": "Sehenswürdigkeit",
    "bakery": "Bäckerei und Konditorei",
    "bar": "Bar",
    "bike_sharing": "Fahrradverleih",
    "buddhist_temple": "Buddhistischer Tempel",
    "bus_station": "Busbahnhof",
    "cafe": "Café",
    "church": "Kirche",
    "cinema": "Kino",
    "community_centre": "Gemeinschaftszentrum",
    "emergency_service": "Polizei und Notdienste",
    "fast_food": "Fast Food und Streetfood",
    "fitness_centre": "Fitnessstudio",
    "gallery": "Kunstgalerie",
    "garden": "Garten",
    "guest_house": "Gästehaus",
    "gurdwara": "Gurdwara",
    "hindu_temple": "Hindu-Tempel",
    "historic_site": "Historische Stätte",
    "hospital": "Krankenhaus",
    "hostel": "Hostel",
    "hotel": "Hotel",
    "ice_cream": "Eisdiele",
    "library": "Bibliothek",
    "local_specialty_shop": "Feinkostladen",
    "luggage_storage": "Gepäckaufbewahrung",
    "market": "Markt",
    "metro_station": "U-Bahn-Station",
    "monument": "Denkmal",
    "mosque": "Moschee",
    "museum": "Museum",
    "music_venue": "Konzertlokal",
    "nightclub": "Nachtclub",
    "park": "Park",
    "pharmacy": "Apotheke",
    "place_of_worship": "Andere Gebetsstätte",
    "playground": "Spielplatz",
    "pub": "Pub",
    "public_toilet": "Öffentliche Toilette",
    "railway_station": "Bahnhof",
    "restaurant": "Restaurant",
    "shopping_centre": "Einkaufszentrum",
    "souvenir_shop": "Souvenirladen",
    "sports_centre": "Sportzentrum",
    "supermarket": "Supermarkt",
    "synagogue": "Synagoge",
    "theatre": "Theater",
    "tourist_apartment": "Ferienwohnung",
    "tourist_information": "Touristeninformation",
    "tram_stop": "Straßenbahnhaltestelle",
    "transport_tickets": "Fahrkartenverkauf",
    "viewpoint": "Aussichtspunkt"
  },
  "fr": {
    "airport": "Aéroport",
    "arts_centre": "Centre culturel",
    "attraction": "Attraction touristique",
    "bakery": "Boulangerie et pâtisserie",
    "bar": "Bar",
    "bike_sharing": "Location de vélos",
    "buddhist_temple": "Temple bouddhiste",
    "bus_station": "Gare routière",
    "cafe": "Café",
    "church": "Église",
    "cinema": "Cinéma",
    "community_centre": "Centre communautaire",
    "emergency_service": "Police et services d'urgence",
    "fast_food": "Restauration rapide et de rue",
    "fitness_centre": "Salle de sport",
    "gallery": "Galerie d'art",
    "garden": "Jardin",
    "guest_house": "Maison d'hôtes",
    "gurdwara": "Gurdwara",
    "hindu_temple": "Temple hindou",
    "historic_site": "Site historique",
    "hospital": "Hôpital",
    "hostel": "Auberge de jeunesse",
    "hotel": "Hôtel",
    "ice_cream": "Glacier",
    "library": "Bibliothèque",
    "local_specialty_shop": "Produits du terroir",
    "luggage_storage": "Consigne à bagages",
    "market": "Marché",
    "metro_station": "Station de métro",
    "monument": "Monument",
    "mosque": "Mosquée",
    "museum": "Musée",
    "music_venue": "Salle de concert",
    "nightclub": "Boîte de nuit",
    "park": "Parc",
    "pharmacy": "Pharmacie",
    "place_of_worship": "Autre lieu de culte",
    "playground": "Aire de jeux",
    "pub": "Pub",
    "public_toilet": "Toilettes publiques",
    "railway_station": "Gare",
    "restaurant": "Restaurant",
    "shopping_centre": "Centre commercial",
    "souvenir_shop": "Boutique de souvenirs",
    "sports_centre": "Centre sportif",
    "supermarket": "Supermarché",
    "synagogue": "Synagogue",
    "theatre": "Théâtre",
    "tourist_apartment": "Appartement de tourisme",
    "tourist_information": "Office de tourisme",
    "tram_stop": "Arrêt de tram",
    "transport_tickets": "Billetterie transports",
    "viewpoint": "Point de vue"
  }
};

const GROUPS: Record<Language, Record<string, string>> = {
  "en": {
    "food_drink": "Food & drink",
    "nightlife": "Nightlife",
    "learning_community": "Learning & community",
    "transport": "Transport",
    "essential_services": "Essential services",
    "culture_attractions": "Culture and attractions",
    "nature_recreation": "Nature and recreation",
    "shopping_markets": "Shopping and markets",
    "places_of_worship": "Places of worship",
    "accommodation": "Accommodation"
  },
  "it": {
    "food_drink": "Cibo e bevande",
    "nightlife": "Vita notturna",
    "learning_community": "Cultura e comunità",
    "transport": "Trasporti",
    "essential_services": "Servizi essenziali",
    "culture_attractions": "Cultura e attrazioni",
    "nature_recreation": "Natura e tempo libero",
    "shopping_markets": "Shopping e mercati",
    "places_of_worship": "Luoghi di culto",
    "accommodation": "Alloggi"
  },
  "es": {
    "food_drink": "Comida y bebida",
    "nightlife": "Vida nocturna",
    "learning_community": "Aprendizaje y comunidad",
    "transport": "Transporte",
    "essential_services": "Servicios esenciales",
    "culture_attractions": "Cultura y atracciones",
    "nature_recreation": "Naturaleza y ocio",
    "shopping_markets": "Compras y mercados",
    "places_of_worship": "Lugares de culto",
    "accommodation": "Alojamiento"
  },
  "de": {
    "food_drink": "Essen und Trinken",
    "nightlife": "Nachtleben",
    "learning_community": "Lernen und Gemeinschaft",
    "transport": "Verkehr",
    "essential_services": "Wichtige Dienste",
    "culture_attractions": "Kultur und Sehenswürdigkeiten",
    "nature_recreation": "Natur und Erholung",
    "shopping_markets": "Einkaufen und Märkte",
    "places_of_worship": "Gotteshäuser",
    "accommodation": "Unterkünfte"
  },
  "fr": {
    "food_drink": "Manger et boire",
    "nightlife": "Vie nocturne",
    "learning_community": "Savoir et vie locale",
    "transport": "Transports",
    "essential_services": "Services essentiels",
    "culture_attractions": "Culture et attractions",
    "nature_recreation": "Nature et loisirs",
    "shopping_markets": "Shopping et marchés",
    "places_of_worship": "Lieux de culte",
    "accommodation": "Hébergement"
  }
};

const DIETS: Record<Language, Record<string, string>> = {
  "en": {
    "vegetarian": "Vegetarian",
    "vegan": "Vegan",
    "halal": "Halal",
    "kosher": "Kosher",
    "gluten_free": "Gluten-free"
  },
  "it": {
    "vegetarian": "Vegetariano",
    "vegan": "Vegano",
    "halal": "Halal",
    "kosher": "Kosher",
    "gluten_free": "Senza glutine"
  },
  "es": {
    "vegetarian": "Vegetariano",
    "vegan": "Vegano",
    "halal": "Halal",
    "kosher": "Kosher",
    "gluten_free": "Sin gluten"
  },
  "de": {
    "vegetarian": "Vegetarisch",
    "vegan": "Vegan",
    "halal": "Halal",
    "kosher": "Koscher",
    "gluten_free": "Glutenfrei"
  },
  "fr": {
    "vegetarian": "Végétarien",
    "vegan": "Végan",
    "halal": "Halal",
    "kosher": "Casher",
    "gluten_free": "Sans gluten"
  }
};

const CUISINES: Record<string, Record<Exclude<Language, "en">, string>> = {
  "italian": {
    "it": "italiana",
    "es": "italiana",
    "de": "italienisch",
    "fr": "italienne"
  },
  "regional": {
    "it": "regionale",
    "es": "regional",
    "de": "regional",
    "fr": "régionale"
  },
  "local": {
    "it": "locale",
    "es": "local",
    "de": "lokal",
    "fr": "locale"
  },
  "chinese": {
    "it": "cinese",
    "es": "china",
    "de": "chinesisch",
    "fr": "chinoise"
  },
  "japanese": {
    "it": "giapponese",
    "es": "japonesa",
    "de": "japanisch",
    "fr": "japonaise"
  },
  "asian": {
    "it": "asiatica",
    "es": "asiática",
    "de": "asiatisch",
    "fr": "asiatique"
  },
  "mexican": {
    "it": "messicana",
    "es": "mexicana",
    "de": "mexikanisch",
    "fr": "mexicaine"
  },
  "indian": {
    "it": "indiana",
    "es": "india",
    "de": "indisch",
    "fr": "indienne"
  },
  "peruvian": {
    "it": "peruviana",
    "es": "peruana",
    "de": "peruanisch",
    "fr": "péruvienne"
  },
  "american": {
    "it": "americana",
    "es": "estadounidense",
    "de": "amerikanisch",
    "fr": "américaine"
  },
  "thai": {
    "it": "tailandese",
    "es": "tailandesa",
    "de": "thailändisch",
    "fr": "thaïlandaise"
  },
  "korean": {
    "it": "coreana",
    "es": "coreana",
    "de": "koreanisch",
    "fr": "coréenne"
  },
  "mediterranean": {
    "it": "mediterranea",
    "es": "mediterránea",
    "de": "mediterran",
    "fr": "méditerranéenne"
  },
  "arab": {
    "it": "araba",
    "es": "árabe",
    "de": "arabisch",
    "fr": "arabe"
  },
  "middle eastern": {
    "it": "mediorientale",
    "es": "de Oriente Medio",
    "de": "nahöstlich",
    "fr": "moyen-orientale"
  },
  "turkish": {
    "it": "turca",
    "es": "turca",
    "de": "türkisch",
    "fr": "turque"
  },
  "persian": {
    "it": "persiana",
    "es": "persa",
    "de": "persisch",
    "fr": "persane"
  },
  "moroccan": {
    "it": "marocchina",
    "es": "marroquí",
    "de": "marokkanisch",
    "fr": "marocaine"
  },
  "greek": {
    "it": "greca",
    "es": "griega",
    "de": "griechisch",
    "fr": "grecque"
  },
  "german": {
    "it": "tedesca",
    "es": "alemana",
    "de": "deutsch",
    "fr": "allemande"
  },
  "lebanese": {
    "it": "libanese",
    "es": "libanesa",
    "de": "libanesisch",
    "fr": "libanaise"
  },
  "spanish": {
    "it": "spagnola",
    "es": "española",
    "de": "spanisch",
    "fr": "espagnole"
  },
  "sicilian": {
    "it": "siciliana",
    "es": "siciliana",
    "de": "sizilianisch",
    "fr": "sicilienne"
  },
  "emilian": {
    "it": "emiliana",
    "es": "emiliana",
    "de": "emilianisch",
    "fr": "émilienne"
  },
  "tuscan": {
    "it": "toscana",
    "es": "toscana",
    "de": "toskanisch",
    "fr": "toscane"
  },
  "sardinian": {
    "it": "sarda",
    "es": "sarda",
    "de": "sardisch",
    "fr": "sarde"
  },
  "piedmontese": {
    "it": "piemontese",
    "es": "piamontesa",
    "de": "piemontesisch",
    "fr": "piémontaise"
  },
  "international": {
    "it": "internazionale",
    "es": "internacional",
    "de": "international",
    "fr": "internationale"
  },
  "european": {
    "it": "europea",
    "es": "europea",
    "de": "europäisch",
    "fr": "européenne"
  },
  "african": {
    "it": "africana",
    "es": "africana",
    "de": "afrikanisch",
    "fr": "africaine"
  },
  "afghan": {
    "it": "afghana",
    "es": "afgana",
    "de": "afghanisch",
    "fr": "afghane"
  },
  "egyptian": {
    "it": "egiziana",
    "es": "egipcia",
    "de": "ägyptisch",
    "fr": "égyptienne"
  },
  "brazilian": {
    "it": "brasiliana",
    "es": "brasileña",
    "de": "brasilianisch",
    "fr": "brésilienne"
  },
  "argentinian": {
    "it": "argentina",
    "es": "argentina",
    "de": "argentinisch",
    "fr": "argentine"
  },
  "hawaiian": {
    "it": "hawaiana",
    "es": "hawaiana",
    "de": "hawaiianisch",
    "fr": "hawaïenne"
  },
  "swedish": {
    "it": "svedese",
    "es": "sueca",
    "de": "schwedisch",
    "fr": "suédoise"
  },
  "oriental": {
    "it": "orientale",
    "es": "oriental",
    "de": "orientalisch",
    "fr": "orientale"
  },
  "burger": {
    "it": "hamburger",
    "es": "hamburguesas",
    "de": "Burger",
    "fr": "burgers"
  },
  "sandwich": {
    "it": "panini",
    "es": "bocadillos",
    "de": "Sandwiches",
    "fr": "sandwichs"
  },
  "coffee shop": {
    "it": "caffetteria",
    "es": "cafetería",
    "de": "Café",
    "fr": "café"
  },
  "fish": {
    "it": "pesce",
    "es": "pescado",
    "de": "Fisch",
    "fr": "poisson"
  },
  "seafood": {
    "it": "frutti di mare",
    "es": "marisco",
    "de": "Meeresfrüchte",
    "fr": "fruits de mer"
  },
  "chicken": {
    "it": "pollo",
    "es": "pollo",
    "de": "Hähnchen",
    "fr": "poulet"
  },
  "fried chicken": {
    "it": "pollo fritto",
    "es": "pollo frito",
    "de": "Brathähnchen",
    "fr": "poulet frit"
  },
  "ice cream": {
    "it": "gelato",
    "es": "helado",
    "de": "Eis",
    "fr": "glace"
  },
  "steak house": {
    "it": "bisteccheria",
    "es": "asador",
    "de": "Steakhaus",
    "fr": "grill"
  },
  "italian pizza": {
    "it": "pizza italiana",
    "es": "pizza italiana",
    "de": "italienische Pizza",
    "fr": "pizza italienne"
  },
  "cake": {
    "it": "torte",
    "es": "tartas",
    "de": "Kuchen",
    "fr": "gâteaux"
  },
  "pastry": {
    "it": "pasticceria",
    "es": "pastelería",
    "de": "Gebäck",
    "fr": "pâtisserie"
  },
  "dessert": {
    "it": "dolci",
    "es": "postres",
    "de": "Desserts",
    "fr": "desserts"
  },
  "breakfast": {
    "it": "colazione",
    "es": "desayunos",
    "de": "Frühstück",
    "fr": "petit déjeuner"
  },
  "dumplings": {
    "it": "ravioli",
    "es": "empanadillas",
    "de": "Teigtaschen",
    "fr": "raviolis"
  },
  "potato": {
    "it": "patate",
    "es": "patatas",
    "de": "Kartoffeln",
    "fr": "pommes de terre"
  },
  "juice": {
    "it": "succhi",
    "es": "zumos",
    "de": "Säfte",
    "fr": "jus"
  },
  "tea": {
    "it": "tè",
    "es": "té",
    "de": "Tee",
    "fr": "thé"
  },
  "deli": {
    "it": "gastronomia",
    "es": "delicatessen",
    "de": "Feinkost",
    "fr": "épicerie fine"
  },
  "grill": {
    "it": "griglia",
    "es": "parrilla",
    "de": "Grill",
    "fr": "grillades"
  },
  "fine dining": {
    "it": "alta cucina",
    "es": "alta cocina",
    "de": "gehobene Küche",
    "fr": "gastronomique"
  },
  "crepe": {
    "it": "crêpe",
    "es": "crepes",
    "de": "Crêpes",
    "fr": "crêpes"
  },
  "pancake": {
    "it": "pancake",
    "es": "tortitas",
    "de": "Pfannkuchen",
    "fr": "pancakes"
  },
  "fried food": {
    "it": "fritti",
    "es": "frituras",
    "de": "Frittiertes",
    "fr": "fritures"
  },
  "apulian": {
    "it": "pugliese",
    "es": "pugliese",
    "de": "apulisch",
    "fr": "des Pouilles"
  },
  "romanian": {
    "it": "romena",
    "es": "rumana",
    "de": "rumänisch",
    "fr": "roumaine"
  },
  "abruzzese": {
    "it": "abruzzese",
    "es": "abruzzesa",
    "de": "abruzzesisch",
    "fr": "des Abruzzes"
  },
  "cilentan": {
    "it": "cilentana",
    "es": "cilentana",
    "de": "aus dem Cilento",
    "fr": "du Cilento"
  },
  "roman": {
    "it": "romana",
    "es": "romana",
    "de": "römisch",
    "fr": "romaine"
  },
  "russian": {
    "it": "russa",
    "es": "rusa",
    "de": "russisch",
    "fr": "russe"
  },
  "georgian": {
    "it": "georgiana",
    "es": "georgiana",
    "de": "georgisch",
    "fr": "géorgienne"
  },
  "portuguese": {
    "it": "portoghese",
    "es": "portuguesa",
    "de": "portugiesisch",
    "fr": "portugaise"
  },
  "steak": {
    "it": "bistecche",
    "es": "carne a la plancha",
    "de": "Steak",
    "fr": "steak"
  },
  "rice": {
    "it": "riso",
    "es": "arroz",
    "de": "Reis",
    "fr": "riz"
  },
  "barbecue": {
    "it": "barbecue",
    "es": "barbacoa",
    "de": "Barbecue",
    "fr": "barbecue"
  },
  "soup": {
    "it": "zuppe",
    "es": "sopas",
    "de": "Suppen",
    "fr": "soupes"
  },
  "bread": {
    "it": "pane",
    "es": "pan",
    "de": "Brot",
    "fr": "pain"
  },
  "donut": {
    "it": "ciambelle",
    "es": "dónuts",
    "de": "Donuts",
    "fr": "donuts"
  },
  "diner": {
    "it": "tavola calda",
    "es": "cafetería americana",
    "de": "Diner",
    "fr": "diner"
  },
  "cocktail": {
    "it": "cocktail",
    "es": "cócteles",
    "de": "Cocktails",
    "fr": "cocktails"
  },
  "bistro": {
    "it": "bistrot",
    "es": "bistró",
    "de": "Bistro",
    "fr": "bistrot"
  },
  "fusion": {
    "it": "fusion",
    "es": "fusión",
    "de": "Fusionsküche",
    "fr": "fusion"
  },
  "taglieri": {
    "it": "taglieri",
    "es": "tablas de embutidos",
    "de": "Wurst- und Käseplatten",
    "fr": "planches de charcuterie"
  },
  "bruschette": {
    "it": "bruschette",
    "es": "bruschettas",
    "de": "Bruschette",
    "fr": "bruschettas"
  }
};

const HOURS: Record<Language, { days: string[]; holidays: string; closed: string }> = {
  "en": {
    "days": [
      "Mon",
      "Tue",
      "Wed",
      "Thu",
      "Fri",
      "Sat",
      "Sun"
    ],
    "holidays": "public holidays",
    "closed": "closed"
  },
  "it": {
    "days": [
      "lun",
      "mar",
      "mer",
      "gio",
      "ven",
      "sab",
      "dom"
    ],
    "holidays": "festivi",
    "closed": "chiuso"
  },
  "es": {
    "days": [
      "lun",
      "mar",
      "mié",
      "jue",
      "vie",
      "sáb",
      "dom"
    ],
    "holidays": "festivos",
    "closed": "cerrado"
  },
  "de": {
    "days": [
      "Mo",
      "Di",
      "Mi",
      "Do",
      "Fr",
      "Sa",
      "So"
    ],
    "holidays": "Feiertage",
    "closed": "geschlossen"
  },
  "fr": {
    "days": [
      "lun",
      "mar",
      "mer",
      "jeu",
      "ven",
      "sam",
      "dim"
    ],
    "holidays": "jours fériés",
    "closed": "fermé"
  }
};

// Other spellings that occur in the source data.
const CUISINE_ALIASES: Record<string, string> = {
  brasilian: "brazilian", cinese: "chinese", crepes: "crepe", emiliana: "emilian", emiliano: "emilian",
  "arrosticini alla brace": "arrosticini", friture: "fried food", nippo: "japanese", hamburger: "burger", pasticceria: "pastry", sarda: "sardinian",
};

export const CARD_COPY: Record<Language, {
  photoBy: string; photoUnavailable: string; examplePicture: string; why: string; hours: string; operator: string; website: string; visitWebsite: string; directions: string; transit: string; details: string; wholeCity: string; fullScreen: string; mapLabel: string; cuisine: string; away: string;
}> = {
  "en": {
    "wholeCity": "Show all of Turin",
    "fullScreen": "Full screen",
    "photoBy": "Photo by",
    "photoUnavailable": "Photo unavailable",
    "examplePicture": "Example picture, not this place",
    "why": "Why it matches",
    "hours": "Hours",
    "operator": "Operator",
    "website": "Website",
    "visitWebsite": "Visit official website",
    "directions": "Get directions",
    "transit": "Public transport",
    "details": "More details",
    "mapLabel": "Map of places in Turin",
    "cuisine": "Cuisine",
    "away": "away"
  },
  "it": {
    "wholeCity": "Mostra tutta Torino",
    "fullScreen": "Schermo intero",
    "photoBy": "Foto di",
    "photoUnavailable": "Foto non disponibile",
    "examplePicture": "Immagine di esempio, non questo luogo",
    "why": "Perché è adatto",
    "hours": "Orari",
    "operator": "Gestore",
    "website": "Sito web",
    "visitWebsite": "Visita il sito ufficiale",
    "directions": "Indicazioni",
    "transit": "Mezzi pubblici",
    "details": "Altri dettagli",
    "mapLabel": "Mappa dei luoghi a Torino",
    "cuisine": "Cucina",
    "away": "di distanza"
  },
  "es": {
    "wholeCity": "Mostrar todo Turín",
    "fullScreen": "Pantalla completa",
    "photoBy": "Foto de",
    "photoUnavailable": "Foto no disponible",
    "examplePicture": "Imagen de ejemplo, no es este lugar",
    "why": "Por qué encaja",
    "hours": "Horario",
    "operator": "Gestor",
    "website": "Sitio web",
    "visitWebsite": "Visitar el sitio oficial",
    "directions": "Cómo llegar",
    "transit": "Transporte público",
    "details": "Más detalles",
    "mapLabel": "Mapa de lugares en Turín",
    "cuisine": "Cocina",
    "away": "de distancia"
  },
  "de": {
    "wholeCity": "Ganz Turin zeigen",
    "fullScreen": "Vollbild",
    "photoBy": "Foto von",
    "photoUnavailable": "Kein Foto verfügbar",
    "examplePicture": "Beispielbild, nicht dieser Ort",
    "why": "Warum es passt",
    "hours": "Öffnungszeiten",
    "operator": "Betreiber",
    "website": "Website",
    "visitWebsite": "Offizielle Website besuchen",
    "directions": "Route planen",
    "transit": "Öffentliche Verkehrsmittel",
    "details": "Mehr Details",
    "mapLabel": "Karte der Orte in Turin",
    "cuisine": "Küche",
    "away": "entfernt"
  },
  "fr": {
    "wholeCity": "Afficher tout Turin",
    "fullScreen": "Plein écran",
    "photoBy": "Photo de",
    "photoUnavailable": "Photo non disponible",
    "examplePicture": "Image d'exemple, pas ce lieu",
    "why": "Pourquoi ce choix",
    "hours": "Horaires",
    "operator": "Exploitant",
    "website": "Site web",
    "visitWebsite": "Visiter le site officiel",
    "directions": "Itinéraire",
    "transit": "Transports en commun",
    "details": "Plus de détails",
    "mapLabel": "Carte des lieux à Turin",
    "cuisine": "Cuisine",
    "away": "de distance"
  }
};

export function categoryLabel(key: string, language: Language): string {
  return CATEGORIES[language][key] ?? key.replaceAll("_", " ");
}

export function groupLabel(key: string, fallback: string, language: Language): string {
  return GROUPS[language][key] ?? fallback;
}

export function dietLabel(key: string, language: Language): string {
  return DIETS[language][key] ?? key.replaceAll("_", " ");
}

// Fixed sentences written by backend/scripts/enrichment/details.py. Names of people stay as they are.
const FACTS: Record<Exclude<Language, "en">, Record<string, string>> = {
  "it": {
    "Metro line": "Linea metro", "Denomination": "Confessione", "Dates from": "Risale al", "Opened in": "Aperto nel", "Architect": "Architetto", "Architects": "Architetti", "Artist": "Artista", "Artists": "Artisti", "Style": "Stile",
    "Services": "Servizi", "Tram lines": "Linee tram", "Sunni": "sunnita", "outdoor seating": "tavoli all'aperto", "takeaway": "asporto", "delivery": "consegna a domicilio", "card payment": "pagamento con carta", "Wi-Fi": "Wi-Fi", "air conditioning": "aria condizionata", "wheelchair access": "accesso per sedie a rotelle",
    "Catholic": "cattolica", "Orthodox": "ortodossa", "Evangelical": "evangelica", "baroque": "barocco", "neo-baroque": "neobarocco", "neoclassical": "neoclassico", "neo-Gothic": "neogotico", "Gothic": "gotico", "neo-Romanesque": "neoromanico", "Romanesque": "romanico", "rococo": "rococò", "Renaissance": "rinascimentale", "eclectic": "eclettico", "ancient Roman": "romano antico", "rationalist": "razionalista", "brutalist": "brutalista", "modern": "moderno",
  },
  "es": {
    "Metro line": "Línea de metro", "Denomination": "Confesión", "Dates from": "Data de", "Opened in": "Abierto en", "Architect": "Arquitecto", "Architects": "Arquitectos", "Artist": "Artista", "Artists": "Artistas", "Style": "Estilo",
    "Services": "Servicios", "Tram lines": "Líneas de tranvía", "Sunni": "suní", "outdoor seating": "terraza", "takeaway": "para llevar", "delivery": "entrega a domicilio", "card payment": "pago con tarjeta", "Wi-Fi": "wifi", "air conditioning": "aire acondicionado", "wheelchair access": "acceso para sillas de ruedas",
    "Catholic": "católica", "Orthodox": "ortodoxa", "Evangelical": "evangélica", "baroque": "barroco", "neo-baroque": "neobarroco", "neoclassical": "neoclásico", "neo-Gothic": "neogótico", "Gothic": "gótico", "neo-Romanesque": "neorrománico", "Romanesque": "románico", "rococo": "rococó", "Renaissance": "renacentista", "eclectic": "ecléctico", "ancient Roman": "romano antiguo", "rationalist": "racionalista", "brutalist": "brutalista", "modern": "moderno",
  },
  "de": {
    "Metro line": "U-Bahn-Linie", "Denomination": "Konfession", "Dates from": "Aus dem Jahr", "Opened in": "Eröffnet", "Architect": "Architektur", "Architects": "Architektur", "Artist": "Kunst", "Artists": "Kunst", "Style": "Stil",
    "Services": "Ausstattung", "Tram lines": "Straßenbahnlinien", "Sunni": "sunnitisch", "outdoor seating": "Plätze im Freien", "takeaway": "zum Mitnehmen", "delivery": "Lieferung", "card payment": "Kartenzahlung", "Wi-Fi": "WLAN", "air conditioning": "Klimaanlage", "wheelchair access": "rollstuhlgerecht",
    "Catholic": "katholisch", "Orthodox": "orthodox", "Evangelical": "evangelisch", "baroque": "Barock", "neo-baroque": "Neobarock", "neoclassical": "Klassizismus", "neo-Gothic": "Neugotik", "Gothic": "Gotik", "neo-Romanesque": "Neuromanik", "Romanesque": "Romanik", "rococo": "Rokoko", "Renaissance": "Renaissance", "eclectic": "Eklektizismus", "ancient Roman": "römische Antike", "rationalist": "Rationalismus", "brutalist": "Brutalismus", "modern": "Moderne",
  },
  "fr": {
    "Metro line": "Ligne de métro", "Denomination": "Confession", "Dates from": "Date de", "Opened in": "Ouvert en", "Architect": "Architecte", "Architects": "Architectes", "Artist": "Artiste", "Artists": "Artistes", "Style": "Style",
    "Services": "Services", "Tram lines": "Lignes de tram", "Sunni": "sunnite", "outdoor seating": "terrasse", "takeaway": "à emporter", "delivery": "livraison", "card payment": "paiement par carte", "Wi-Fi": "Wi-Fi", "air conditioning": "climatisation", "wheelchair access": "accès en fauteuil roulant",
    "Catholic": "catholique", "Orthodox": "orthodoxe", "Evangelical": "évangélique", "baroque": "baroque", "neo-baroque": "néobaroque", "neoclassical": "néoclassique", "neo-Gothic": "néogothique", "Gothic": "gothique", "neo-Romanesque": "néoroman", "Romanesque": "roman", "rococo": "rococo", "Renaissance": "Renaissance", "eclectic": "éclectique", "ancient Roman": "romain antique", "rationalist": "rationaliste", "brutalist": "brutaliste", "modern": "moderne",
  },
};
const FACT = /^(Metro line|Dates from|Opened in) (\d+)\.$|^(Denomination|Architects?|Artists?|Style|Services|Tram lines): (.+)\.$/;
const LISTS = new Set(["Style", "Denomination", "Services"]);

function factSentences(text: string, language: Language): string | null {
  const facts = text.split(/(?<=\.) (?=(?:Metro line|Dates from|Opened in|Denomination:|Architects?:|Artists?:|Style:|Services:|Tram lines:) ?)/).map((part) => FACT.exec(part));
  if (facts.some((fact) => !fact)) return null;
  if (language === "en") return text;
  const words = FACTS[language];
  const colon = language === "fr" ? " :" : ":";
  return facts.map((fact) => {
    const [, numbered, number, label, value] = fact!;
    if (numbered) return `${words[numbered]} ${number}.`;
    const named = LISTS.has(label) ? value.split(", ").map((word) => words[word] ?? word).join(", ") : value;
    return `${words[label]}${colon} ${named}.`;
  }).join(" ");
}

/** "Offers pizza, kebab cuisine." is built from cuisine names, so it can be shown in every language. */
export function placeDescription(text: string, language: Language): string {
  const match = /^Offers (.+?) cuisine\.(?: (Services: .+\.))?$/.exec(text);
  if (!match) return factSentences(text, language) ?? text;
  const names = match[1].split(", ").map((raw) => {
    const name = CUISINE_ALIASES[raw.trim()] ?? raw.trim();
    return language === "en" ? name : CUISINES[name]?.[language] ?? name;
  });
  const cuisine = `${CARD_COPY[language].cuisine}: ${names.join(", ")}`;
  return match[2] ? `${cuisine}. ${factSentences(match[2], language)}` : cuisine;
}

/** The street. The town is added only outside Turin, because the page is about Turin. */
export function placeAddress(address: string, city: string): string {
  const street = address === "Address unavailable" ? "" : address;
  return [street, city === "Torino" ? "" : city].filter(Boolean).join(", ");
}

/** Turns "Mo-Fr 09:00-18:00; Su off" into readable day names. Unknown text is left alone. */
export function openingHours(text: string, language: Language): string {
  const names = HOURS[language];
  const days = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"];
  return text
    .replace(/\b(Mo|Tu|We|Th|Fr|Sa|Su)\b/g, (day) => names.days[days.indexOf(day)])
    .replace(/\bPH\b/g, names.holidays)
    .replace(/\b(off|closed)\b/g, names.closed);
}

export function distanceText(kilometres: number, language: Language): string {
  const value = kilometres < 1
    ? `${Math.round(kilometres * 1000)} m`
    : `${kilometres.toLocaleString(language, { minimumFractionDigits: 1, maximumFractionDigits: 1 })} km`;
  return `${value} ${CARD_COPY[language].away}`;
}
