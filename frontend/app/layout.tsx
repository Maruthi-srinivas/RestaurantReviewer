import type { Metadata, Viewport } from "next";

import { PhoneShell } from "@/components/PhoneShell";
import { ThemeBoot } from "@/lib/theme";

import "./globals.css";

export const metadata: Metadata = {
  title: "Table Return",
  description: "Bring guests back with offers from your own WhatsApp number.",
  manifest: "/manifest.webmanifest",
  appleWebApp: {
    capable: true,
    statusBarStyle: "default",
    title: "Table Return",
  },
  icons: {
    icon: "/icon.svg",
    apple: "/icon.svg",
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  maximumScale: 1,
  viewportFit: "cover",
  themeColor: "#C45C26",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <ThemeBoot />
        <PhoneShell>{children}</PhoneShell>
      </body>
    </html>
  );
}
