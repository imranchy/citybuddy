import Image from "next/image";
import { examplePicture } from "@/lib/examplePictures";
import { categoryPin } from "@/lib/placePins";
import type { Place } from "@/types/place";
import type { Language } from "@/types/language";
import { CARD_COPY, categoryLabel, dietLabel, distanceText, openingHours, placeAddress, placeDescription } from "@/lib/placeText";
import DirectionsMenu from "@/components/DirectionsMenu";

type PlaceCardProps = {
  place: Place;
  language: Language;
  recommendationReason?: string;
  transitUrl?: string | null;
};

export default function PlaceCard({
  place,
  language,
  recommendationReason,
  transitUrl,
}: PlaceCardProps) {
  const t = CARD_COPY[language];
  const isExample = !place.primary_image;
  const image = place.primary_image ?? examplePicture(place);
  const displayImageUrl = image?.thumbnail_url ?? image?.image_url;
  const websiteUrl =
    place.website?.startsWith("https://") ||
    place.website?.startsWith("http://")
      ? place.website
      : undefined;

  return (
    <article className="rounded-3xl border border-white/10 bg-[#121936] p-6 transition duration-200 hover:-translate-y-1 hover:border-[#FF6846]/40 sm:p-7">
      {image && displayImageUrl ? (
        <div>
          <div className="relative aspect-[16/9] overflow-hidden rounded-2xl bg-[#0B112B]">
            <Image
              src={displayImageUrl}
              alt={isExample ? `${t.examplePicture}: ${categoryLabel(place.category, language)}` : `${place.name}, ${place.city}`}
              fill
              sizes="(max-width: 768px) 100vw, 50vw"
              className="object-cover"
            />
            {isExample && (
              <span style={{ left: 12, top: 12 }} className="absolute rounded-full bg-[#070B24] px-3 py-1 text-xs font-semibold text-[#FFF8E7]">
                {t.examplePicture}
              </span>
            )}
          </div>

          <p className="mt-2 text-xs leading-5 text-[#A9B1D6]/70">
            {t.photoBy}{" "}
            <a
              href={image.source_page_url}
              target="_blank"
              rel="noopener noreferrer"
              className="underline decoration-white/20 underline-offset-2 transition hover:text-[#FFF8E7]"
            >
              {image.attribution}
            </a>
            {" · "}
            {image.license_url ? (
              <a
                href={image.license_url}
                target="_blank"
                rel="noopener noreferrer"
                className="underline decoration-white/20 underline-offset-2 transition hover:text-[#FFF8E7]"
              >
                {image.license}
              </a>
            ) : (
              image.license
            )}
          </p>
        </div>
      ) : (
        <div className="flex aspect-[16/9] flex-col items-center justify-center rounded-2xl border border-white/10 bg-gradient-to-br from-[#FF6846]/15 via-[#0B112B] to-[#FFC83D]/10">
          <span
            aria-hidden="true"
            className="text-4xl text-[#FF6846]"
          >
            {categoryPin(place.category).icon}
          </span>

          <p className="mt-3 text-xs font-semibold uppercase tracking-[0.15em] text-[#A9B1D6]">
            {t.photoUnavailable}
          </p>
        </div>
      )}

      <div className="mt-6 flex items-start justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#FF6846]">
            {categoryLabel(place.category, language)}
          </p>

          <h3 className="mt-2 text-2xl font-semibold">
            {place.name}
          </h3>

          <p className="mt-2 text-sm text-[#A9B1D6]">
            {placeAddress(place.address, place.city)}
          </p>
        </div>
      </div>

      {place.description && (
        <p className="mt-4 leading-7 text-[#A9B1D6]">
          {placeDescription(place.description, language)}
        </p>
      )}

      {recommendationReason && (
        <div className="mt-5 rounded-2xl border border-[#FFC83D]/25 bg-[#FFC83D]/10 p-4">
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#FFC83D]">
            {t.why}
          </p>
          <p className="mt-2 text-sm leading-6 text-[#FFF8E7]">
            {recommendationReason}
          </p>
        </div>
      )}

      {(place.opening_hours || place.operator || websiteUrl) && (
        <dl className="mt-5 space-y-2 rounded-2xl border border-white/10 bg-[#0B112B]/60 p-4 text-sm">
          {place.opening_hours && (
            <div className="flex gap-2">
              <dt className="font-semibold text-[#FFC83D]">
                {t.hours}:
              </dt>
              <dd className="text-[#A9B1D6]">
                {openingHours(place.opening_hours, language)}
              </dd>
            </div>
          )}

          {place.operator && (
            <div className="flex gap-2">
              <dt className="font-semibold text-[#FFC83D]">
                {t.operator}:
              </dt>
              <dd className="text-[#A9B1D6]">
                {place.operator}
              </dd>
            </div>
          )}

          {websiteUrl && (
            <div className="flex gap-2">
              <dt className="font-semibold text-[#FFC83D]">
                {t.website}:
              </dt>
              <dd>
                <a
                  href={websiteUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-[#A9B1D6] underline decoration-white/20 underline-offset-2 transition hover:text-[#FFF8E7]"
                >
                  {t.visitWebsite}
                </a>
              </dd>
            </div>
          )}
        </dl>
      )}

      {place.dietary_options.length > 0 && (
        <div className="mt-5 flex flex-wrap gap-2">
          {place.dietary_options.map((option) => (
            <span
              key={option}
              className="rounded-full border border-emerald-400/25 bg-emerald-400/10 px-3 py-1 text-xs text-emerald-300"
            >
              {dietLabel(option, language)}
            </span>
          ))}
        </div>
      )}

      {place.distance_km !== undefined && (
        <p className="mt-5 text-sm font-medium text-[#FFC83D]">
          {distanceText(place.distance_km, language)}
        </p>
      )}

      <div className="mt-5 flex flex-wrap items-start gap-3">
        <DirectionsMenu place={place} language={language} />

        {transitUrl && (
          <a
            href={transitUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="rounded-xl bg-[#FFC83D] px-4 py-2 text-sm font-semibold text-[#070B24] transition hover:bg-[#FFD66B]"
          >
            {t.transit}
          </a>
        )}
      </div>

    </article>
  );
}
