"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  History,
  ArrowLeft,
  ArrowRight,
  Bookmark,
  Trash2,
  Clock,
  FileWarning,
  CheckCircle2,
} from "lucide-react";
import {
  MemoryWorkEntry,
  UploadDraft,
  listMemoryEntries,
  loadUploadDraft,
  markMemoryEntrySaved,
  deleteMemoryEntry,
  clearAllMemoryEntries,
  clearUploadDraft,
} from "@/lib/memoryStorage";
import { saveSolution, solveGeometry } from "@/lib/api";

function formatTopicTitle(topic: string): string {
  const map: Record<string, string> = {
    intro: "Geometrical Constructions",
    scales: "Engineering Scales",
    conics: "Conic Sections",
    curves: "Engineering Curves",
    points: "Projection Of Points",
    lines: "Projection Of Straight Lines",
    planes: "Projection Of Planes",
    solids: "Projection Of Solids",
    sections: "Section Of Solids",
    development: "Development Of Surfaces",
    isometric_orthographic: "Isometric & Orthographic",
    oblique_auxiliary: "Oblique & Auxiliary Projections",
    intersections: "Intersections Of Solids",
    mechanisms_gears: "Cams, Gears & Loci",
  };
  return map[topic] || topic;
}

function formatReadableParams(params: Record<string, unknown>): { label: string; value: string }[] {
  const hiddenKeys = new Set(["resting_on"]);
  return Object.entries(params)
    .filter(([k, v]) => !hiddenKeys.has(k) && v !== undefined && v !== null && v !== "")
    .slice(0, 5)
    .map(([k, v]) => {
      const label = k
        .split("_")
        .map((w) =>
          ["hp", "vp", "rf"].includes(w.toLowerCase())
            ? w.toUpperCase()
            : w.charAt(0).toUpperCase() + w.slice(1)
        )
        .join(" ");
      const value =
        typeof v === "string"
          ? v
              .split("_")
              .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
              .join(" ")
          : String(v);
      return { label, value };
    });
}

function formatRelativeTime(iso: string): string {
  try {
    const dt = new Date(iso);
    return dt.toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return iso;
  }
}

