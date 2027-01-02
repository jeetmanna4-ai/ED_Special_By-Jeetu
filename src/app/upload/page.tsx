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
  Crop,
  FileText,
  Image as ImageIcon,
} from "lucide-react";
import {
  interpretQuestionBatch,
  ApiRequestError,
} from "@/lib/api";
import {
  buildQuestionQueueFromBatch,
  saveQuestionQueueSession,
} from "@/lib/questionQueue";
import { StudioLoader } from "@/components/StudioLoader";
import { AutoResizeTextarea } from "@/components/AutoResizeTextarea";
import { VoiceInputButton } from "@/components/VoiceInputButton";
import { CameraCaptureCropModal } from "@/components/CameraCaptureCropModal";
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
  const [files, setFiles] = useState<File[]>([]);
  const [cropPreviewUrl, setCropPreviewUrl] = useState<string | null>(null);
  const [cameraModalOpen, setCameraModalOpen] = useState(false);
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

  const runAnalyze = async (
    questionInput: string,
    overrideFiles?: File[]
  ) => {
    const activeFiles = overrideFiles ?? files;
    if (!questionInput.trim() && activeFiles.length === 0) {
      setError(
        "Please upload one or more images or a PDF, capture a photo, or paste one or more Engineering Drawing questions."
      );
      return;
    }

    abortRef.current?.abort("superseded");
    const ac = new AbortController();
    abortRef.current = ac;
    setLoading(true);
    setError(null);
    try {
      const batch = await interpretQuestionBatch(
        questionInput,
        activeFiles,
        teacherMethod,
        ac.signal
      );
      if (abortRef.current !== ac || ac.signal.aborted) return;

      if (!batch.items || batch.items.length === 0) {
        setError(
          "Could not identify an Engineering Drawing question. Please clarify the problem statement or crop closer to the question."
        );
        return;
      }

      const first = batch.items[0];
      if (
        batch.total_questions === 1 &&
        (!first.interpretation.topic ||
          (first.interpretation.clarification_needed &&
            first.interpretation.clarification_question))
      ) {
        setError(
          first.interpretation.clarification_question ||
            "Could not identify the Engineering Drawing question. Please clarify the problem statement or upload a clearer image."
        );
        return;
      }

      const queueSession = buildQuestionQueueFromBatch(batch);
      saveQuestionQueueSession(queueSession);
      clearUploadDraft();

      router.push(`/studio?queueId=${encodeURIComponent(queueSession.queueId)}&view=split`);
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

  const handleFilesSelected = (incoming: FileList | null) => {
    if (!incoming || incoming.length === 0) return;
    const picked = Array.from(incoming).slice(0, 15);
    setCropPreviewUrl(null);
    setFiles((prev) => [...prev, ...picked].slice(0, 15));
    setError(null);
  };

  const removeFileAt = (index: number) => {
    setFiles((prev) => prev.filter((_, idx) => idx !== index));
    if (files.length <= 1) setCropPreviewUrl(null);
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
              Unified Multi-Question Input &amp; Analysis
            </div>
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-[#0F172A] font-display">
            Analyze &amp; Draft Engineering Questions
          </h1>
          <p className="text-sm text-[#475569]">
            Upload single or multiple question images, upload a multi-question PDF, capture &amp; crop via camera, or paste multiple questions to generate complete 2D and 3D constructions with Next / Previous question navigation.
          </p>
        </div>

        <form
          onSubmit={handleAnalyze}
          className="studio-card p-4 sm:p-6 rounded-lg bg-[#F8FAFC] space-y-4 sm:space-y-5"
        >
          {/* Upload Multiple Images / PDF or Launch High Camera + Cropper */}
          <div className="grid sm:grid-cols-2 gap-3">
            <label className="flex flex-col items-center justify-center border-2 border-dashed border-[#CBD5E1] hover:border-[#2563EB] rounded-lg p-4 sm:p-6 cursor-pointer bg-white transition-colors">
              <span className="w-10 h-10 rounded-full bg-[#EFF6FF] text-[#2563EB] flex items-center justify-center mb-2">
                <Upload className="w-5 h-5" />
              </span>
              <span className="text-xs text-[#0F172A] font-medium text-center break-all">
                {files.length > 0
                  ? `${files.length} File${files.length > 1 ? "s" : ""} Ready — Add More`
                  : "Upload Question Image(s) Or PDF"}
              </span>
              <span className="text-[11px] text-[#64748B] mt-0.5 text-center">
                Multiple images or multi-page PDF (.jpg, .png, .webp, .pdf)
              </span>
              <input
                type="file"
                accept=".jpg,.jpeg,.png,.webp,.pdf"
                multiple
                className="hidden"
                onChange={(e) => {
                  handleFilesSelected(e.target.files);
                  e.target.value = "";
                }}
              />
            </label>

            <button
              type="button"
              onClick={() => {
                setError(null);
                setCameraModalOpen(true);
              }}
              className="flex flex-col items-center justify-center border-2 border-dashed border-[#CBD5E1] hover:border-[#059669] rounded-lg p-4 sm:p-6 cursor-pointer bg-white transition-colors text-center"
            >
              <span className="w-10 h-10 rounded-full bg-[#ECFDF5] text-[#059669] flex items-center justify-center mb-2">
                <Camera className="w-5 h-5" />
              </span>
              <span className="text-xs text-[#0F172A] font-semibold">
                CAPTURE HIGH CAMERA
              </span>
              <span className="text-[11px] text-[#64748B] mt-0.5 inline-flex items-center gap-1">
                <Crop className="w-3 h-3 text-[#059669]" />
                <span>Photograph, Rotate, Zoom &amp; Crop Question</span>
              </span>
            </button>
          </div>

          {files.length > 0 && (
            <div className="space-y-2">
              {cropPreviewUrl && (
                <div className="p-2.5 rounded-md bg-[#ECFDF5] border border-[#A7F3D0] flex items-center gap-3">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={cropPreviewUrl}
                    alt="Cropped Question Preview"
                    className="w-16 h-12 object-contain rounded border border-[#6EE7B7] bg-white shrink-0"
                  />
                  <div className="text-xs text-[#065F46] min-w-0">
                    <div className="font-semibold">Cropped Camera Selection Ready</div>
                    <div className="text-[11px] truncate">Only the selected question area will be processed.</div>
                  </div>
                </div>
              )}
              <div className="flex flex-wrap gap-2">
                {files.map((f, idx) => {
                  const isPdf = f.type === "application/pdf" || f.name.toLowerCase().endsWith(".pdf");
                  return (
                    <div
                      key={`${f.name}_${idx}`}
                      className="flex items-center gap-2 px-3 py-1.5 rounded-md bg-[#EFF6FF] border border-[#BFDBFE] text-xs text-[#1D4ED8] max-w-full"
                    >
                      {isPdf ? (
                        <FileText className="w-3.5 h-3.5 shrink-0" />
                      ) : (
                        <ImageIcon className="w-3.5 h-3.5 shrink-0" />
                      )}
                      <span className="truncate font-mono max-w-[200px] sm:max-w-[260px]">
                        {f.name}
                      </span>
                      <button
                        type="button"
                        onClick={() => removeFileAt(idx)}
                        className="p-0.5 rounded hover:bg-[#DBEAFE] text-[#1D4ED8]"
                        aria-label={`Remove ${f.name}`}
                      >
                        <X className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Manual / Multi-Question Input */}
          <div>
            <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
              <label className="text-xs font-mono tracking-wider text-[#475569]">
                Type, Paste One Or Multiple Questions, Or Speak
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
              minHeightPx={124}
              value={text}
              onChange={(e) => {
                setText(e.target.value);
                setError(null);
              }}
              placeholder={
                "Example (Single or Multiple Questions):\nQuestion 1: Draw an ellipse using the concentric circle method.\nQuestion 2: Construct a cycloid for one complete revolution.\nQuestion 3: Draw an involute of a circle."
              }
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
              placeholder="e.g., First-angle projection, concentric circle method, tangent and normal"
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
              {loading
                ? "Detecting Questions & Generating 2D + 3D..."
                : "ANALYZE & GENERATE 2D + 3D"}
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

      <CameraCaptureCropModal
        open={cameraModalOpen}
        onClose={() => setCameraModalOpen(false)}
        onConfirmCrop={({ file: croppedFile, previewUrl }) => {
          setCameraModalOpen(false);
          setFiles([croppedFile]);
          setCropPreviewUrl(previewUrl);
          void runAnalyze("", [croppedFile]);
        }}
      />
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
