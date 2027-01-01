"use client";

import React, { useState, useEffect, useRef, Suspense } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import {
  Upload,
  Camera,
  Sparkles,
  AlertTriangle,
  ArrowLeft,
  X,
} from "lucide-react";
import { interpretQuestion, ApiRequestError } from "@/lib/api";
import { StudioLoader } from "@/components/StudioLoader";
import { AutoResizeTextarea } from "@/components/AutoResizeTextarea";
import { VoiceInputButton } from "@/components/VoiceInputButton";
import {
  saveUploadDraft,
  loadUploadDraft,
  clearUploadDraft,
} from "@/lib/memoryStorage";

function UploadContent() {
  const sp = useSearchParams();
  const router = useRouter();
  const [text, setText] = useState(sp.get("q") || "");
  const [teacherMethod, setTeacherMethod] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const draftHydratedRef = useRef(false);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    return () => {
      abortRef.current?.abort("unmount");
    };
  }, []);

  useEffect(() => {
    const initialQ = sp.get("q");
    queueMicrotask(() => {
      if (initialQ !== null) {
        setText(initialQ);
      } else if (!draftHydratedRef.current) {
        const savedDraft = loadUploadDraft();
        if (savedDraft) {
          if (savedDraft.text) setText(savedDraft.text);
          if (savedDraft.teacherMethod) setTeacherMethod(savedDraft.teacherMethod);
        }
      }
      draftHydratedRef.current = true;
    });
  }, [sp]);

  useEffect(() => {
    if (!draftHydratedRef.current) return;
    saveUploadDraft(text, teacherMethod);
  }, [text, teacherMethod]);

  const handleBack = () => {
    if (typeof window !== "undefined" && window.history.length > 1) {
      router.back();
    } else {
      router.push("/");
    }
  };

  const runAnalyze = async (questionInput: string) => {
    if (!questionInput.trim() && !file) {
      setError("Please upload an image or PDF, or type an Engineering Drawing question.");
      return;
    }

    abortRef.current?.abort("superseded");
    const ac = new AbortController();
    abortRef.current = ac;
    setLoading(true);
    setError(null);
    try {
      const res = await interpretQuestion(questionInput, file, teacherMethod, ac.signal);
      if (abortRef.current !== ac || ac.signal.aborted) return;
      if (!res.topic || (res.clarification_needed && res.clarification_question)) {
        setError(
          res.clarification_question ||
            "Could not identify the Engineering Drawing question. Please clarify the problem statement or upload a clearer image."
        );
        return;
      }

      const preservedOriginal = questionInput.trim() || res.extracted_text;
      clearUploadDraft();
      const missingParam =
        res.missing_fields && res.missing_fields.length > 0
          ? `&missing=${encodeURIComponent(JSON.stringify(res.missing_fields))}`
          : "";
      router.push(
        `/studio?topic=${encodeURIComponent(res.topic)}&params=${encodeURIComponent(
          JSON.stringify(res.parameters)
        )}&q=${encodeURIComponent(preservedOriginal)}${missingParam}&view=2d`
      );
    } catch (err: unknown) {
      if (err instanceof ApiRequestError && err.category === "cancelled") return;
      if (abortRef.current !== ac) return;
      setError(err instanceof Error ? err.message : "Failed to analyze question.");
    } finally {
      if (abortRef.current === ac) {
        setLoading(false);
      }
    }
  };

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    await runAnalyze(text);
  };

  return (
    <div className="flex-1 bg-white py-6 sm:py-10 px-3 sm:px-6">
      <div className="max-w-3xl mx-auto space-y-5 sm:space-y-6">
        <div className="border-b border-[#E2E8F0] pb-4 sm:pb-5 space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={handleBack}
              className="inline-flex items-center gap-1.5 px-3 py-2 sm:py-1.5 rounded-md bg-white hover:bg-[#EFF6FF] border border-[#CBD5E1] hover:border-[#93C5FD] text-xs font-medium text-[#0F172A] hover:text-[#1D4ED8] transition-colors shrink-0"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Back</span>
            </button>
            <div className="text-[11px] font-mono tracking-[0.12em] text-[#2563EB]">
              Question Input &amp; Analysis
            </div>
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-[#0F172A] font-display">
            Analyze &amp; Draft Engineering Question
          </h1>
          <p className="text-sm text-[#475569]">
            Upload an Engineering Drawing question image or type the problem statement below to generate the construction directly inside the studio.
          </p>
        </div>

        <form
          onSubmit={handleAnalyze}
          className="studio-card p-4 sm:p-6 rounded-lg bg-[#F8FAFC] space-y-4 sm:space-y-5"
        >
          {/* Upload Image / PDF or Capture Photo */}
          <div className="grid sm:grid-cols-2 gap-3">
            <label className="flex flex-col items-center justify-center border-2 border-dashed border-[#CBD5E1] hover:border-[#2563EB] rounded-lg p-4 sm:p-6 cursor-pointer bg-white transition-colors">
              <span className="w-10 h-10 rounded-full bg-[#EFF6FF] text-[#2563EB] flex items-center justify-center mb-2">
                <Upload className="w-5 h-5" />
              </span>
              <span className="text-xs text-[#0F172A] font-medium text-center break-all">
                {file ? file.name : "Upload Question Image Or PDF"}
              </span>
              <span className="text-[11px] text-[#64748B] mt-0.5">
                .jpg, .jpeg, .png, .webp, .pdf
              </span>
              <input
                type="file"
                accept=".jpg,.jpeg,.png,.webp,.pdf"
                className="hidden"
                onChange={(e) => {
                  setFile(e.target.files?.[0] || null);
                  setError(null);
                }}
              />
            </label>

            <label className="flex flex-col items-center justify-center border-2 border-dashed border-[#CBD5E1] hover:border-[#059669] rounded-lg p-4 sm:p-6 cursor-pointer bg-white transition-colors">
              <span className="w-10 h-10 rounded-full bg-[#ECFDF5] text-[#059669] flex items-center justify-center mb-2">
                <Camera className="w-5 h-5" />
              </span>
              <span className="text-xs text-[#0F172A] font-medium text-center">
                Capture Via Camera
              </span>
              <span className="text-[11px] text-[#64748B] mt-0.5">
                Photograph Textbook Or Exam Problem
              </span>
              <input
                type="file"
                accept="image/*"
                capture="environment"
                className="hidden"
                onChange={(e) => {
                  setFile(e.target.files?.[0] || null);
                  setError(null);
                }}
              />
            </label>
          </div>

          {file && (
            <div className="flex items-center justify-between px-3 py-2 rounded-md bg-[#EFF6FF] border border-[#BFDBFE] text-xs text-[#1D4ED8]">
              <span className="truncate font-mono">Selected File: {file.name}</span>
              <button
                type="button"
                onClick={() => setFile(null)}
                className="p-1 rounded hover:bg-[#DBEAFE] text-[#1D4ED8]"
                aria-label="Remove Selected File"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          )}

          {/* Manual Question Input */}
          <div>
            <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
              <label className="text-xs font-mono tracking-wider text-[#475569]">
                Type, Paste Or Speak Question
              </label>
              <VoiceInputButton
                currentText={text}
                disabled={loading}
                onTranscript={(combined) => {
                  setText(combined);
                  setError(null);
                }}
                onAutoSubmit={(spokenText) => runAnalyze(spokenText)}
                onError={(msg) => setError(msg)}
              />
            </div>
            <AutoResizeTextarea
              minHeightPx={116}
              value={text}
              onChange={(e) => {
                setText(e.target.value);
                setError(null);
              }}
              placeholder="Example: A pentagonal prism having a base side of 30 mm and an axis length of 60 mm is resting on HP on one of its rectangular faces, with its axis parallel to HP and VP."
              className="w-full rounded-md bg-white border border-[#CBD5E1] px-3.5 py-2.5 text-sm text-[#0F172A] focus:outline-none focus:border-[#2563EB]"
            />
          </div>

          <div>
            <label className="text-xs font-mono tracking-wider text-[#475569] block mb-1.5">
              Method / Labeling Notes (Optional)
            </label>
            <input
              type="text"
              value={teacherMethod}
              onChange={(e) => setTeacherMethod(e.target.value)}
              placeholder="e.g., First-angle projection, name base corners 1,2,3,4,5 and top corners a,b,c,d,e"
              className="w-full rounded-md bg-white border border-[#CBD5E1] px-3.5 py-2 text-xs text-[#0F172A] focus:outline-none focus:border-[#2563EB]"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 rounded-md bg-[#2563EB] hover:bg-[#1D4ED8] disabled:opacity-60 text-white text-sm font-semibold flex items-center justify-center gap-2 transition-colors shadow-xs"
          >
            <Sparkles className="w-4 h-4" />
            <span>
              {loading ? "Analyzing & Generating 2D Drawing..." : "Analyze Question"}
            </span>
          </button>
        </form>

        {error && (
          <div
            role="alert"
            className="p-4 rounded-lg bg-[#FFF1F2] border border-[#FECDD3] text-[#BE123C] text-sm flex items-start justify-between gap-3"
          >
            <div className="flex items-start gap-2.5 min-w-0">
              <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
              <span className="whitespace-pre-line font-medium leading-relaxed">{error}</span>
            </div>
            <button
              type="button"
              disabled={loading}
              onClick={() => void runAnalyze(text)}
              className="px-3 py-1.5 rounded-md bg-white hover:bg-[#FFE4E6] border border-[#FDA4AF] text-[#9F1239] text-xs font-semibold shrink-0 transition-colors"
            >
              Retry
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

export default function UploadPage() {
  return (
    <Suspense
      fallback={<StudioLoader fullScreen label="Loading Question Interface..." />}
    >
      <UploadContent />
    </Suspense>
  );
}
