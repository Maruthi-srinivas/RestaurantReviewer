"use client";

import { useEffect } from "react";

export function applyTheme(theme: {
  primary_color: string;
  secondary_color: string;
  font_choice?: string | null;
}) {
  const root = document.documentElement;
  root.style.setProperty("--color-primary", theme.primary_color);
  root.style.setProperty("--color-secondary", theme.secondary_color);
  const font =
    theme.font_choice === "inter"
      ? "var(--font-inter)"
      : theme.font_choice === "source-serif"
        ? "var(--font-serif)"
        : "var(--font-jakarta)";
  root.style.setProperty("--font-brand", font);
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute("content", theme.primary_color);
}

export function ThemeBoot() {
  useEffect(() => {
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => undefined);
    }
  }, []);
  return null;
}
