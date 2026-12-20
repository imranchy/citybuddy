const COLOURS = {
  food: "#E8590C",
  night: "#7048E8",
  culture: "#C2255C",
  nature: "#2F9E44",
  worship: "#8D6E63",
  transport: "#1971C2",
  services: "#E03131",
  shopping: "#0C8599",
  stay: "#AD1457",
  learning: "#5F3DC4",
};

const PINS: Record<string, [string, keyof typeof COLOURS]> = {
  restaurant: ["🍽️", "food"], cafe: ["☕", "food"], bakery: ["🥐", "food"], ice_cream: ["🍦", "food"], fast_food: ["🍕", "food"], bar: ["🍸", "food"], pub: ["🍺", "food"],
  nightclub: ["🪩", "night"], music_venue: ["🎵", "night"],
  museum: ["🏛️", "culture"], gallery: ["🖼️", "culture"], arts_centre: ["🎨", "culture"], theatre: ["🎭", "culture"], cinema: ["🎬", "culture"],
  attraction: ["⭐", "culture"], monument: ["🗿", "culture"], historic_site: ["🏰", "culture"], viewpoint: ["🔭", "culture"],
  park: ["🌳", "nature"], garden: ["🌷", "nature"], playground: ["🛝", "nature"], sports_centre: ["🏅", "nature"], fitness_centre: ["🏋️", "nature"],
  church: ["⛪", "worship"], mosque: ["🕌", "worship"], synagogue: ["🕍", "worship"], hindu_temple: ["🛕", "worship"], buddhist_temple: ["🛕", "worship"], gurdwara: ["🛕", "worship"], place_of_worship: ["🙏", "worship"],
  airport: ["✈️", "transport"], railway_station: ["🚆", "transport"], metro_station: ["🚇", "transport"], tram_stop: ["🚊", "transport"], bus_station: ["🚌", "transport"], bike_sharing: ["🚲", "transport"], transport_tickets: ["🎫", "transport"],
  pharmacy: ["💊", "services"], hospital: ["🏥", "services"], emergency_service: ["🚨", "services"], public_toilet: ["🚻", "services"], luggage_storage: ["🧳", "services"], tourist_information: ["ℹ️", "services"],
  market: ["🧺", "shopping"], supermarket: ["🛒", "shopping"], shopping_centre: ["🛍️", "shopping"], local_specialty_shop: ["🍫", "shopping"], souvenir_shop: ["🎁", "shopping"],
  hotel: ["🏨", "stay"], hostel: ["🛏️", "stay"], guest_house: ["🏡", "stay"], tourist_apartment: ["🏠", "stay"],
  library: ["📚", "learning"], community_centre: ["🤝", "learning"],
};

/** The same symbol and colour for a category everywhere on the page. */
export function categoryPin(category: string): { icon: string; colour: string } {
  const [icon, group] = PINS[category] ?? ["📍", "culture"];
  return { icon, colour: COLOURS[group] };
}
