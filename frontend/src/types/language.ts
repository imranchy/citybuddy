export type Language = "en" | "it" | "es" | "de" | "fr";

export const LANGUAGE_OPTIONS: ReadonlyArray<{ value: Language; label: string }> = [
  { value: "en", label: "English" },
  { value: "it", label: "Italiano" },
  { value: "es", label: "Español" },
  { value: "de", label: "Deutsch" },
  { value: "fr", label: "Français" },
];

export function isLanguage(value: unknown): value is Language {
  return LANGUAGE_OPTIONS.some((option) => option.value === value);
}
