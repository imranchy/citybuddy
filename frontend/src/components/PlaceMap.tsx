"use client";

import L from "leaflet";
import { useEffect, useMemo, useRef, useState } from "react";

import type { Place } from "@/types/place";
import type { Language } from "@/types/language";
import { getAppleDirectionsUrl, getGoogleDirectionsUrl } from "@/lib/maps";
import { examplePicture } from "@/lib/examplePictures";
import { categoryPin } from "@/lib/placePins";
import { CARD_COPY, categoryLabel, placeAddress } from "@/lib/placeText";
import { TURIN_BOUNDARY } from "@/lib/turinBoundary";

type PlaceMapProps = { places: Place[]; language: Language };

const CITY = L.latLngBounds(TURIN_BOUNDARY.flat());
const FAR_AWAY: L.LatLngTuple[] = [[40, 0], [50, 0], [50, 15], [40, 15]];
const CLUSTER_PIXELS = 46;
const SINGLE_PINS_FROM_ZOOM = 16;

/** Is the place inside the city border? (Ray casting; the data also holds neighbouring towns.) */
function isInTurin({ latitude, longitude }: Place): boolean {
  return TURIN_BOUNDARY.some((ring) => ring.reduce((isInside, [lat, lon], index) => {
    const [previousLat, previousLon] = ring[(index || ring.length) - 1];
    const isCrossed = (lat > latitude) !== (previousLat > latitude)
      && longitude < ((previousLon - lon) * (latitude - lat)) / (previousLat - lat) + lon;
    return isCrossed ? !isInside : isInside;
  }, false));
}

function element(tag: string, text: string, style: Partial<CSSStyleDeclaration> = {}): HTMLElement {
  const node = document.createElement(tag);
  node.textContent = text; // never HTML: names come from outside
  Object.assign(node.style, style);
  return node;
}

function link(text: string, url: string, style: Partial<CSSStyleDeclaration>): HTMLElement {
  const node = element("a", text, style) as HTMLAnchorElement;
  node.href = url;
  node.target = "_blank";
  node.rel = "noopener noreferrer";
  return node;
}

function createPopup(place: Place, language: Language): HTMLElement {
  const t = CARD_COPY[language];
  const container = element("div", "", { width: "220px" });
  const isExample = !place.primary_image;
  const image = place.primary_image ?? examplePicture(place);
  if (image) {
    const photo = document.createElement("img");
    photo.src = image.thumbnail_url ?? image.image_url;
    photo.alt = isExample ? `${t.examplePicture}: ${categoryLabel(place.category, language)}` : place.name;
    Object.assign(photo.style, { width: "220px", height: "120px", objectFit: "cover", borderRadius: "8px", display: "block" });
    container.append(photo);
    if (isExample) container.append(element("div", t.examplePicture, { fontSize: "11px", fontWeight: "600", marginTop: "4px" }));
    container.append(link(`${t.photoBy} ${image.attribution} · ${image.license}`, image.source_page_url, {
      color: "#666", fontSize: "10px", display: "block", margin: "3px 0 6px", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap",
    }));
  }
  const button: Partial<CSSStyleDeclaration> = { background: "#1A73E8", color: "#fff", borderRadius: "999px", padding: "5px 11px", fontWeight: "600", fontSize: "12px" };
  const actions = element("div", "", { display: "flex", gap: "6px" });
  actions.append(link("Google Maps", getGoogleDirectionsUrl(place), button), link("Apple Maps", getAppleDirectionsUrl(place), { ...button, background: "#333" }));
  container.append(
    element("strong", place.name, { fontSize: "15px", display: "block" }),
    element("div", `${categoryPin(place.category).icon} ${categoryLabel(place.category, language)}`, { color: "#555", margin: "2px 0" }),
    element("div", placeAddress(place.address, place.city), { margin: "2px 0 8px" }),
    element("div", t.directions, { fontWeight: "600", margin: "0 0 4px" }),
    actions,
  );
  return container;
}

/** A coloured drop with the symbol of the category. The symbol and colour are our own constants. */
function pinIcon(category: string): L.DivIcon {
  const { icon, colour } = categoryPin(category);
  return L.divIcon({
    className: "",
    iconSize: [34, 42],
    iconAnchor: [17, 41],
    popupAnchor: [0, -38],
    html: `<div style="position:relative;width:34px;height:42px"><div style="position:absolute;left:1px;top:0;width:32px;height:32px;box-sizing:border-box;background:${colour};border:2px solid #fff;border-radius:50% 50% 50% 0;transform:rotate(-45deg);box-shadow:0 2px 5px #0007"></div><span style="position:absolute;left:0;top:0;width:34px;line-height:32px;text-align:center;font-size:16px">${icon}</span></div>`,
  });
}

function clusterIcon(count: number): L.DivIcon {
  return L.divIcon({
    className: "",
    iconSize: [40, 40],
    html: `<div style="width:40px;height:40px;box-sizing:border-box;border-radius:50%;background:#FF6846;border:3px solid #FFC83D;color:#070B24;font:700 14px/34px Arial;text-align:center;box-shadow:0 2px 6px #0007">${count}</div>`,
  });
}

