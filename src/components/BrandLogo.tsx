import React from "react";

interface BrandLogoProps {
  size?: "sm" | "md" | "lg";
  showSubtitle?: boolean;
  variant?: "light" | "dark";
}

/**
 * Modern geometric CAD emblem and wordmark for Jeetu Drafting Studio.
 */
export function BrandLogo({
  size = "md",
  showSubtitle = true,
  variant = "light",
}: BrandLogoProps) {
  const dims = size === "sm" ? 32 : size === "lg" ? 48 : 38;
  const fg = variant === "dark" ? "#FFFFFF" : "#0F172A";
  const bg = variant === "dark" ? "#0F172A" : "#FFFFFF";
  const primary = "#2563EB";
  const cyan = "#0EA5E9";
  const emerald = "#10B981";
  const border = variant === "dark" ? "#334155" : "#CBD5E1";

  return (
    <div className="inline-flex items-center gap-2 sm:gap-3 select-none min-w-0 max-w-full">
      <svg
        width={dims}
        height={dims}
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className={`shrink-0 ${
          size === "md" ? "w-8 h-8 sm:w-[38px] sm:h-[38px]" : ""
        }`}
      >
        <rect
          x="1"
          y="1"
          width="38"
          height="38"
          rx="7"
          fill={bg}
          stroke={border}
          strokeWidth="1.4"
        />
        {/* Technical corner registration ticks */}
        <path
          d="M5.5 9.5V5.5H9.5M30.5 5.5H34.5V9.5M34.5 30.5V34.5H30.5M9.5 34.5H5.5V30.5"
          stroke={cyan}
          strokeOpacity="0.65"
          strokeWidth="1.1"
        />
        {/* Orthographic projection crosshairs */}
        <line
          x1="20"
          y1="6"
          x2="20"
          y2="34"
          stroke={emerald}
          strokeOpacity="0.45"
          strokeWidth="0.9"
          strokeDasharray="2 2"
        />
        <line
          x1="6"
          y1="20"
          x2="34"
          y2="20"
          stroke={primary}
          strokeOpacity="0.35"
          strokeWidth="0.9"
          strokeDasharray="2 2"
        />
        {/* Isometric technical geometry */}
        <path
          d="M20 8.5L30.5 14.55V25.45L20 31.5L9.5 25.45V14.55L20 8.5Z"
          fill={primary}
          fillOpacity="0.1"
          stroke={fg}
          strokeWidth="1.85"
          strokeLinejoin="round"
        />
        <path
          d="M9.5 14.55L20 20.6L30.5 14.55"
          stroke={primary}
          strokeWidth="1.65"
          strokeLinejoin="round"
        />
        <path
          d="M20 20.6V31.5"
          stroke={primary}
          strokeWidth="1.65"
          strokeLinecap="round"
        />
        {/* Precision datum node */}
        <circle cx="20" cy="20.6" r="2.2" fill={primary} />
      </svg>

      <div className="leading-none min-w-0">
        <div
          className={`font-semibold tracking-tight truncate ${
            size === "lg"
              ? "text-base sm:text-lg"
              : size === "sm"
              ? "text-xs sm:text-sm"
              : "text-[13.5px] sm:text-[15px]"
          } ${variant === "dark" ? "text-white" : "text-[#0F172A]"}`}
        >
          Jeetu Drafting Studio
        </div>
        {showSubtitle && (
          <div
            className={`font-mono uppercase tracking-[0.06em] sm:tracking-[0.15em] mt-1 truncate ${
              size === "lg" ? "text-[10px] sm:text-[11px]" : "text-[8px] sm:text-[9.5px]"
            } ${variant === "dark" ? "text-sky-400" : "text-[#2563EB]"}`}
          >
            Engineering CAD &amp; 3D Drafting
          </div>
        )}
      </div>
    </div>
  );
}
