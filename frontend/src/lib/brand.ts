// The API still uses the internal "CityBuddy" name in some response text.
export function withBrandName(text: string): string {
  return text.replaceAll("CityBuddy", "TorinoBuddy");
}