/** Places that would overlap at this zoom become one bubble with a number. */
function clusters(map: L.Map, places: Place[]): Place[][] {
  if (map.getZoom() >= SINGLE_PINS_FROM_ZOOM) return places.map((place) => [place]);
  const groups: { point: L.Point; members: Place[] }[] = [];
  for (const place of places) {
    const point = map.project([place.latitude, place.longitude]);
    const near = groups.find((group) => group.point.distanceTo(point) < CLUSTER_PIXELS);
    if (near) near.members.push(place);
    else groups.push({ point, members: [place] });
  }
  return groups.map((group) => group.members);
}

export default function PlaceMap({ places: allPlaces, language }: PlaceMapProps) {
  const frameRef = useRef<HTMLDivElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<L.Map | null>(null);
  const markersRef = useRef<L.LayerGroup | null>(null);
  const [isFull, setIsFull] = useState(false);
  const t = CARD_COPY[language];

  const places = useMemo(() => allPlaces.filter(isInTurin), [allPlaces]);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      center: CITY.getCenter(),
      zoom: 12,
      zoomControl: false,
      maxBounds: CITY.pad(0.05),
      maxBoundsViscosity: 1,
      zoomAnimation: false,
      fadeAnimation: false,
      markerZoomAnimation: false,
    });
    L.control.zoom({ position: "bottomright" }).addTo(map);
    L.control.scale({ imperial: false }).addTo(map);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      bounds: CITY.pad(0.05),
      maxZoom: 19,
    }).addTo(map);
    // Everything outside the city border is covered.
    L.polygon([FAR_AWAY, ...TURIN_BOUNDARY], {
      stroke: false, fillColor: "#0B112B", fillOpacity: 1, interactive: false,
    }).addTo(map);
    L.polygon(TURIN_BOUNDARY, { color: "#FF6846", weight: 3, fill: false, interactive: false }).addTo(map);

    // The farthest zoom is the one at which the whole city just fits.
    const fitCity = () => {
      map.invalidateSize();
      map.setMinZoom(0);
      const farthest = map.getBoundsZoom(CITY);
      map.setMinZoom(farthest);
      if (map.getZoom() < farthest) map.setZoom(farthest);
    };
    const observer = new ResizeObserver(fitCity);
    observer.observe(containerRef.current);
    fitCity();
    map.fitBounds(CITY);

    mapRef.current = map;
    markersRef.current = L.layerGroup().addTo(map);

    return () => {
      observer.disconnect();
      markersRef.current = null;
      mapRef.current = null;
      map.remove();
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const markers = markersRef.current;
    if (!map || !markers) return;

    const draw = () => {
      markers.clearLayers();
      for (const members of clusters(map, places)) {
        const [first] = members;
        if (members.length === 1) {
          L.marker([first.latitude, first.longitude], { icon: pinIcon(first.category), title: first.name, alt: first.name })
            .bindPopup(() => createPopup(first, language))
            .addTo(markers);
          continue;
        }
        const area = L.latLngBounds(members.map((place) => [place.latitude, place.longitude]));
        L.marker(area.getCenter(), { icon: clusterIcon(members.length), title: members.slice(0, 8).map((place) => place.name).join(", "), alt: String(members.length) })
          .on("click", () => map.setView(area.getCenter(), Math.min(SINGLE_PINS_FROM_ZOOM, Math.max(map.getBoundsZoom(area), map.getZoom() + 2))))
          .addTo(markers);
      }
    };
    draw();
    map.on("zoomend", draw);
    return () => {
      map.off("zoomend", draw);
    };
  }, [places, language]);

  useEffect(() => {
    const update = () => setIsFull(document.fullscreenElement !== null && document.fullscreenElement === frameRef.current);
    document.addEventListener("fullscreenchange", update);
    return () => document.removeEventListener("fullscreenchange", update);
  }, []);

  function toggleFullScreen() {
    if (document.fullscreenElement) void document.exitFullscreen();
    else void frameRef.current?.requestFullscreen?.();
  }

  const button = { background: "#FFFFFF", color: "#070B24", boxShadow: "0 1px 4px #0006" };

  return (
    <div ref={frameRef} className="mt-8 flex flex-col overflow-hidden rounded-3xl border border-white/10 bg-[#0B112B]">
      <div className="relative" style={isFull ? { flex: 1 } : { height: "36rem" }}>
        <div className="absolute flex gap-2" style={{ zIndex: 1000, top: 12, right: 12 }}>
          <button type="button" onClick={() => mapRef.current?.fitBounds(CITY)} aria-label={t.wholeCity} title={t.wholeCity} className="rounded-xl px-3 py-2 text-sm font-bold" style={button}>⌂</button>
          <button type="button" onClick={toggleFullScreen} aria-label={t.fullScreen} title={t.fullScreen} className="rounded-xl px-3 py-2 text-sm font-bold" style={button}>⛶</button>
        </div>
        <div ref={containerRef} aria-label={t.mapLabel} style={{ position: "absolute", inset: 0, background: "#0B112B" }} />
      </div>
    </div>
  );
}
