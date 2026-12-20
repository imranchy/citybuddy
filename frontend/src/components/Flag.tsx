import type { Language } from "@/types/language";

// Windows does not draw flag emoji, so the flags are small drawings.
const STRIPES: Record<Exclude<Language, "en">, { colours: [string, string, string]; isVertical: boolean; sizes?: [number, number, number] }> = {
  it: { colours: ["#009246", "#FFFFFF", "#CE2B37"], isVertical: true },
  es: { colours: ["#AA151B", "#F1BF00", "#AA151B"], isVertical: false, sizes: [10, 20, 10] },
  de: { colours: ["#000000", "#DD0000", "#FFCE00"], isVertical: false },
  fr: { colours: ["#0055A4", "#FFFFFF", "#EF4135"], isVertical: true },
};

function UnitedKingdom() {
  return (
    <>
      <path fill="#012169" d="M0 0h60v40H0z" />
      <path stroke="#FFFFFF" strokeWidth="8" d="m0 0 60 40M60 0 0 40" />
      <path stroke="#C8102E" strokeWidth="3" d="m0 0 60 40M60 0 0 40" />
      <path stroke="#FFFFFF" strokeWidth="13" d="M30 0v40M0 20h60" />
      <path stroke="#C8102E" strokeWidth="8" d="M30 0v40M0 20h60" />
    </>
  );
}

function Stripes({ language }: { language: Exclude<Language, "en"> }) {
  const { colours, isVertical, sizes } = STRIPES[language];
  const length = isVertical ? 60 : 40;
  const widths = sizes ?? [length / 3, length / 3, length / 3];
  const starts = [0, widths[0], widths[0] + widths[1]];
  return colours.map((colour, index) => (
    <rect
      key={index}
      fill={colour}
      x={isVertical ? starts[index] : 0}
      y={isVertical ? 0 : starts[index]}
      width={isVertical ? widths[index] : 60}
      height={isVertical ? 40 : widths[index]}
    />
  ));
}

export default function Flag({ language }: { language: Language }) {
  return (
    <svg aria-hidden="true" viewBox="0 0 60 40" width="24" height="16" className="shrink-0 overflow-hidden rounded">
      {language === "en" ? <UnitedKingdom /> : <Stripes language={language} />}
    </svg>
  );
}
