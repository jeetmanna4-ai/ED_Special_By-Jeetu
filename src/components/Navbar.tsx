"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Box,
  Upload,
  Bookmark,
  History,
  User,
  Home,
  Menu,
  X,
} from "lucide-react";
import { BrandLogo } from "./BrandLogo";

const NAV_ITEMS = [
  { href: "/", label: "Home", icon: Home },
  { href: "/studio", label: "3D Studio", icon: Box },
  { href: "/upload", label: "Upload Question", icon: Upload },
  { href: "/saved", label: "Saved", icon: Bookmark },
  { href: "/memory", label: "Memory", icon: History },
  { href: "/profile", label: "Profile", icon: User },
];

export function Navbar() {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <header className="sticky top-0 z-50 border-b border-[#E2E8F0] bg-white/95 backdrop-blur-md">
      <div className="max-w-[1600px] mx-auto h-16 px-3 sm:px-6 flex items-center justify-between gap-2 sm:gap-4">
        <Link
          href="/"
          className="min-w-0 flex-1 md:flex-none group focus:outline-none"
          onClick={() => setMobileOpen(false)}
        >
          <BrandLogo size="md" showSubtitle />
        </Link>

        {/* Desktop & Tablet Navigation */}
        <nav className="hidden md:flex items-center gap-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active =
              item.href === "/"
                ? pathname === "/"
                : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-2 px-3.5 py-2 rounded-md text-xs font-medium whitespace-nowrap transition-all duration-150 ${
                  active
                    ? "bg-[#2563EB] text-white shadow-xs"
                    : "text-[#475569] hover:text-[#1D4ED8] hover:bg-[#EFF6FF]"
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        {/* Mobile Menu Trigger */}
        <button
          type="button"
          onClick={() => setMobileOpen((o) => !o)}
          aria-label={mobileOpen ? "Close Navigation Menu" : "Open Navigation Menu"}
          aria-expanded={mobileOpen}
          className="md:hidden shrink-0 min-h-[40px] min-w-[40px] inline-flex items-center justify-center p-2 rounded-md border border-[#E2E8F0] text-[#0F172A] hover:bg-[#F8FAFC] transition-colors"
        >
          {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="md:hidden border-t border-[#E2E8F0] bg-white px-3 sm:px-4 py-3 space-y-1 shadow-lg max-h-[calc(100dvh-4rem)] overflow-y-auto">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active =
              item.href === "/"
                ? pathname === "/"
                : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className={`flex items-center gap-3 px-3.5 py-3 rounded-md text-sm font-medium transition-colors ${
                  active
                    ? "bg-[#2563EB] text-white"
                    : "text-[#334155] hover:bg-[#EFF6FF] hover:text-[#1D4ED8]"
                }`}
              >
                <Icon className="w-4 h-4" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </div>
      )}
    </header>
  );
}
