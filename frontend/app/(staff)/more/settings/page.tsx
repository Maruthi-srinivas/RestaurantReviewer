"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";

import { AppHeader } from "@/components/AppHeader";
import { useMe } from "@/components/StaffProvider";
import { api } from "@/lib/api";
import { applyTheme } from "@/lib/theme";
import type { Restaurant } from "@/lib/types";

const FONTS = [
  { id: "plus-jakarta", label: "Plus Jakarta" },
  { id: "inter", label: "Inter" },
  { id: "source-serif", label: "Source Serif" },
];

export default function SettingsPage() {
  const { me, refresh } = useMe();
  const r = me?.restaurant;
  const [form, setForm] = useState({
    name: r?.name || "",
    tagline: r?.tagline || "",
    business_phone: r?.business_phone || "",
    primary_color: r?.primary_color || "#C45C26",
    secondary_color: r?.secondary_color || "#1F3D2B",
    font_choice: r?.font_choice || "plus-jakarta",
    timezone: r?.timezone || "Asia/Kolkata",
    high_spender_threshold: String(r?.high_spender_threshold ?? 5000),
    quiet_hours_start: r?.quiet_hours_start || "",
    quiet_hours_end: r?.quiet_hours_end || "",
  });
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState("");
  const [error, setError] = useState("");

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setSaved("");
    setError("");
    try {
      const updated = await api<Restaurant>("/api/v1/restaurants/me", {
        method: "PATCH",
        body: JSON.stringify({
          ...form,
          high_spender_threshold: Number(form.high_spender_threshold) || 5000,
          quiet_hours_start: form.quiet_hours_start || null,
          quiet_hours_end: form.quiet_hours_end || null,
        }),
      });
      applyTheme(updated);
      await refresh();
      setSaved("Saved.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save");
    } finally {
      setBusy(false);
    }
  }

  async function onLogo(file: File) {
    const body = new FormData();
    body.append("file", file);
    const updated = await api<Restaurant>("/api/v1/restaurants/me/logo", { method: "POST", body });
    applyTheme(updated);
    await refresh();
  }

  return (
    <div className="screen">
      <AppHeader title="House style" restaurant={me?.restaurant} />
      <Link href="/more" className="mb-3 text-sm text-forest">
        ← More
      </Link>
      <form onSubmit={onSubmit} className="flex flex-col gap-3 pb-8">
        <label className="text-xs text-muted">
          Logo
          <input
            className="mt-1 block w-full text-sm"
            type="file"
            accept="image/png,image/jpeg,image/webp"
            onChange={(e) => e.target.files?.[0] && onLogo(e.target.files[0])}
          />
        </label>
        <label className="text-xs text-muted">
          Name
          <input
            className="mt-1 min-h-12 w-full rounded-2xl border border-ink/10 bg-white px-4"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
          />
        </label>
        <label className="text-xs text-muted">
          Tagline
          <input
            className="mt-1 min-h-12 w-full rounded-2xl border border-ink/10 bg-white px-4"
            value={form.tagline}
            onChange={(e) => setForm({ ...form, tagline: e.target.value })}
          />
        </label>
        <label className="text-xs text-muted">
          Business phone
          <input
            className="mt-1 min-h-12 w-full rounded-2xl border border-ink/10 bg-white px-4"
            value={form.business_phone}
            onChange={(e) => setForm({ ...form, business_phone: e.target.value })}
          />
        </label>
        <label className="text-xs text-muted">
          Timezone
          <input
            className="mt-1 min-h-12 w-full rounded-2xl border border-ink/10 bg-white px-4"
            value={form.timezone}
            onChange={(e) => setForm({ ...form, timezone: e.target.value })}
          />
        </label>
        <label className="text-xs text-muted">
          High spender threshold (₹)
          <input
            type="number"
            min="0"
            className="mt-1 min-h-12 w-full rounded-2xl border border-ink/10 bg-white px-4"
            value={form.high_spender_threshold}
            onChange={(e) => setForm({ ...form, high_spender_threshold: e.target.value })}
          />
        </label>
        <div className="grid grid-cols-2 gap-3">
          <label className="text-xs text-muted">
            Quiet from
            <input
              type="time"
              className="mt-1 min-h-12 w-full rounded-2xl border border-ink/10 bg-white px-4"
              value={form.quiet_hours_start}
              onChange={(e) => setForm({ ...form, quiet_hours_start: e.target.value })}
            />
          </label>
          <label className="text-xs text-muted">
            Quiet until
            <input
              type="time"
              className="mt-1 min-h-12 w-full rounded-2xl border border-ink/10 bg-white px-4"
              value={form.quiet_hours_end}
              onChange={(e) => setForm({ ...form, quiet_hours_end: e.target.value })}
            />
          </label>
        </div>
        <div className="grid grid-cols-2 gap-3">
          <label className="text-xs text-muted">
            Primary
            <input
              type="color"
              className="mt-1 h-12 w-full rounded-2xl"
              value={form.primary_color}
              onChange={(e) => setForm({ ...form, primary_color: e.target.value })}
            />
          </label>
          <label className="text-xs text-muted">
            Secondary
            <input
              type="color"
              className="mt-1 h-12 w-full rounded-2xl"
              value={form.secondary_color}
              onChange={(e) => setForm({ ...form, secondary_color: e.target.value })}
            />
          </label>
        </div>
        <label className="text-xs text-muted">
          Font
          <select
            className="mt-1 min-h-12 w-full rounded-2xl border border-ink/10 bg-white px-4"
            value={form.font_choice}
            onChange={(e) => setForm({ ...form, font_choice: e.target.value })}
          >
            {FONTS.map((f) => (
              <option key={f.id} value={f.id}>
                {f.label}
              </option>
            ))}
          </select>
        </label>
        <button disabled={busy} className="mt-2 min-h-12 rounded-2xl bg-brand font-semibold text-white" type="submit">
          {busy ? "Saving…" : "Save style"}
        </button>
        {saved ? <p className="text-sm text-forest">{saved}</p> : null}
        {error ? <p className="text-sm text-red-700">{error}</p> : null}
      </form>
    </div>
  );
}
