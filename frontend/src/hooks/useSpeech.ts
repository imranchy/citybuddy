"use client";

import { useCallback, useEffect, useState, useSyncExternalStore } from "react";

export const SPEECH_LOCALES: Record<string, string> = { en: "en-GB", it: "it-IT", es: "es-ES", de: "de-DE", fr: "fr-FR" };

function findVoice(language: string): SpeechSynthesisVoice | undefined {
  const voices = window.speechSynthesis.getVoices().filter((voice) => voice.lang.toLowerCase().startsWith(language));
  // A voice installed on the device keeps the text on the device.
  return voices.find((voice) => voice.localService) ?? voices[0];
}

/** Reads text aloud with the voices of the browser. `speakingId` says which text is being read. */
export default function useSpeech() {
  const isSupported = useSyncExternalStore(() => () => {}, () => "speechSynthesis" in window, () => true);
  const [speakingId, setSpeakingId] = useState<number | null>(null);

  const stop = useCallback(() => {
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    setSpeakingId(null);
  }, []);

  const speak = useCallback((id: number, text: string, language: string) => {
    if (!("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    // Some browsers stop after about 15 seconds of one text, so it is read sentence by sentence.
    const parts = text.match(/[^.!?\n]+[.!?]*/g)?.map((part) => part.trim()).filter(Boolean) ?? [];
    if (parts.length === 0) return;
    const finished = () => setSpeakingId((current) => (current === id ? null : current));
    parts.forEach((part, index) => {
      const utterance = new SpeechSynthesisUtterance(part);
      utterance.lang = SPEECH_LOCALES[language] ?? language;
      utterance.voice = findVoice(language) ?? null;
      if (index === parts.length - 1) utterance.onend = finished;
      utterance.onerror = (event) => {
        if (event.error !== "interrupted" && event.error !== "canceled") finished();
      };
      window.speechSynthesis.speak(utterance);
    });
    setSpeakingId(id);
  }, []);

  useEffect(() => {
    if (!("speechSynthesis" in window)) return;
    window.speechSynthesis.getVoices(); // some browsers load the list only after the first call
    return () => window.speechSynthesis.cancel();
  }, []);

  return { isSupported, speakingId, speak, stop };
}
