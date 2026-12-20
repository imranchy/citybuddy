"use client";

import { type KeyboardEvent, useEffect, useRef, useState } from "react";

import Flag from "@/components/Flag";
import { LANGUAGE_OPTIONS, type Language } from "@/types/language";

type Props = { label: string; language: Language; onChange: (language: Language) => void };

/** A list instead of a native select, because a native select cannot show the flag pictures. */
export default function LanguageMenu({ label, language, onChange }: Props) {
  const [isOpen, setIsOpen] = useState(false);
  const [active, setActive] = useState(0);
  const root = useRef<HTMLDivElement | null>(null);
  const selected = LANGUAGE_OPTIONS.findIndex((option) => option.value === language);

  useEffect(() => {
    if (!isOpen) return;
    const closeOutside = (event: PointerEvent) => {
      if (!root.current?.contains(event.target as Node)) setIsOpen(false);
    };
    document.addEventListener("pointerdown", closeOutside);
    return () => document.removeEventListener("pointerdown", closeOutside);
  }, [isOpen]);

  function open() {
    setActive(selected);
    setIsOpen(true);
  }

  function choose(index: number) {
    onChange(LANGUAGE_OPTIONS[index].value);
    setIsOpen(false);
  }

  function handleKey(event: KeyboardEvent) {
    const last = LANGUAGE_OPTIONS.length - 1;
    if (event.key === "Tab") return setIsOpen(false);
    if (!["ArrowDown", "ArrowUp", "Home", "End", "Enter", " ", "Escape"].includes(event.key)) return;
    event.preventDefault();
    if (event.key === "Escape") return setIsOpen(false);
    if (!isOpen) return open();
    if (event.key === "Enter" || event.key === " ") return choose(active);
    if (event.key === "Home") return setActive(0);
    if (event.key === "End") return setActive(last);
    setActive((current) => (event.key === "ArrowDown" ? Math.min(last, current + 1) : Math.max(0, current - 1)));
  }

  return (
    <div ref={root} className="relative shrink-0">
      <button
        type="button"
        role="combobox"
        aria-label={label}
        aria-haspopup="listbox"
        aria-expanded={isOpen}
        aria-controls="language-list"
        aria-activedescendant={isOpen ? `language-${LANGUAGE_OPTIONS[active].value}` : undefined}
        onClick={() => (isOpen ? setIsOpen(false) : open())}
        onKeyDown={handleKey}
        className="flex items-center gap-2 rounded-full border border-white/10 bg-[#0B112B] px-3 py-2 text-sm font-medium text-[#FFF8E7]"
      >
        <Flag language={language} />
        {LANGUAGE_OPTIONS[selected].label}
        <span aria-hidden="true" className="text-xs text-[#A9B1D6]">▾</span>
      </button>

      <ul
        id="language-list"
        role="listbox"
        aria-label={label}
        hidden={!isOpen}
        style={{ zIndex: 1100 }}
        className="absolute right-0 top-full mt-2 min-w-full overflow-hidden rounded-2xl border border-white/10 bg-[#121936] py-2 shadow-2xl"
      >
        {LANGUAGE_OPTIONS.map((option, index) => (
          <li
            key={option.value}
            id={`language-${option.value}`}
            role="option"
            aria-selected={option.value === language}
            onClick={() => choose(index)}
            onPointerEnter={() => setActive(index)}
            className={`flex cursor-pointer items-center gap-3 whitespace-nowrap px-4 py-2 text-sm ${index === active ? "bg-[#FF6846]/15 text-[#FFF8E7]" : "text-[#A9B1D6]"}`}
          >
            <Flag language={option.value} />
            {option.label}
          </li>
        ))}
      </ul>
    </div>
  );
}
