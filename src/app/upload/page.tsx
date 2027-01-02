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
  BookOpen,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  Search,
  CheckCircle2,
} from "lucide-react";
import {
  interpretQuestion,
  ApiRequestError,
  fetchPlaylistInventory,
  contributeVideoStudyNotes,
} from "@/lib/api";
import type { PlaylistVideoItem } from "@/types/geometry";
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
  const [showPlaylistExplorer, setShowPlaylistExplorer] = useState(false);
  const [playlistLoading, setPlaylistLoading] = useState(false);
  const [playlistError, setPlaylistError] = useState<string | null>(null);
  const [playlistData, setPlaylistData] = useState<{
    total_videos: number;
    filtered_count: number;
    status_breakdown: Record<string, number>;
    access_honesty_policy: string;
    videos: PlaylistVideoItem[];
  } | null>(null);
  const [plSearch, setPlSearch] = useState("");
  const [plTopic, setPlTopic] = useState("all");
  const [plStatus, setPlStatus] = useState("all");
  const [selectedVideo, setSelectedVideo] = useState<PlaylistVideoItem | null>(null);
  const [contribTranscript, setContribTranscript] = useState("");
  const [contribNotes, setContribNotes] = useState("");
  const [contribArtifact, setContribArtifact] = useState("");
  const [contribVisual, setContribVisual] = useState(false);
  const [contribStatusMsg, setContribStatusMsg] = useState<string | null>(null);

  const loadPlaylist = async (searchVal = plSearch, topicVal = plTopic, statusVal = plStatus) => {
    setPlaylistLoading(true);
    setPlaylistError(null);
    try {
      const res = await fetchPlaylistInventory({
        search: searchVal,
        topic: topicVal,
        status: statusVal,
        limit: 25,
      });
      setPlaylistData(res);
    } catch (err) {
      setPlaylistError(err instanceof Error ? err.message : "Could not load playlist catalog.");
    } finally {
      setPlaylistLoading(false);
    }
  };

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

        {/* Tikle's Academy 872-Video Playlist & Study Reference Explorer */}
        <div className="rounded-lg border border-[#E2E8F0] bg-[#FFFFFF] shadow-2xs overflow-hidden">
          <button
            type="button"
            onClick={() => {
              const next = !showPlaylistExplorer;
              setShowPlaylistExplorer(next);
              if (next && !playlistData && !playlistLoading) {
                void loadPlaylist();
              }
            }}
            className="w-full px-5 py-3.5 flex items-center justify-between text-left hover:bg-[#F8FAFC] transition-colors"
          >
            <div className="flex items-center gap-2.5">
              <BookOpen className="w-4 h-4 text-[#2563EB]" />
              <div>
                <div className="text-sm font-semibold text-[#0F172A]">
                  Tikle&apos;s Academy Playlist Knowledge Inventory (872 Videos)
                </div>
                <div className="text-[11px] text-[#64748B]">
                  Browse honest caption/visual study status per video or submit transcripts &amp; screenshot notes
                </div>
              </div>
            </div>
            {showPlaylistExplorer ? (
              <ChevronUp className="w-4 h-4 text-[#64748B]" />
            ) : (
              <ChevronDown className="w-4 h-4 text-[#64748B]" />
            )}
          </button>

          {showPlaylistExplorer && (
            <div className="p-5 pt-2 border-t border-[#E2E8F0] space-y-4">
              {playlistData && (
                <div className="p-3 rounded-md bg-[#F8FAFC] border border-[#E2E8F0] text-[11px] text-[#334155] space-y-1.5">
                  <div className="flex flex-wrap gap-2 items-center">
                    <span className="font-mono font-semibold text-[#0F172A]">
                      Total: {playlistData.total_videos} videos | Matching: {playlistData.filtered_count}
                    </span>
                    {Object.entries(playlistData.status_breakdown).map(([st, cnt]) => (
                      <span
                        key={st}
                        className="px-2 py-0.5 rounded bg-white border border-[#E2E8F0] font-mono text-[10px]"
                      >
                        {st}: {cnt}
                      </span>
                    ))}
                  </div>
                  <p className="text-[#64748B]">{playlistData.access_honesty_policy}</p>
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                <div className="relative">
                  <Search className="w-3.5 h-3.5 text-[#94A3B8] absolute left-2.5 top-2.5" />
                  <input
                    type="text"
                    value={plSearch}
                    onChange={(e) => setPlSearch(e.target.value)}
                    placeholder="Search cycloid, perspective..."
                    className="w-full pl-8 pr-2.5 py-1.5 text-xs rounded border border-[#CBD5E1] focus:outline-none focus:border-[#2563EB]"
                  />
                </div>
                <select
                  value={plTopic}
                  onChange={(e) => {
                    const v = e.target.value;
                    setPlTopic(v);
                    void loadPlaylist(plSearch, v, plStatus);
                  }}
                  className="px-2.5 py-1.5 text-xs rounded border border-[#CBD5E1] bg-white"
                >
                  <option value="all">All Topics</option>
                  <option value="curves">Curves (Cycloids / Involutes)</option>
                  <option value="conics">Conic Sections</option>
                  <option value="scales">Scales</option>
                  <option value="points">Points</option>
                  <option value="lines">Straight Lines</option>
                  <option value="planes">Planes</option>
                  <option value="solids">Solids</option>
                  <option value="sections">Sections</option>
                  <option value="development">Development</option>
                  <option value="isometric_orthographic">Isometric &amp; Orthographic</option>
                  <option value="oblique_auxiliary">Auxiliary / Oblique</option>
                </select>
                <div className="flex gap-2">
                  <select
                    value={plStatus}
                    onChange={(e) => {
                      const v = e.target.value;
                      setPlStatus(v);
                      void loadPlaylist(plSearch, plTopic, v);
                    }}
                    className="flex-1 px-2.5 py-1.5 text-xs rounded border border-[#CBD5E1] bg-white"
                  >
                    <option value="all">All Statuses</option>
                    <option value="VERIFIED">VERIFIED</option>
                    <option value="VISUAL METHOD STUDIED">VISUAL METHOD STUDIED</option>
                    <option value="TRANSCRIPT STUDIED">TRANSCRIPT STUDIED</option>
                    <option value="NOT STUDIED">NOT STUDIED</option>
                  </select>
                  <button
                    type="button"
                    onClick={() => void loadPlaylist(plSearch, plTopic, plStatus)}
                    className="px-3 py-1.5 text-xs font-medium rounded bg-[#2563EB] text-white hover:bg-[#1D4ED8]"
                  >
                    Filter
                  </button>
                </div>
              </div>

              {playlistError && (
                <div className="text-xs text-[#BE123C] bg-[#FFF1F2] p-2.5 rounded border border-[#FECDD3]">
                  {playlistError}
                </div>
              )}

              {playlistLoading ? (
                <div className="text-xs text-[#64748B] py-4 text-center">
                  Loading Tikle&apos;s Academy playlist index...
                </div>
              ) : (
                <div className="max-h-72 overflow-y-auto divide-y divide-[#E2E8F0] border border-[#E2E8F0] rounded-md">
                  {playlistData?.videos.map((vid) => (
                    <div
                      key={vid.video_id}
                      className="p-2.5 flex items-start justify-between gap-3 text-xs hover:bg-[#F8FAFC]"
                    >
                      <div className="min-w-0 space-y-0.5">
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="font-mono text-[10px] text-[#64748B]">
                            #{vid.index} ({vid.duration || "--:--"})
                          </span>
                          <span
                            className={`font-mono text-[10px] px-1.5 py-0.5 rounded border ${
                              vid.implementation_status === "VERIFIED"
                                ? "bg-[#ECFDF5] border-[#A7F3D0] text-[#065F46]"
                                : "bg-[#F8FAFC] border-[#E2E8F0] text-[#475569]"
                            }`}
                          >
                            {vid.implementation_status}
                          </span>
                          {vid.main_topic && (
                            <span className="font-mono text-[10px] text-[#2563EB]">
                              {vid.main_topic}
                            </span>
                          )}
                        </div>
                        <div className="font-medium text-[#0F172A] truncate" title={vid.title}>
                          {vid.title}
                        </div>
                        <div className="text-[10px] text-[#64748B]">
                          Transcript: {vid.transcript_status} | Visual: {vid.visual_analysis_status}
                        </div>
                      </div>
                      <div className="flex items-center gap-1.5 shrink-0">
                        <a
                          href={vid.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="p-1.5 rounded border border-[#E2E8F0] text-[#475569] hover:text-[#2563EB]"
                          title="Open on YouTube"
                        >
                          <ExternalLink className="w-3.5 h-3.5" />
                        </a>
                        <button
                          type="button"
                          onClick={() => {
                            setSelectedVideo(vid);
                            setContribStatusMsg(null);
                          }}
                          className="px-2 py-1 rounded bg-[#EFF6FF] text-[#1D4ED8] border border-[#BFDBFE] text-[10px] font-medium hover:bg-[#DBEAFE]"
                        >
                          Add Notes
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {selectedVideo && (
                <div className="p-3.5 rounded-md bg-[#F8FAFC] border border-[#CBD5E1] space-y-2.5 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-[#0F172A]">
                      Contribute Study Material for #{selectedVideo.index}: {selectedVideo.title.slice(0, 60)}
                    </span>
                    <button
                      type="button"
                      onClick={() => setSelectedVideo(null)}
                      className="text-[#64748B] hover:text-[#0F172A]"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </div>
                  <textarea
                    rows={2}
                    value={contribTranscript}
                    onChange={(e) => setContribTranscript(e.target.value)}
                    placeholder="Paste verified lecture transcript excerpt or professor steps..."
                    className="w-full rounded border border-[#CBD5E1] bg-white p-2 text-xs"
                  />
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    <input
                      type="text"
                      value={contribNotes}
                      onChange={(e) => setContribNotes(e.target.value)}
                      placeholder="Construction note (e.g., 12 acute-ray divisions)"
                      className="rounded border border-[#CBD5E1] bg-white px-2.5 py-1.5 text-xs"
                    />
                    <input
                      type="text"
                      value={contribArtifact}
                      onChange={(e) => setContribArtifact(e.target.value)}
                      placeholder="Screenshot / diagram summary"
                      className="rounded border border-[#CBD5E1] bg-white px-2.5 py-1.5 text-xs"
                    />
                  </div>
                  <div className="flex items-center justify-between gap-2">
                    <label className="flex items-center gap-1.5 text-[11px] text-[#334155]">
                      <input
                        type="checkbox"
                        checked={contribVisual}
                        onChange={(e) => setContribVisual(e.target.checked)}
                      />
                      Visual frames studied from user upload
                    </label>
                    <button
                      type="button"
                      onClick={async () => {
                        setContribStatusMsg(null);
                        try {
                          const updated = await contributeVideoStudyNotes({
                            video_id: selectedVideo.video_id,
                            user_transcript: contribTranscript,
                            notes_text: contribNotes,
                            artifact_summary: contribArtifact,
                            visual_studied: contribVisual,
                          });
                          setContribStatusMsg(`Saved! Status is now ${updated.implementation_status}`);
                          setContribTranscript("");
                          setContribNotes("");
                          setContribArtifact("");
                          void loadPlaylist(plSearch, plTopic, plStatus);
                        } catch (err) {
                          setContribStatusMsg(err instanceof Error ? err.message : "Could not save study notes.");
                        }
                      }}
                      className="px-3 py-1.5 rounded bg-[#2563EB] text-white text-xs font-medium hover:bg-[#1D4ED8]"
                    >
                      Save Study Record
                    </button>
                  </div>
                  {contribStatusMsg && (
                    <div className="flex items-center gap-1.5 text-[11px] text-[#065F46]">
                      <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
                      <span>{contribStatusMsg}</span>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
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
