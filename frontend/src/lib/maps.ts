import type { Place } from "@/types/place";

export function getGoogleDirectionsUrl(
  place: Place,
): string {
  const parameters = new URLSearchParams({
    api: "1",
    destination: `${place.latitude},${place.longitude}`,
    dir_action: "navigate",
  });

  return `https://www.google.com/maps/dir/?${parameters.toString()}`;
}

export function getAppleDirectionsUrl(place: Place): string {
  const parameters = new URLSearchParams({
    daddr: `${place.latitude},${place.longitude}`,
    q: place.name,
  });

  return `https://maps.apple.com/?${parameters.toString()}`;
}
