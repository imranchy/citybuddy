"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { SPEECH_LOCALES } from "@/hooks/useSpeech";
import type { Language } from "@/types/language";

type Recognition = {
  lang: string;
  interimResults: boolean;
  start: () => void;
  stop: () => void;
  abort: () => void;
  onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
};
type RecognitionWindow = Window & {
  SpeechRecognition?: new () => Recognition;
  webkitSpeechRecognition?: new () => Recognition;
};
export type VoiceProblem = "noVoiceInput" | "microphoneDenied" | "voiceFailed";

/**
 * Turns speech into text with the browser's own recogniser. To use a voice model later,
 * replace the body of `listen`; the chat only needs the text.
 */
export default function useVoiceInput(onText: (text: string) => void, onProblem: (problem: VoiceProblem) => void) {
  const [isListening, setIsListening] = useState(false);
  const recognition = useRef<Recognition | null>(null);

  const cancel = useCallback(() => {
    recognition.current?.abort();
    recognition.current = null;
    setIsListening(false);
  }, []);

  function listen(language: Language) {
    const { SpeechRecognition, webkitSpeechRecognition } = window as RecognitionWindow;
    const Recogniser = SpeechRecognition ?? webkitSpeechRecognition;
    if (!Recogniser) return onProblem("noVoiceInput");
    const active = new Recogniser();
    recognition.current = active;
    active.lang = SPEECH_LOCALES[language];
    active.interimResults = true;
    active.onresult = (event) => {
      if (recognition.current === active) onText(Array.from(event.results, (result) => result[0].transcript).join(" ").trim());
    };
    active.onerror = ({ error }) => {
      if (recognition.current !== active || error === "aborted" || error === "no-speech") return;
      onProblem(error === "not-allowed" || error === "service-not-allowed" ? "microphoneDenied" : "voiceFailed");
    };
    active.onend = () => {
      if (recognition.current !== active) return;
      recognition.current = null;
      setIsListening(false);
    };
    try {
      active.start();
      setIsListening(true);
    } catch {
      recognition.current = null;
      onProblem("voiceFailed");
    }
  }

  useEffect(() => cancel, [cancel]);

  return { isListening, listen, finish: () => recognition.current?.stop(), cancel };
}
