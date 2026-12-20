"use client";

import { FormEvent, useEffect, useRef, useState } from "react";

import AssistantPlaceCard from "@/components/AssistantPlaceCard";
import { sendAssistantMessage } from "@/lib/api";
import type { AssistantChatResponse, ConversationMessage } from "@/types/assistant";
import useSpeech from "@/hooks/useSpeech";
import useVoiceInput, { type VoiceProblem } from "@/hooks/useVoiceInput";
import { isLanguage, type Language } from "@/types/language";
import { withBrandName } from "@/lib/brand";
import { CHAT_COPY } from "@/lib/i18n";

type AssistantTurn = { id: number; question: string; language: Language; response: AssistantChatResponse };
type MessageKey = "empty" | "offline" | "failure" | "noSpeech" | "speakerReady" | VoiceProblem;
type Props = { isApiConnected: boolean; language: Language };

function history(turns: AssistantTurn[]): ConversationMessage[] {
  return turns.flatMap((turn) => [
    { role: "user" as const, content: turn.question },
    { role: "assistant" as const, content: [turn.response.answer, ...turn.response.recommendations.map((item) => `${item.place.name}: ${item.reason}`)].join("\n").slice(0, 2000) },
  ]).slice(-10);
}

function spokenText({ response }: AssistantTurn): string {
  return withBrandName([response.answer, ...response.recommendations.map((item) => `${item.place.name}. ${item.reason}`)].join("\n"));
}

function SpeakerIcon({ isOn }: { isOn: boolean }) {
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M4 9v6h4l5 4V5L8 9H4z" fill="currentColor" />
      {isOn ? <path d="M16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12" /> : <path d="m17 9.5 5 5m0-5-5 5" />}
    </svg>
  );
}

function MicrophoneIcon() {
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <rect x="9" y="3" width="6" height="11" rx="3" fill="currentColor" />
      <path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3m-3 0h6" />
    </svg>
  );
}

