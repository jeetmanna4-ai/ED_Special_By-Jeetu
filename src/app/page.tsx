"use client";

import React from "react";
import Link from "next/link";
import dynamic from "next/dynamic";
import {
  ArrowRight,
  Layers,
  Ruler,
  FileDown,
  MousePointerClick,
} from "lucide-react";

const Hero3DCanvas = dynamic(
  () => import("@/components/Hero3DCanvas").then((mod) => mod.Hero3DCanvas),
  {
    ssr: false,
    loading: () => (
      <div className="h-[290px] sm:h-[430px] w-full flex items-center justify-center bg-white text-xs font-mono text-[#64748B]">
        Initializing 3D Viewport...
      </div>
    ),
  }
);

export default function HomePage() {
  return (
    <div className="flex-1 bg-white">
      {/* Hero Section */}
      <section className="cad-grid-surface border-b border-[#E2E8F0]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 sm:py-12 lg:py-16 grid lg:grid-cols-12 gap-8 lg:gap-10 items-center">
          <div className="lg:col-span-6 space-y-5 sm:space-y-6 min-w-0">
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-[#EFF6FF] border border-[#BFDBFE] text-[#1D4ED8] text-[10px] sm:text-[11px] font-mono tracking-[0.06em] sm:tracking-[0.12em] max-w-full">
              <span className="w-1.5 h-1.5 rounded-full bg-[#2563EB] shrink-0" />
              <span className="truncate">Jeetu Drafting Studio · Precision Engineering CAD</span>
            </div>

            <h1 className="text-2xl sm:text-5xl font-bold tracking-tight text-[#0F172A] leading-[1.15] font-display">
              Modern 2D &amp; 3D{" "}
              <span className="text-[#2563EB]">Engineering Drafting</span>{" "}
              Studio
            </h1>

            <p className="text-[#475569] text-sm sm:text-base max-w-xl leading-relaxed">
              Transform engineering drawing problems into crisp 2D technical plates and interactive 3D spatial models. Built on deterministic linear algebra for accurate orthographic projections and step-by-step verification.
            </p>

            <div className="pt-1 flex flex-wrap items-center gap-3">
              <Link
                href="/upload"
                className="w-full sm:w-auto px-6 sm:px-7 py-3.5 rounded-md bg-[#2563EB] hover:bg-[#1D4ED8] text-white text-sm font-semibold inline-flex items-center justify-center gap-2.5 shadow-sm transition-colors"
              >
                <span>Analyze &amp; Draft</span>
                <ArrowRight className="w-4 h-4" />
              </Link>
            </div>
          </div>

          <div className="lg:col-span-6 min-w-0">
            <div className="p-1 sm:p-1.5 rounded-xl bg-white">
              <Hero3DCanvas />
            </div>
          </div>
        </div>
      </section>

      {/* Core Engineering Capabilities */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-12">
        <div className="space-y-6">
          <div className="border-b border-[#E2E8F0] pb-4">
            <div className="text-[11px] font-mono tracking-[0.14em] text-[#2563EB]">
              Core Architecture
            </div>
            <h2 className="text-2xl font-bold text-[#0F172A] font-display mt-1">
              Precision CAD Capabilities
            </h2>
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              {
                icon: Layers,
                badgeClass: "bg-[#ECFDF5] border-[#A7F3D0] text-[#059669]",
                title: "Exact HP, VP & XY",
                desc: "Color-coded perpendicular reference planes supporting First-Angle (ISO/BIS) and Third-Angle (ANSI) standards.",
              },
              {
                icon: Ruler,
                badgeClass: "bg-[#EFF6FF] border-[#BFDBFE] text-[#2563EB]",
                title: "Pure White 2D Sheets",
                desc: "Clean white drafting canvas with crisp construction lines, bold object edges, dimensions, and leader annotations.",
              },
              {
                icon: MousePointerClick,
                badgeClass: "bg-[#EEF2FF] border-[#C7D2FE] text-[#4F46E5]",
                title: "Interactive 3D Control",
                desc: "Smooth cursor-responsive tilt, left-drag orbit, right-drag pan, scroll zoom, double-click reset, and mobile touch.",
              },
              {
                icon: FileDown,
                badgeClass: "bg-[#FFFBEB] border-[#FDE68A] text-[#D97706]",
                title: "Production Exports",
                desc: "Export crisp vector SVGs, high-resolution PNGs, CAD DXF files, and complete multi-step PDF documentation.",
              },
            ].map((item, idx) => {
              const Icon = item.icon;
              return (
                <div
                  key={idx}
                  className="studio-card rounded-lg p-5 space-y-3 bg-white"
                >
                  <div
                    className={`w-9 h-9 rounded-md border flex items-center justify-center ${item.badgeClass}`}
                  >
                    <Icon className="w-4 h-4" />
                  </div>
                  <h3 className="text-sm font-semibold text-[#0F172A]">
                    {item.title}
                  </h3>
                  <p className="text-xs text-[#475569] leading-relaxed">
                    {item.desc}
                  </p>
                </div>
              );
            })}
          </div>
        </div>
      </section>
    </div>
  );
}
