import type { Language } from "@/types/language";
export const PAGE_COPY: Record<Language, {
  city: string;
  eyebrow: string;
  titleA: string;
  titleB: string;
  description: string;
  language: string;
  footer: string;
}> = {
  en: {
    city: "Turin", eyebrow: "Your Turin Discovery assistant", titleA: "What would you like", titleB: "to discover today?",
    description: "Discover food, culture, nature, nightlife, markets, community spaces and more in Turin.",
    language: "Language", footer: "TorinoBuddy Turin - Your Tour Assistant",
  },
  it: {
    city: "Torino", eyebrow: "Il tuo assistente per scoprire Torino", titleA: "Cosa vorresti", titleB: "scoprire oggi?",
    description: "Scopri cibo, cultura, natura, vita notturna, mercati, spazi di comunità e molto altro a Torino.",
    language: "Lingua", footer: "TorinoBuddy Torino - Il tuo assistente di viaggio",
  },
  fr: {
    city: "Turin", eyebrow: "Votre assistant pour découvrir Turin", titleA: "Que souhaitez-vous", titleB: "découvrir aujourd'hui ?",
    description: "Découvrez la gastronomie, la culture, la nature, la vie nocturne, les marchés, les espaces communautaires et bien plus à Turin.",
    language: "Langue", footer: "TorinoBuddy Turin - Votre assistant de visite",
  },
  es: {
    city: "Turín", eyebrow: "Tu asistente para descubrir Turín", titleA: "¿Qué te gustaría", titleB: "descubrir hoy?",
    description: "Descubre gastronomía, cultura, naturaleza, vida nocturna, mercados, espacios comunitarios y mucho más en Turín.",
    language: "Idioma", footer: "TorinoBuddy Turín - Tu asistente turístico",
  },
  de: {
    city: "Turin", eyebrow: "Dein Assistent, um Turin zu entdecken", titleA: "Was möchtest du", titleB: "heute entdecken?",
    description: "Entdecke Essen, Kultur, Natur, Nachtleben, Märkte, Gemeinschaftsorte und mehr in Turin.",
    language: "Sprache", footer: "TorinoBuddy Turin - Dein Reiseassistent",
  },
};
export const CHAT_COPY: Record<Language, {
  input: string; send: string; thinking: string; you: string; 
  reset: string; empty: string; offline: string; failure: string;
  speakerOn: string; speakerOff: string; listen: string; stop: string; noSpeech: string; speakerReady: string;
  micOn: string; micOff: string; listening: string; noVoiceInput: string; microphoneDenied: string; voiceFailed: string;
}> = {
  en: { input: "Ask about museums, parks, food or nightlife…", send: "Ask", thinking: "Thinking…", you: "You", reset: "New conversation", empty: "Tell TorinoBuddy what you would like to discover.", offline: "TorinoBuddy is offline. Start the backend and try again.", failure: "I could not complete that request. Please try again.", speakerOn: "Read answers aloud", speakerOff: "Stop reading aloud", listen: "Listen", stop: "Stop", noSpeech: "This browser cannot read text aloud.", speakerReady: "Answers will be read aloud.", micOn: "Speak your question", micOff: "Stop listening", listening: "Listening…", noVoiceInput: "This browser does not support voice input. Try Chrome or Edge.", microphoneDenied: "Microphone access was not allowed. Check the browser permission.", voiceFailed: "Voice input did not work. Please try again or type your question." },
  it: { input: "Chiedi di musei, parchi, ristoranti o vita notturna…", send: "Chiedi", thinking: "Sto pensando…", you: "Tu", reset: "Nuova conversazione", empty: "Racconta a TorinoBuddy cosa vorresti scoprire.", offline: "TorinoBuddy non è disponibile. Avvia il backend e riprova.", failure: "Non sono riuscito a completare la richiesta. Riprova.", speakerOn: "Leggi le risposte ad alta voce", speakerOff: "Non leggere ad alta voce", listen: "Ascolta", stop: "Ferma", noSpeech: "Questo browser non può leggere il testo ad alta voce.", speakerReady: "Le risposte verranno lette ad alta voce.", micOn: "Fai la domanda a voce", micOff: "Smetti di ascoltare", listening: "Ti ascolto…", noVoiceInput: "Questo browser non supporta l'input vocale. Prova Chrome o Edge.", microphoneDenied: "L'accesso al microfono non è consentito. Controlla i permessi del browser.", voiceFailed: "L'input vocale non ha funzionato. Riprova o scrivi la domanda." },
  fr: { input: "Musées, parcs, restaurants ou vie nocturne…", send: "Demander", thinking: "Réflexion…", you: "Vous", reset: "Nouvelle conversation", empty: "Dites à TorinoBuddy ce que vous aimeriez découvrir.", offline: "TorinoBuddy est hors ligne. Démarrez le backend et réessayez.", failure: "Je n'ai pas pu traiter cette demande. Veuillez réessayer.", speakerOn: "Lire les réponses à voix haute", speakerOff: "Arrêter la lecture à voix haute", listen: "Écouter", stop: "Arrêter", noSpeech: "Ce navigateur ne peut pas lire le texte à voix haute.", speakerReady: "Les réponses seront lues à voix haute.", micOn: "Poser la question à voix haute", micOff: "Arrêter l'écoute", listening: "Je vous écoute…", noVoiceInput: "Ce navigateur ne prend pas en charge la saisie vocale. Essayez Chrome ou Edge.", microphoneDenied: "L'accès au microphone n'est pas autorisé. Vérifiez les autorisations du navigateur.", voiceFailed: "La saisie vocale n'a pas fonctionné. Réessayez ou écrivez votre question." },
  es: { input: "Pregunta por museos, parques, comida o vida nocturna…", send: "Preguntar", thinking: "Pensando…", you: "Tú", reset: "Nueva conversación", empty: "Dile a TorinoBuddy qué te gustaría descubrir.", offline: "TorinoBuddy está sin conexión. Inicia el backend e inténtalo de nuevo.", failure: "No he podido completar la solicitud. Inténtalo de nuevo.", speakerOn: "Leer las respuestas en voz alta", speakerOff: "Dejar de leer en voz alta", listen: "Escuchar", stop: "Detener", noSpeech: "Este navegador no puede leer texto en voz alta.", speakerReady: "Las respuestas se leerán en voz alta.", micOn: "Haz tu pregunta con la voz", micOff: "Dejar de escuchar", listening: "Te escucho…", noVoiceInput: "Este navegador no admite la entrada de voz. Prueba con Chrome o Edge.", microphoneDenied: "No se permitió el acceso al micrófono. Comprueba los permisos del navegador.", voiceFailed: "La entrada de voz no ha funcionado. Inténtalo de nuevo o escribe la pregunta." },
  de: { input: "Frage nach Museen, Parks, Essen oder Nachtleben…", send: "Fragen", thinking: "Ich denke nach…", you: "Du", reset: "Neue Unterhaltung", empty: "Sag TorinoBuddy, was du entdecken möchtest.", offline: "TorinoBuddy ist offline. Starte das Backend und versuche es erneut.", failure: "Die Anfrage konnte nicht abgeschlossen werden. Bitte versuche es erneut.", speakerOn: "Antworten vorlesen", speakerOff: "Nicht mehr vorlesen", listen: "Anhören", stop: "Stopp", noSpeech: "Dieser Browser kann keinen Text vorlesen.", speakerReady: "Antworten werden vorgelesen.", micOn: "Frage einsprechen", micOff: "Nicht mehr zuhören", listening: "Ich höre zu…", noVoiceInput: "Dieser Browser unterstützt keine Spracheingabe. Versuche es mit Chrome oder Edge.", microphoneDenied: "Der Zugriff auf das Mikrofon ist nicht erlaubt. Prüfe die Browserberechtigung.", voiceFailed: "Die Spracheingabe hat nicht funktioniert. Versuche es erneut oder schreibe deine Frage." },
};
export const PLACES_COPY: Record<Language, { eyebrow: string; heading: string; loading: string; previous: string; next: string; page: string }> = {
  en: { eyebrow: "Explore places", heading: "Places in Turin", loading: "Loading places…", previous: "Previous", next: "Next", page: "Page" },
  it: { eyebrow: "Esplora i luoghi", heading: "Luoghi a Torino", loading: "Caricamento luoghi…", previous: "Precedente", next: "Successivo", page: "Pagina" },
  fr: { eyebrow: "Explorer les lieux", heading: "Lieux à Turin", loading: "Chargement des lieux…", previous: "Précédent", next: "Suivant", page: "Page" },
  es: { eyebrow: "Explorar lugares", heading: "Lugares en Turín", loading: "Cargando lugares…", previous: "Anterior", next: "Siguiente", page: "Página" },
  de: { eyebrow: "Orte entdecken", heading: "Orte in Turin", loading: "Orte werden geladen…", previous: "Zurück", next: "Weiter", page: "Seite" },
};
export const FILTER_COPY: Record<Language, {
  category: string; allCategories: string; results: string;
  apply: string; clear: string; 
}> = {
  en: { category: "Category", allCategories: "All categories", results: "Results per page", apply: "Apply", clear: "Clear" },
  it: { category: "Categoria", allCategories: "Tutte le categorie", results: "Risultati per pagina", apply: "Applica", clear: "Cancella" },
  fr: { category: "Catégorie", allCategories: "Toutes les catégories", results: "Résultats par page", apply: "Appliquer", clear: "Effacer" },
  es: { category: "Categoría", allCategories: "Todas las categorías", results: "Resultados por página", apply: "Aplicar", clear: "Borrar" },
  de: { category: "Kategorie", allCategories: "Alle Kategorien", results: "Ergebnisse pro Seite", apply: "Anwenden", clear: "Zurücksetzen" },
};
export const DISCOVERY_STATUS_COPY: Record<Language, {
  loading: string; one: string; many: (count: number) => string; unavailable: string;
}> = {
  en: { loading: "Loading places…", one: "1 place loaded", many: (count) => `${count} places loaded`, unavailable: "Places are temporarily unavailable" },
  it: { loading: "Caricamento luoghi…", one: "1 luogo caricato", many: (count) => `${count} luoghi caricati`, unavailable: "I luoghi non sono temporaneamente disponibili" },
  fr: { loading: "Chargement des lieux…", one: "1 lieu chargé", many: (count) => `${count} lieux chargés`, unavailable: "Les lieux sont temporairement indisponibles" },
  es: { loading: "Cargando lugares…", one: "1 lugar cargado", many: (count) => `${count} lugares cargados`, unavailable: "Los lugares no están disponibles temporalmente" },
  de: { loading: "Orte werden geladen…", one: "1 Ort geladen", many: (count) => `${count} Orte geladen`, unavailable: "Orte sind vorübergehend nicht verfügbar" },
};
