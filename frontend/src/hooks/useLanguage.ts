"use client";

import { useEffect, useSyncExternalStore } from "react";

import { isLanguage, type Language } from "@/types/language";

const STORAGE_KEY = "citybuddy-language";
const listeners = new Set<() => void>();
let chosen: Language | null = null; // keeps working when the browser blocks storage

function read(): Language {
  if (chosen) return chosen;
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY);
    return isLanguage(saved) ? saved : "en";
  } catch {
    return "en";
  }
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function choose(language: Language) {
  chosen = language;
  try {
    window.localStorage.setItem(STORAGE_KEY, language);
  } catch {
    // The choice still applies until the page is closed.
  }
  listeners.forEach((listener) => listener());
}

export default function useLanguage(): [Language, (language: Language) => void] {
  const language = useSyncExternalStore<Language>(subscribe, read, () => "en");

  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);

  return [language, choose];
}
