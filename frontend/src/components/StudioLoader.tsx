import React from "react";
import { BrandLogo } from "./BrandLogo";

interface StudioLoaderProps {
  label?: string;
  fullScreen?: boolean;
}

export function StudioLoader({
  label = "Initializing Drafting Workspace...",
  fullScreen = false,
}: StudioLoaderProps) {
  return (
    <div
      className={`w-full flex flex-col items-center justify-center bg-white text-[#0F172A] px-6 ${
        fullScreen ? "min-h-[calc(100vh-4rem)]" : "py-20"
      }`}
    >
      <div className="flex flex-col items-center gap-5 max-w-sm text-center">
        <BrandLogo size="lg" showSubtitle />
        <div className="w-56 h-[3px] rounded-full bg-[#E2E8F0] overflow-hidden relative">
          <div className="absolute inset-y-0 left-0 w-1/2 rounded-full bg-gradient-to-r from-[#2563EB] via-[#0EA5E9] to-[#10B981] animate-[loadingSlide_1.2s_ease-in-out_infinite]" />
        </div>
        <p className="text-xs font-mono text-[#475569] tracking-wide">
          {label}
        </p>
      </div>
    </div>
  );
}
