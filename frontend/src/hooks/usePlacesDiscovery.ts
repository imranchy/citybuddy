"use client";

import { useEffect, useState } from "react";

import {
  getPlaceCategories,
  getPlaces,
} from "@/lib/api";
import type { CategoryGroup, Place } from "@/types/place";
import type { Language } from "@/types/language";
import { DISCOVERY_STATUS_COPY } from "@/lib/i18n";

// TorinoBuddy covers Turin only. The API includes the neighbouring municipalities.
const CITY = "Torino";
const MAP_PAGE = 200;

export default function usePlacesDiscovery(language: Language) {
  const t = DISCOVERY_STATUS_COPY[language];
  const [places, setPlaces] = useState<Place[]>([]);
  const [placesStatus, setPlacesStatus] =
    useState(DISCOVERY_STATUS_COPY.en.loading);
  const [category, setCategory] = useState("");
  const [categories, setCategories] = useState<CategoryGroup[]>([]);
  const [limit, setLimit] = useState(5);
  const [offset, setOffset] = useState(0);
  const [isLoadingPlaces, setIsLoadingPlaces] = useState(true);
  const [mapPlaces, setMapPlaces] = useState<Place[]>([]);

  // The map shows every place of the chosen category, not only the current page.
  useEffect(() => {
    const controller = new AbortController();

    async function loadMap() {
      const found: Place[] = [];
      for (let start = 0; ; start += MAP_PAGE) {
        const page = await getPlaces({ category, city: CITY, limit: MAP_PAGE, offset: start }, controller.signal);
        found.push(...page);
        if (page.length < MAP_PAGE) break;
      }
      setMapPlaces(found);
    }

    loadMap().catch(() => {
      if (!controller.signal.aborted) setMapPlaces([]);
    });
    return () => controller.abort();
  }, [category]);

  useEffect(() => {
    const controller = new AbortController();

    async function loadCategories() {
      try {
        const data = await getPlaceCategories(controller.signal);
        setCategories(data);
      } catch (error) {
        if (
          error instanceof Error &&
          error.name === "AbortError"
        ) {
          return;
        }

        setCategories([]);
      }
    }

    loadCategories();

    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();

    async function loadPlaces() {
      setIsLoadingPlaces(true);
      setPlacesStatus(t.loading);

      try {
        const data = await getPlaces({ category, city: CITY, limit, offset }, controller.signal);

        setPlaces(data);
        setPlacesStatus(
          data.length === 1 ? t.one : t.many(data.length),
        );
      } catch (error) {
        if (
          error instanceof Error &&
          error.name === "AbortError"
        ) {
          return;
        }

        setPlaces([]);
        setPlacesStatus(t.unavailable);
      } finally {
        if (!controller.signal.aborted) {
          setIsLoadingPlaces(false);
        }
      }
    }

    loadPlaces();

    return () => controller.abort();
  }, [
    category,
    limit,
    offset,
    language,
    t,
  ]);

  return {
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
  };
}
