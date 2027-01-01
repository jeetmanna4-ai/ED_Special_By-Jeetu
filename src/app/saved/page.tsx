"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Bookmark, Trash2, ArrowRight, ArrowLeft } from "lucide-react";
import { listSavedSolutions, deleteSavedSolution } from "@/lib/api";

interface SavedItem {
  id: number;
  title: string;
  topic: string;
  question_text?: string;
  parameters: Record<string, unknown>;
  created_at: string;
}

export default function SavedSolutionsPage() {
  const router = useRouter();
  const [items, setItems] = useState<SavedItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    listSavedSolutions()
      .then((d) => setItems(d.solutions || []))
      .catch((err: unknown) => {
        setItems([]);
        setError(err instanceof Error ? err.message : "Failed to load saved solutions");
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    let active = true;
    listSavedSolutions()
      .then((d) => {
        if (active) setItems(d.solutions || []);
      })
      .catch((err: unknown) => {
        if (active) {
          setItems([]);
          setError(err instanceof Error ? err.message : "Failed to load saved solutions");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleBack = () => {
    if (typeof window !== "undefined" && window.history.length > 1) {
      router.back();
    } else {
      router.push("/");
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await deleteSavedSolution(id);
      load();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to delete solution");
    }
  };

  return (
    <div className="flex-1 bg-white py-6 sm:py-10 px-3 sm:px-6">
      <div className="max-w-5xl mx-auto space-y-5 sm:space-y-6">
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
            <div className="text-[11px] font-mono tracking-[0.12em] text-[#4F46E5]">
              Project Archive
            </div>
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-[#0F172A] flex items-center gap-2.5 font-display">
            <Bookmark className="w-6 h-6 text-[#4F46E5]" />
            Saved Drawings Library
          </h1>
          <p className="text-sm text-[#475569]">
            Reopen any saved engineering drawing directly inside Jeetu Drafting Studio.
          </p>
        </div>

        {error && (
          <div className="p-4 rounded-lg bg-[#FFF1F2] border border-[#FECDD3] text-[#BE123C] text-sm">
            {error}
          </div>
        )}

        {loading ? (
          <div className="text-xs font-mono text-[#475569]">
            Loading Saved Drawings...
          </div>
        ) : items.length === 0 ? (
          <div className="studio-card p-10 rounded-lg bg-[#F8FAFC] text-center space-y-4">
            <p className="text-sm text-[#475569]">
              No saved drawings yet. Solve a problem in the 3D Drafting Studio and click &ldquo;Save&rdquo;.
            </p>
            <Link
              href="/studio"
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-md bg-[#2563EB] hover:bg-[#1D4ED8] text-white text-xs font-medium transition-colors"
            >
              <span>Open 3D Studio</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        ) : (
          <div className="grid sm:grid-cols-2 gap-4">
            {items.map((item) => (
              <div
                key={item.id}
                className="studio-card p-5 rounded-lg bg-white space-y-4 flex flex-col justify-between"
              >
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-[11px] font-mono uppercase px-2.5 py-0.5 rounded bg-[#EFF6FF] border border-[#BFDBFE] text-[#1D4ED8]">
                      {item.topic}
                    </span>
                    <button
                      onClick={() => handleDelete(item.id)}
                      className="p-1.5 rounded hover:bg-[#FFF1F2] text-[#64748B] hover:text-[#E11D48] transition-colors"
                      title="Delete Saved Drawing"
                      aria-label="Delete Saved Drawing"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                  <h3 className="text-sm font-semibold text-[#0F172A]">
                    {item.title}
                  </h3>
                  {item.question_text && (
                    <p className="text-xs text-[#475569] line-clamp-2">
                      {item.question_text}
                    </p>
                  )}
                </div>

                <Link
                  href={`/studio?topic=${encodeURIComponent(item.topic)}&params=${encodeURIComponent(
                    JSON.stringify(item.parameters)
                  )}`}
                  className="px-3.5 py-2 rounded-md bg-[#2563EB] hover:bg-[#1D4ED8] text-white text-xs font-medium flex items-center justify-center gap-1.5 transition-colors"
                >
                  <span>Open In 3D Studio</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