export default function AssistantChat({ isApiConnected, language }: Props) {
  const [query, setQuery] = useState("");
  const [turns, setTurns] = useState<AssistantTurn[]>([]);
  const [isSending, setIsSending] = useState(false);
  const [message, setMessage] = useState<MessageKey | "">("");
  const [readAloud, setReadAloud] = useState(false);
  const { isSupported, speakingId, speak, stop } = useSpeech();
  const voice = useVoiceInput(setQuery, setMessage);
  const nextId = useRef(1);
  const controller = useRef<AbortController | null>(null);
  const transcript = useRef<HTMLDivElement | null>(null);
  const t = CHAT_COPY[language];

  useEffect(() => () => controller.current?.abort(), []);
  useEffect(() => {
    if (turns.length) transcript.current?.scrollTo({ top: transcript.current.scrollHeight, behavior: "smooth" });
  }, [turns, isSending]);

  async function submitText(text: string) {
    const question = text.trim();
    if (!question) return setMessage("empty");
    if (!isApiConnected) return setMessage("offline");
    voice.cancel();
    controller.current?.abort();
    const active = new AbortController();
    controller.current = active;
    stop();
    setIsSending(true); setMessage("");
    try {
      const previousIds = turns.at(-1)?.response.recommendations.map((item) => item.place.id) ?? [];
      const response = await sendAssistantMessage({
        message: question,
        language: language,
        history: history(turns),
        context_place_ids: previousIds,
      }, active.signal);
      const answered = response.intent.language;
      const responseLanguage = isLanguage(answered) ? answered : language;
      const turn = { id: nextId.current++, question, language: responseLanguage, response };
      setTurns((current) => [...current, turn]);
      if (readAloud) speak(turn.id, spokenText(turn), turn.language);
      setQuery("");
    } catch (error) {
      if (!(error instanceof Error && error.name === "AbortError")) setMessage("failure");
    } finally {
      if (controller.current === active) { controller.current = null; setIsSending(false); }
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) { event.preventDefault(); void submitText(query); }

  function toggleReadAloud() {
    if (!isSupported) return setMessage("noSpeech");
    if (readAloud) {
      stop();
      setMessage("");
    } else {
      setMessage("speakerReady");
      const latest = turns.at(-1);
      if (latest) speak(latest.id, spokenText(latest), latest.language);
    }
    setReadAloud(!readAloud);
  }

  function toggleMicrophone() {
    if (voice.isListening) return voice.finish();
    stop(); // otherwise the microphone would hear the answer being read
    setMessage("");
    voice.listen(language);
  }

  const composer = (
    <form onSubmit={submit} className={`bg-[#121936] p-3 ${turns.length > 0 ? "border-t border-white/10" : ""}`}>
      <div className="flex flex-wrap gap-2">
        <label htmlFor="city-search" className="sr-only">{t.input}</label>
        <textarea id="city-search" value={query} onChange={(event) => setQuery(event.target.value)} onKeyDown={(event) => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); event.currentTarget.form?.requestSubmit(); } }} placeholder={t.input} rows={1} maxLength={2000} disabled={isSending} style={{ flex: "1 1 16rem" }} className="min-h-12 resize-none rounded-xl border border-white/10 bg-[#0B112B] px-4 py-3 text-[#FFF8E7] outline-none placeholder:text-[#A9B1D6]/60 focus:border-[#FF6846]" />
        <button disabled={isSending || !isApiConnected} className="rounded-xl bg-[#FF6846] px-5 font-semibold text-[#070B24] disabled:opacity-50">{isSending ? t.thinking : t.send}</button>
        <button type="button" onClick={toggleMicrophone} disabled={isSending} aria-pressed={voice.isListening} aria-label={voice.isListening ? t.micOff : t.micOn} title={voice.isListening ? t.micOff : t.micOn} className={`flex min-h-12 shrink-0 items-center justify-center rounded-xl border px-3 transition disabled:opacity-50 ${voice.isListening ? "animate-pulse border-[#FF6846] bg-[#FF6846] text-[#070B24]" : "border-white/10 text-[#FFC83D] hover:border-[#FFC83D]/60"}`}>
          <MicrophoneIcon />
        </button>
        <button type="button" onClick={toggleReadAloud} aria-pressed={readAloud} aria-label={readAloud ? t.speakerOff : t.speakerOn} title={readAloud ? t.speakerOff : t.speakerOn} className={`flex min-h-12 shrink-0 px-3 items-center justify-center rounded-xl border transition ${readAloud ? "border-[#FFC83D] bg-[#FFC83D] text-[#070B24]" : "border-white/10 text-[#FFC83D] hover:border-[#FFC83D]/60"}`}>
          <SpeakerIcon isOn={readAloud} />
        </button>
      </div>
      {turns.length > 0 && <button type="button" onClick={() => { stop(); setTurns([]); setQuery(""); setMessage(""); }} className="ml-auto block mt-2 rounded-full border border-white/10 px-3 py-2 text-xs text-[#A9B1D6]">{t.reset}</button>}
    </form>
  );

  return (
    <div className="mx-auto mt-10 max-w-5xl text-left">
      <section aria-label="TorinoBuddy" className="overflow-hidden rounded-3xl border border-white/10 bg-[#121936] shadow-2xl">
        {turns.length === 0 ? (
          <div className="p-3">
            {composer}
          </div>
        ) : (
          <>
            <div ref={transcript} className="max-h-[68vh] space-y-6 overflow-y-auto p-4 sm:p-6">
              {turns.map((turn) => (
                <article key={turn.id} className="space-y-3">
                  <div className="ml-auto max-w-2xl rounded-2xl rounded-br-md bg-[#FF6846] px-4 py-3 text-[#070B24]"><p className="text-[11px] font-bold uppercase tracking-wider opacity-70">{t.you}</p><p className="mt-1">{turn.question}</p></div>
                  <div className="max-w-3xl rounded-2xl rounded-tl-md border border-white/10 bg-[#0B112B]/60 p-4">
                    <div className="flex items-center justify-between gap-3">
                      <span className="text-xs font-semibold uppercase tracking-wider text-[#FFC83D]">TorinoBuddy</span>
                      {isSupported && <button type="button" onClick={() => (speakingId === turn.id ? stop() : speak(turn.id, spokenText(turn), turn.language))} className="rounded-full border border-white/10 px-3 py-1 text-xs text-[#A9B1D6] hover:text-[#FFF8E7]">{speakingId === turn.id ? t.stop : t.listen}</button>}
                    </div>
                    <p className="mt-3 leading-7">{withBrandName(turn.response.answer)}</p>
                    {turn.response.transport_disclaimer && <p className="mt-3 rounded-xl border border-[#FFC83D]/20 bg-[#FFC83D]/10 p-3 text-sm leading-6">{turn.response.transport_disclaimer}</p>}
                  </div>
                  {turn.response.recommendations.length > 0 && <div className="grid max-w-3xl gap-3 sm:grid-cols-2">{turn.response.recommendations.map((item) => <AssistantPlaceCard key={item.place.id} recommendation={item} language={language} />)}</div>}
                </article>
              ))}
              {isSending && <p role="status" className="text-sm text-[#A9B1D6]">{t.thinking}</p>}
            </div>
            <div className="sticky bottom-0">{composer}</div>
          </>
        )}
      </section>
      {voice.isListening && <p role="status" className="mt-3 text-sm text-[#FFC83D]">{t.listening}</p>}
      {message && <p role="status" className="mt-3 text-sm text-[#A9B1D6]">{t[message]}</p>}
    </div>
  );
}
