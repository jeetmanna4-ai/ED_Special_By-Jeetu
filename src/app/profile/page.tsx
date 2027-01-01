"use client";

import React, { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { User, CheckCircle2, ArrowLeft } from "lucide-react";

export default function ProfilePage() {
  const router = useRouter();
  const [name, setName] = useState("Drafting User");
  const [convention, setConvention] = useState("first_angle");
  const [saved, setSaved] = useState(false);

  const handleBack = () => {
    if (typeof window !== "undefined" && window.history.length > 1) {
      router.back();
    } else {
      router.push("/");
    }
  };

  useEffect(() => {
    queueMicrotask(() => {
      const raw = localStorage.getItem("ed3d_profile");
      if (raw) {
        try {
          const parsed = JSON.parse(raw);
          if (typeof parsed?.name === "string") setName(parsed.name.slice(0, 80));
          if (parsed?.convention === "first_angle" || parsed?.convention === "third_angle") {
            setConvention(parsed.convention);
          }
        } catch {
          // Ignore malformed local storage
        }
      }
    });
  }, []);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    localStorage.setItem("ed3d_profile", JSON.stringify({ name, convention }));
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  return (
    <div className="flex-1 bg-white py-6 sm:py-10 px-3 sm:px-6">
      <div className="max-w-xl mx-auto space-y-5 sm:space-y-6">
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
              Workspace Settings
            </div>
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-[#0F172A] flex items-center gap-2.5 font-display">
            <User className="w-6 h-6 text-[#2563EB]" />
            Profile &amp; CAD Preferences
          </h1>
          <p className="text-sm text-[#475569]">
            Configure your workspace display name and default projection convention.
          </p>
        </div>

        <form
          onSubmit={handleSave}
          className="studio-card p-4 sm:p-6 rounded-lg bg-[#F8FAFC] space-y-5 text-sm"
        >
          <div>
            <label className="text-xs font-mono tracking-wider text-[#475569] block mb-1.5">
              Display Name
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full rounded-md bg-white border border-[#CBD5E1] px-3.5 py-2.5 text-[#0F172A] focus:outline-none focus:border-[#2563EB]"
            />
          </div>

          <div>
            <label className="text-xs font-mono tracking-wider text-[#475569] block mb-1.5">
              Default Projection Convention
            </label>
            <select
              value={convention}
              onChange={(e) => setConvention(e.target.value)}
              className="w-full rounded-md bg-white border border-[#CBD5E1] px-3.5 py-2.5 text-[#0F172A] focus:outline-none focus:border-[#2563EB]"
            >
              <option value="first_angle">First-Angle Projection (ISO / BIS)</option>
              <option value="third_angle">Third-Angle Projection (ANSI)</option>
            </select>
          </div>

          <button
            type="submit"
            className={`w-full sm:w-auto px-5 py-3 sm:py-2.5 rounded-md text-white text-xs font-semibold inline-flex items-center justify-center gap-2 transition-colors ${
              saved
                ? "bg-[#059669] hover:bg-[#047857]"
                : "bg-[#2563EB] hover:bg-[#1D4ED8]"
            }`}
          >
            {saved && <CheckCircle2 className="w-4 h-4" />}
            {saved ? "Preferences Saved" : "Save Preferences"}
          </button>
        </form>
      </div>
    </div>
  );
}
