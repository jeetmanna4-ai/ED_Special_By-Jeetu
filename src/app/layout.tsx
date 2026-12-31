import type { Metadata, Viewport } from "next";
import "./globals.css";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  maximumScale: 5,
};

export const metadata: Metadata = {
  title: "Jeetu Drafting Studio — Precision 2D & 3D Engineering Drafting Platform",
  description:
    "Modern black-and-white engineering drafting studio powered by exact 3D computational geometry, interactive real-time 3D visualization, and orthographic projections.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body
        className="antialiased min-h-screen flex flex-col bg-white text-[#111111] overflow-x-hidden"
        style={
          {
            "--font-sans": "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif",
            "--font-display": "'Segoe UI', system-ui, sans-serif",
            "--font-mono": "ui-monospace, 'Cascadia Code', Consolas, monospace",
          } as React.CSSProperties
        }
      >
        <Navbar />
        <main className="flex-1 flex flex-col min-h-0">{children}</main>
        <Footer />
      </body>
    </html>
  );
}
