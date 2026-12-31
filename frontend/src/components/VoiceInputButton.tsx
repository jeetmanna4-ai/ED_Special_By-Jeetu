"use client";

import React, { useEffect, useRef, useState } from "react";
import { Mic, MicOff } from "lucide-react";

interface SpeechRecognitionAlternativeLike {
  transcript: string;
}

interface SpeechRecognitionResultLike {
  readonly isFinal: boolean;
  readonly length: number;
  [index: number]: SpeechRecognitionAlternativeLike;
}

interface SpeechRecognitionResultListLike {
  readonly length: number;
  [index: number]: SpeechRecognitionResultLike;
}

interface SpeechRecognitionEventLike {
  readonly resultIndex: number;
  readonly results: SpeechRecognitionResultListLike;
}

interface SpeechRecognitionErrorEventLike {
  readonly error: string;
}

interface SpeechRecognitionInstance {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  onresult: ((ev: SpeechRecognitionEventLike) => void) | null;
  onerror: ((ev: SpeechRecognitionErrorEventLike) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

type SpeechRecognitionConstructor = new () => SpeechRecognitionInstance;

interface WindowWithSpeech extends Window {
  SpeechRecognition?: SpeechRecognitionConstructor;
  webkitSpeechRecognition?: SpeechRecognitionConstructor;
}

interface VoiceInputButtonProps {
  currentText: string;
  onTranscript: (combinedText: string) => void;
  onAutoSubmit?: (finalText: string) => void;
  autoStopSeconds?: number;
  onStartListening?: () => void;
  onError?: (message: string) => void;
  variant?: "default" | "compact" | "icon";
  compact?: boolean;
  disabled?: boolean;
}

/**
 * Microphone dictation button powered by browser Web Speech API.
 * Automatically stops and invokes onAutoSubmit after 5s (configurable) of silence.
 */
export function VoiceInputButton({
  currentText,
  onTranscript,
  onAutoSubmit,
  autoStopSeconds = 5,
  onStartListening,
  onError,
  variant,
  compact = false,
  disabled = false,
}: VoiceInputButtonProps) {
  const resolvedVariant: "default" | "compact" | "icon" =
    variant ?? (compact ? "compact" : "default");

  const [listening, setListening] = useState(false);
  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);
  const silenceTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const baseTextRef = useRef<string>("");
  const latestCombinedRef = useRef<string>("");
  const lastSpokenRef = useRef<string>("");
  const hasSpokenRef = useRef<boolean>(false);

  const currentTextRef = useRef<string>(currentText);
  const onTranscriptRef = useRef(onTranscript);
  const onAutoSubmitRef = useRef(onAutoSubmit);
  const onErrorRef = useRef(onError);

  useEffect(() => {
    currentTextRef.current = currentText;
    onTranscriptRef.current = onTranscript;
    onAutoSubmitRef.current = onAutoSubmit;
    onErrorRef.current = onError;
  }, [currentText, onTranscript, onAutoSubmit, onError]);

  const clearSilenceTimer = () => {
    if (silenceTimerRef.current !== null) {
      clearTimeout(silenceTimerRef.current);
      silenceTimerRef.current = null;
    }
  };

  useEffect(() => {
    return () => {
      clearSilenceTimer();
      if (recognitionRef.current) {
        try {
          recognitionRef.current.onend = null;
          recognitionRef.current.stop();
        } catch {
          // Ignore stop errors during unmount
        }
        recognitionRef.current = null;
      }
    };
  }, []);

  const stopRecording = (shouldAutoSubmit: boolean) => {
    clearSilenceTimer();
    const rec = recognitionRef.current;
    recognitionRef.current = null;
    if (rec) {
      try {
        rec.onend = null;
        rec.stop();
      } catch {
        // Ignore stop errors
      }
    }
    setListening(false);
    if (shouldAutoSubmit && hasSpokenRef.current) {
      const finalText = latestCombinedRef.current.trim();
      if (finalText) {
        onAutoSubmitRef.current?.(finalText);
      }
    }
  };

  const resetSilenceTimer = () => {
    clearSilenceTimer();
    silenceTimerRef.current = setTimeout(() => {
      stopRecording(true);
    }, autoStopSeconds * 1000);
  };

  const handleToggle = () => {
    if (disabled) return;
    if (listening) {
      stopRecording(false);
      return;
    }

    if (typeof window === "undefined") return;
    const win = window as WindowWithSpeech;
    const SpeechRec = win.SpeechRecognition || win.webkitSpeechRecognition;
    if (!SpeechRec) {
      onErrorRef.current?.(
        "Voice typing is not supported in this browser. Please use Google Chrome or Microsoft Edge."
      );
      return;
    }

    onStartListening?.();
    baseTextRef.current = currentTextRef.current.trim();
    latestCombinedRef.current = baseTextRef.current;
    lastSpokenRef.current = "";
    hasSpokenRef.current = false;

    try {
      const rec = new SpeechRec();
      rec.continuous = true;
      rec.interimResults = true;
      rec.lang = navigator.language || "en-US";

      rec.onresult = (event) => {
        let spoken = "";
        for (let i = 0; i < event.results.length; i++) {
          const piece = event.results[i]?.[0]?.transcript || "";
          if (piece) {
            spoken +=
              (spoken && !spoken.endsWith(" ") && !piece.startsWith(" ") ? " " : "") +
              piece;
          }
        }
        const cleanedSpoken = spoken.trim();
        const base = baseTextRef.current;
        const combined = base
          ? cleanedSpoken
            ? `${base} ${cleanedSpoken}`
            : base
          : cleanedSpoken;
        latestCombinedRef.current = combined;
        onTranscriptRef.current(combined);

        if (cleanedSpoken && cleanedSpoken !== lastSpokenRef.current) {
          lastSpokenRef.current = cleanedSpoken;
          hasSpokenRef.current = true;
          resetSilenceTimer();
        }
      };

      rec.onerror = (event) => {
        clearSilenceTimer();
        setListening(false);
        recognitionRef.current = null;
        if (event.error === "not-allowed" || event.error === "service-not-allowed") {
          onErrorRef.current?.(
            "Microphone permission denied. Please allow microphone access in your browser settings."
          );
        } else if (event.error === "audio-capture") {
          onErrorRef.current?.(
            "No working microphone was detected on this device."
          );
        } else if (event.error !== "aborted" && event.error !== "no-speech") {
          onErrorRef.current?.(`Voice input error (${event.error}). Please try again.`);
        }
      };

      rec.onend = () => {
        clearSilenceTimer();
        setListening(false);
        recognitionRef.current = null;
      };

      recognitionRef.current = rec;
      rec.start();
      setListening(true);
      resetSilenceTimer();
    } catch {
      clearSilenceTimer();
      setListening(false);
      recognitionRef.current = null;
      onErrorRef.current?.("Unable to start microphone voice input. Please try again.");
    }
  };

  if (resolvedVariant === "icon") {
    return (
      <button
        type="button"
        onClick={handleToggle}
        disabled={disabled}
        title={
          listening
            ? `Listening (Auto-Sends After ${autoStopSeconds}s Silence — Click To Stop)`
            : `Speak To Assistant (Auto-Sends After ${autoStopSeconds}s Silence)`
        }
        aria-label={listening ? "Stop Microphone" : "Speak To Assistant"}
        className={`px-2.5 py-1.5 rounded-md border flex items-center justify-center gap-1 transition-colors shrink-0 ${
          listening
            ? "bg-[#FFF1F2] border-[#FDA4AF] text-[#BE123C]"
            : "bg-white hover:bg-[#EFF6FF] border-[#CBD5E1] hover:border-[#93C5FD] text-[#2563EB]"
        }`}
      >
        {listening ? (
          <>
            <span className="w-1.5 h-1.5 rounded-full bg-[#E11D48] animate-pulse" />
            <MicOff className="w-3.5 h-3.5" />
          </>
        ) : (
          <Mic className="w-3.5 h-3.5" />
        )}
      </button>
    );
  }

  if (resolvedVariant === "compact") {
    return (
      <button
        type="button"
        onClick={handleToggle}
        disabled={disabled}
        title={
          listening
            ? `Listening (Auto-Analyzes After ${autoStopSeconds}s Silence — Click To Stop)`
            : `Speak Question (Auto-Analyzes After ${autoStopSeconds}s Silence)`
        }
        aria-label={listening ? "Stop Microphone" : "Start Microphone"}
        className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-mono border transition-colors ${
          listening
            ? "bg-[#FFF1F2] border-[#FDA4AF] text-[#BE123C]"
            : "bg-white hover:bg-[#EFF6FF] border-[#E2E8F0] hover:border-[#93C5FD] text-[#1D4ED8]"
        }`}
      >
        {listening ? (
          <>
            <span className="w-1.5 h-1.5 rounded-full bg-[#E11D48] animate-pulse" />
            <MicOff className="w-3 h-3" />
            <span>Stop</span>
          </>
        ) : (
          <>
            <Mic className="w-3 h-3" />
            <span>Mic</span>
          </>
        )}
      </button>
    );
  }

  return (
    <button
      type="button"
      onClick={handleToggle}
      disabled={disabled}
      title={
        listening
          ? `Listening (Auto-Submits After ${autoStopSeconds}s Silence — Click To Stop)`
          : `Speak Question Using Microphone (Auto-Submits After ${autoStopSeconds}s Silence)`
      }
      className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium border transition-colors ${
        listening
          ? "bg-[#FFF1F2] border-[#FDA4AF] text-[#BE123C] shadow-2xs"
          : "bg-white hover:bg-[#EFF6FF] border-[#CBD5E1] hover:border-[#93C5FD] text-[#0F172A] hover:text-[#1D4ED8]"
      }`}
    >
      {listening ? (
        <>
          <span className="w-2 h-2 rounded-full bg-[#E11D48] animate-pulse" />
          <MicOff className="w-3.5 h-3.5" />
          <span>Listening... (Auto-Stop 5s)</span>
        </>
      ) : (
        <>
          <Mic className="w-3.5 h-3.5 text-[#2563EB]" />
          <span>Speak Question</span>
        </>
      )}
    </button>
  );
}
