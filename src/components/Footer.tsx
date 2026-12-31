"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { BrandLogo } from "./BrandLogo";

export function Footer() {
  const pathname = usePathname();
  if (pathname.startsWith("/studio")) {
    return null;
  }

  return (
    <footer className="border-t border-[#E2E8F0] bg-[#F8FAFC] text-[#0F172A]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
        <div className="space-y-2">
          <BrandLogo size="sm" showSubtitle />
          <p className="text-xs text-[#475569] max-w-md leading-relaxed">
            Precision computational geometry engine for synchronized 2D technical drafting and interactive 3D engineering visualization.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-xs font-medium text-[#475569]">
          <Link href="/" className="hover:text-[#2563EB] transition-colors">
            Home
          </Link>
          <Link href="/studio" className="hover:text-[#2563EB] transition-colors">
            3D Studio
          </Link>
          <Link href="/upload" className="hover:text-[#2563EB] transition-colors">
            Upload Question
          </Link>
          <Link href="/saved" className="hover:text-[#2563EB] transition-colors">
            Saved
          </Link>
          <Link href="/memory" className="hover:text-[#2563EB] transition-colors">
            Memory
          </Link>
          <Link href="/profile" className="hover:text-[#2563EB] transition-colors">
            Profile
          </Link>
        </div>
      </div>

      <div className="border-t border-[#E2E8F0] bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-4 flex flex-col sm:flex-row items-center justify-between gap-2 text-[11px] font-mono text-[#64748B]">
          <span className="text-[#0F172A] font-semibold">Jeetu Drafting Studio</span>
          <span>Exact 2D Orthographic &amp; Interactive 3D CAD Platform</span>
        </div>
      </div>
    </footer>
  );
}
