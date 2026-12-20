import { CARD_COPY } from "@/lib/placeText";
import { getAppleDirectionsUrl, getGoogleDirectionsUrl } from "@/lib/maps";
import type { Language } from "@/types/language";
import type { Place } from "@/types/place";

/** "Get directions" opens a choice of map app. On a phone the link opens the app when it is installed. */
export default function DirectionsMenu({ place, language }: { place: Place; language: Language }) {
  const choices = [
    { name: "Google Maps", url: getGoogleDirectionsUrl(place) },
    { name: "Apple Maps", url: getAppleDirectionsUrl(place) },
  ];

  return (
    <details>
      <summary className="cursor-pointer rounded-xl bg-[#FF6846] px-4 py-2 text-sm font-semibold text-[#070B24] transition hover:bg-[#FF826B]">
        {CARD_COPY[language].directions}
      </summary>
      <div className="mt-2 flex flex-wrap gap-2">
        {choices.map(({ name, url }) => (
          <a key={name} href={url} target="_blank" rel="noopener noreferrer" className="rounded-xl border border-white/10 px-4 py-2 text-sm font-medium text-[#FFF8E7] transition hover:border-[#FF6846]/50">
            {name}
          </a>
        ))}
      </div>
    </details>
  );
}
