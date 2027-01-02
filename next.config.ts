import type { NextConfig } from "next";

const isProd = process.env.NODE_ENV === "production";
const configuredApiOrigin = (() => {
  const raw = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
  try {
    const u = new URL(raw);
    return u.origin;
  } catch {
    return "http://localhost:8000";
  }
})();

const connectSrcList = isProd
  ? [
      "'self'",
      ...(configuredApiOrigin !== "http://localhost:8000" ? [configuredApiOrigin] : []),
      "https:",
    ].join(" ")
  : ["'self'", configuredApiOrigin, "http://localhost:8000", "http://127.0.0.1:8000", "https:"].join(" ");

const cspDirectives = [
  "default-src 'self'",
  `script-src 'self' 'unsafe-inline'${isProd ? "" : " 'unsafe-eval'"}`,
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob:",
  "media-src 'self' blob: mediastream:",
  "font-src 'self' data:",
  `connect-src ${connectSrcList}`,
  "worker-src 'self' blob:",
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "frame-ancestors 'none'",
  ...(isProd ? ["upgrade-insecure-requests"] : []),
].join("; ");

const nextConfig: NextConfig = {
  devIndicators: false,
  agentRules: false,
  experimental: {
    agentUpgrade: false,
  },
  poweredByHeader: false,
  productionBrowserSourceMaps: false,
  async rewrites() {
    if (!isProd && !process.env.VERCEL) {
      return [
        {
          source: "/api/:path*",
          destination: "http://127.0.0.1:8000/api/:path*",
        },
      ];
    }
    return [];
  },
  async headers() {
    const baseHeaders = [
      { key: "Content-Security-Policy", value: cspDirectives },
      { key: "X-Content-Type-Options", value: "nosniff" },
      { key: "X-Frame-Options", value: "DENY" },
      { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
      {
        key: "Permissions-Policy",
        value: "camera=(self), microphone=(self), geolocation=(), payment=(), usb=()",
      },
      { key: "X-Permitted-Cross-Domain-Policies", value: "none" },
    ];
    if (isProd) {
      baseHeaders.push({
        key: "Strict-Transport-Security",
        value: "max-age=31536000; includeSubDomains",
      });
    }
    return [
      {
        source: "/(.*)",
        headers: baseHeaders,
      },
    ];
  },
};

export default nextConfig;