export default function MemoryPage() {
  const router = useRouter();
  const [entries, setEntries] = useState<MemoryWorkEntry[]>([]);
  const [uploadDraft, setUploadDraft] = useState<UploadDraft | null>(null);
  const [savingId, setSavingId] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const reloadMemory = () => {
    setEntries(listMemoryEntries());
    setUploadDraft(loadUploadDraft());
  };

  useEffect(() => {
    const onFocus = () => reloadMemory();
    queueMicrotask(reloadMemory);
    window.addEventListener("focus", onFocus);
    return () => window.removeEventListener("focus", onFocus);
  }, []);

  const handleBack = () => {
    if (typeof window !== "undefined" && window.history.length > 1) {
      router.back();
    } else {
      router.push("/");
    }
  };

  const handleSaveEntryToLibrary = async (entry: MemoryWorkEntry) => {
    setSavingId(entry.id);
    setStatusMsg(null);
    try {
      const sol = await solveGeometry(
        entry.topic,
        entry.parameters,
        entry.questionText || undefined
      );
      await saveSolution({
        title: entry.title || sol.title,
        topic: entry.topic,
        question_text: entry.questionText || sol.explanation.given,
        parameters: entry.parameters,
        solution_data: sol,
      });
      markMemoryEntrySaved(entry.id);
      reloadMemory();
      setStatusMsg(`Saved "${entry.title}" To Saved Library.`);
    } catch (err: unknown) {
      setStatusMsg(err instanceof Error ? err.message : "Failed To Save Drawing.");
    } finally {
      setSavingId(null);
    }
  };

  const handleDiscardEntry = (id: string) => {
    deleteMemoryEntry(id);
    reloadMemory();
  };

  const handleClearAll = () => {
    if (
      typeof window !== "undefined" &&
      !window.confirm("Clear All Automatically Saved Work From Browser Memory?")
    ) {
      return;
    }
    clearAllMemoryEntries();
    reloadMemory();
  };

  const unsavedEntries = entries.filter((e) => !e.savedToLibrary);
  const savedEntries = entries.filter((e) => e.savedToLibrary);

  return (
    <div className="flex-1 bg-white py-6 sm:py-8 px-3 sm:px-6">
      <div className="max-w-6xl mx-auto space-y-5 sm:space-y-6">
        {/* Header with Back Button */}
        <div className="border-b border-[#E2E8F0] pb-4 sm:pb-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="space-y-1.5 min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={handleBack}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-white hover:bg-[#EFF6FF] border border-[#CBD5E1] hover:border-[#93C5FD] text-xs font-medium text-[#0F172A] hover:text-[#1D4ED8] transition-colors"
              >
                <ArrowLeft className="w-3.5 h-3.5" />
                <span>Back</span>
              </button>
              <span className="text-[11px] font-mono tracking-[0.14em] text-[#2563EB]">
                Automatic Session Recovery
              </span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-bold text-[#0F172A] flex items-center gap-2.5 font-display">
              <History className="w-6 h-6 text-[#2563EB]" />
              Memory &amp; Unsaved Work
            </h1>
            <p className="text-sm text-[#475569]">
              Everything you draft is saved automatically in browser memory. If you close the tab and reopen it, your unsaved drawings and sessions stay preserved here.
            </p>
          </div>

          {(entries.length > 0 || uploadDraft) && (
            <button
              type="button"
              onClick={handleClearAll}
              className="self-start sm:self-center inline-flex items-center gap-1.5 px-3.5 py-2 rounded-md bg-[#FFF1F2] hover:bg-[#FFE4E6] border border-[#FECDD3] text-xs font-medium text-[#BE123C] transition-colors"
            >
              <Trash2 className="w-3.5 h-3.5" />
              <span>Clear Memory</span>
            </button>
          )}
        </div>

        {statusMsg && (
          <div className="p-3.5 rounded-lg bg-[#EFF6FF] border border-[#BFDBFE] text-xs font-medium text-[#1D4ED8]">
            {statusMsg}
          </div>
        )}

        {/* Dedicated Unsaved Work Window */}
        <section className="rounded-xl border border-[#FDE68A] bg-[#FFFBEB]/45 overflow-hidden">
          <div className="px-4 sm:px-5 py-3 border-b border-[#FDE68A] bg-[#FFFBEB] flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <FileWarning className="w-4 h-4 text-[#D97706] shrink-0" />
              <h2 className="text-sm font-bold text-[#92400E] font-display">
                Unsaved Work Window
              </h2>
            </div>
            <span className="text-[11px] font-mono font-semibold px-2.5 py-0.5 rounded-full bg-white border border-[#FCD34D] text-[#B45309] shrink-0">
              {unsavedEntries.length + (uploadDraft?.text.trim() ? 1 : 0)} Active Drafts
            </span>
          </div>

          <div className="p-3.5 sm:p-5 space-y-4">
            {/* Unsubmitted Upload Question Draft */}
            {uploadDraft && uploadDraft.text.trim() && (
              <div className="p-3.5 sm:p-4 rounded-lg bg-white border border-[#FCD34D] flex flex-col sm:flex-row sm:items-center justify-between gap-3 sm:gap-4 shadow-2xs">
                <div className="space-y-1.5 min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-[#FFFBEB] border border-[#FDE68A] text-[#B45309]">
                      Unsaved Question Draft
                    </span>
                    <span className="text-[11px] font-mono text-[#64748B] flex items-center gap-1">
                      <Clock className="w-3 h-3" />
                      {formatRelativeTime(uploadDraft.updatedAt)}
                    </span>
                  </div>
                  <p className="text-xs sm:text-sm text-[#0F172A] leading-relaxed break-words">
                    {uploadDraft.text}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2 shrink-0">
                  <Link
                    href={`/upload?q=${encodeURIComponent(uploadDraft.text)}`}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-md bg-[#2563EB] hover:bg-[#1D4ED8] text-white text-xs font-medium transition-colors"
                  >
                    <span>Continue Question</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                  <button
                    type="button"
                    onClick={() => {
                      clearUploadDraft();
                      reloadMemory();
                    }}
                    className="p-2 rounded-md bg-white hover:bg-[#FFF1F2] border border-[#E2E8F0] text-[#64748B] hover:text-[#BE123C] transition-colors"
                    title="Discard Draft"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            )}

            {unsavedEntries.length === 0 && !uploadDraft?.text.trim() ? (
              <div className="p-8 rounded-lg bg-white border border-[#E2E8F0] text-center space-y-3">
                <p className="text-sm text-[#475569]">
                  No unsaved work right now. Any drawing you start in the Studio is captured here automatically.
                </p>
                <Link
                  href="/upload"
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-md bg-[#2563EB] hover:bg-[#1D4ED8] text-white text-xs font-medium transition-colors"
                >
                  <span>Start New Drawing</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            ) : (
              <div className="grid sm:grid-cols-2 gap-4">
                {unsavedEntries.map((entry) => {
                  const readable = formatReadableParams(entry.parameters);
                  return (
                    <div
                      key={entry.id}
                      className="p-4 rounded-lg bg-white border border-[#E2E8F0] hover:border-[#93C5FD] transition-colors flex flex-col justify-between gap-4 shadow-2xs"
                    >
                      <div className="space-y-2.5">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-[10px] font-mono px-2.5 py-0.5 rounded bg-[#EFF6FF] border border-[#BFDBFE] text-[#1D4ED8]">
                            {formatTopicTitle(entry.topic)}
                          </span>
                          <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-[#FFFBEB] border border-[#FDE68A] text-[#B45309]">
                            Unsaved Work
                          </span>
                        </div>

                        <h3 className="text-sm font-semibold text-[#0F172A]">
                          {entry.title}
                        </h3>

                        {entry.questionText && (
                          <p className="text-xs text-[#475569] line-clamp-2 leading-relaxed">
                            {entry.questionText}
                          </p>
                        )}

                        {readable.length > 0 && (
                          <div className="flex flex-wrap gap-1.5 pt-0.5">
                            {readable.map((r) => (
                              <span
                                key={r.label}
                                className="text-[10px] px-2 py-0.5 rounded bg-[#F8FAFC] border border-[#E2E8F0] text-[#334155]"
                              >
                                {r.label}: <strong className="text-[#0F172A]">{r.value}</strong>
                              </span>
                            ))}
                          </div>
                        )}

                        <div className="text-[11px] font-mono text-[#64748B] flex items-center gap-3 pt-1">
                          <span className="flex items-center gap-1">
                            <Clock className="w-3 h-3" />
                            {formatRelativeTime(entry.updatedAt)}
                          </span>
                          <span>Step {entry.currentStep}</span>
                          {entry.chatMessages.length > 0 && (
                            <span>{entry.chatMessages.length} Notes</span>
                          )}
                        </div>
                      </div>

                      <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-[#F1F5F9]">
                        <Link
                          href={`/studio?memoryId=${encodeURIComponent(entry.id)}`}
                          className="flex-1 min-w-[120px] inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-md bg-[#2563EB] hover:bg-[#1D4ED8] text-white text-xs font-medium transition-colors"
                        >
                          <span>Resume Work</span>
                          <ArrowRight className="w-3.5 h-3.5" />
                        </Link>
                        <button
                          type="button"
                          disabled={savingId === entry.id}
                          onClick={() => handleSaveEntryToLibrary(entry)}
                          className="inline-flex items-center gap-1 px-3 py-2 rounded-md bg-[#ECFDF5] hover:bg-[#D1FAE5] border border-[#A7F3D0] text-[#047857] text-xs font-medium transition-colors"
                          title="Save To Saved Library"
                        >
                          <Bookmark className="w-3.5 h-3.5" />
                          <span>{savingId === entry.id ? "Saving..." : "Save"}</span>
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDiscardEntry(entry.id)}
                          className="p-2 rounded-md bg-white hover:bg-[#FFF1F2] border border-[#E2E8F0] text-[#64748B] hover:text-[#BE123C] transition-colors"
                          title="Remove From Memory"
                          aria-label="Remove From Memory"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </section>

        {/* Previously Saved Sessions */}
        {savedEntries.length > 0 && (
          <section className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] overflow-hidden">
            <div className="px-4 sm:px-5 py-3.5 border-b border-[#E2E8F0] bg-white flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-[#059669]" />
                <h2 className="text-sm font-bold text-[#0F172A] font-display">
                  Previously Saved In Memory
                </h2>
              </div>
              <span className="text-[11px] font-mono text-[#047857]">
                {savedEntries.length} Saved
              </span>
            </div>

            <div className="p-3.5 sm:p-5 grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {savedEntries.map((entry) => (
                <div
                  key={entry.id}
                  className="p-4 rounded-lg bg-white border border-[#E2E8F0] flex flex-col justify-between gap-3"
                >
                  <div className="space-y-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-[#EFF6FF] text-[#1D4ED8] border border-[#BFDBFE]">
                        {formatTopicTitle(entry.topic)}
                      </span>
                      <span className="text-[10px] font-mono text-[#64748B]">
                        {formatRelativeTime(entry.updatedAt)}
                      </span>
                    </div>
                    <h3 className="text-xs font-semibold text-[#0F172A]">
                      {entry.title}
                    </h3>
                    {entry.questionText && (
                      <p className="text-[11px] text-[#475569] line-clamp-2">
                        {entry.questionText}
                      </p>
                    )}
                  </div>

                  <div className="flex items-center gap-2 pt-2 border-t border-[#F1F5F9]">
                    <Link
                      href={`/studio?memoryId=${encodeURIComponent(entry.id)}`}
                      className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-md bg-white hover:bg-[#EFF6FF] border border-[#CBD5E1] text-xs font-medium text-[#0F172A] hover:text-[#1D4ED8] transition-colors"
                    >
                      <span>Reopen</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </Link>
                    <button
                      type="button"
                      onClick={() => handleDiscardEntry(entry.id)}
                      className="p-1.5 rounded-md hover:bg-[#FFF1F2] text-[#64748B] hover:text-[#BE123C] transition-colors"
                      title="Remove Entry"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}
      </div>
    </div>
  );
}
