"use client";

import PlaceCard from "@/components/PlaceCard";
import PlaceFilters from "@/components/PlaceFilters";
import usePlacesDiscovery from "@/hooks/usePlacesDiscovery";
import dynamic from "next/dynamic";
import { PLACES_COPY } from "@/lib/i18n";
import type { Language } from "@/types/language";

const PlaceMap = dynamic(
  () => import("@/components/PlaceMap"),
  {
    ssr: false,
    loading: () => (
      <div className="mt-8 h-[28rem] animate-pulse rounded-3xl border border-white/10 bg-[#121936]" />
    ),
  },
);

export default function PlacesSection({ language }: { language: Language }) {
  const t = PLACES_COPY[language];
  const {
    places,
    mapPlaces,
    placesStatus,
    category,
    categories,
    limit,
    offset,
    isLoadingPlaces,
    setCategory,
    setLimit,
    setOffset,
  } = usePlacesDiscovery(language);

  return (
    <section
      aria-labelledby="places-heading"
      className="border-t border-white/10 bg-[#0B112B] px-4 py-14 sm:px-6 sm:py-16"
    >
      <div className="mx-auto max-w-6xl">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.25em] text-[#FFC83D]">
              {t.eyebrow}
            </p>

            <h2
              id="places-heading"
              className="mt-3 text-3xl font-bold tracking-tight sm:text-4xl"
            >
              {t.heading}
            </h2>
          </div>

          <p
            role="status"
            aria-live="polite"
            className="text-sm text-[#A9B1D6]"
          >
            {placesStatus}
          </p>
        </div>

        <PlaceFilters
          language={language}
          categories={categories}
          category={category}
          limit={limit}
          onCategoryChange={(newCategory) => {
            setCategory(newCategory);
            setOffset(0);
          }}
          onLimitChange={(newLimit) => {
            setLimit(newLimit);
            setOffset(0);
          }}
          onApply={() => {
            setOffset(0);
          }}
          onClear={() => {
            setCategory("");
            setLimit(5);
            setOffset(0);
          }}
        />

        {mapPlaces.length > 0 && (
          <PlaceMap
            places={mapPlaces}
            language={language}
          />
        )}

        {isLoadingPlaces ? (
          <div className="mt-8 rounded-3xl border border-white/10 bg-[#121936] p-8 text-center text-[#A9B1D6]">
            {t.loading}
          </div>
        ) : places.length > 0 ? (
          <div className="mt-8 grid gap-5 md:grid-cols-2">
            {places.map((place) => (
              <PlaceCard key={place.id} place={place} language={language} />
            ))}
          </div>
        ) : (
          <div className="mt-8 rounded-3xl border border-white/10 bg-[#121936] p-8 text-center text-[#A9B1D6]">
            {placesStatus}
          </div>
        )}

        {!isLoadingPlaces &&
          places.length > 0 && (
            <div className="mt-8 flex items-center justify-between gap-4">
              <button
                type="button"
                disabled={offset === 0}
                onClick={() => {
                  setOffset((currentOffset) =>
                    Math.max(0, currentOffset - limit),
                  );
                }}
                className="min-h-11 rounded-xl border border-white/10 px-5 font-medium text-[#FFF8E7] transition hover:border-[#FF6846]/50 disabled:cursor-not-allowed disabled:opacity-40"
              >
                {t.previous}
              </button>

              <p className="text-sm text-[#A9B1D6]">
                {t.page} {Math.floor(offset / limit) + 1}
              </p>

              <button
                type="button"
                disabled={places.length < limit}
                onClick={() => {
                  setOffset(
                    (currentOffset) => currentOffset + limit,
                  );
                }}
                className="min-h-11 rounded-xl bg-[#FF6846] px-5 font-semibold text-[#070B24] transition hover:bg-[#FF826B] disabled:cursor-not-allowed disabled:opacity-40"
              >
                {t.next}
              </button>
            </div>
          )}
      </div>
    </section>
  );
}
