"use client";

import { FormEvent, useEffect, useState } from "react";
import { useParams } from "next/navigation";

import { api } from "@/lib/api";
import { applyTheme } from "@/lib/theme";
import type { PublicRestaurant } from "@/lib/types";

export default function GuestJoinPage() {
  const params = useParams<{ slug: string }>();
  const [restaurant, setRestaurant] = useState<PublicRestaurant | null>(null);
  const [missing, setMissing] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({
    name: "",
    phone: "",
    birthday: "",
    favorite_dish: "",
    consent: false,
  });

  useEffect(() => {
    api<PublicRestaurant>(`/api/public/restaurants/${params.slug}`)
      .then((r) => {
        setRestaurant(r);
        applyTheme(r);
      })
      .catch(() => setMissing(true));
  }, [params.slug]);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api(`/api/public/restaurants/${params.slug}/register`, {
        method: "POST",
        body: JSON.stringify({
          ...form,
          birthday: form.birthday || null,
          favorite_dish: form.favorite_dish || null,
        }),
      });
      setDone(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not join");
    } finally {
      setBusy(false);
    }
  }

  if (missing) {
    return <div className="flex flex-1 items-center justify-center p-6 text-sm text-muted">This table QR is unknown.</div>;
  }
  if (!restaurant) {
    return <div className="flex flex-1 items-center justify-center p-6 text-sm text-muted">Setting the table…</div>;
  }

  if (done) {
    return (
      <div className="flex flex-1 flex-col justify-center px-6 text-center">
        <p className="text-[11px] uppercase tracking-[0.2em] text-muted">{restaurant.name}</p>
        <h1 className="mt-3 font-brand text-3xl font-semibold">You’re on the list.</h1>
        <p className="mt-3 text-sm text-muted">Offers will arrive on WhatsApp from this restaurant’s own number.</p>
      </div>
    );
  }

  return (
    <div className="flex flex-1 flex-col overflow-y-auto px-6 py-7">
      <div className="mb-5 flex items-center gap-3">
        <div
          className="flex h-14 w-14 items-center justify-center overflow-hidden rounded-2xl text-lg font-semibold text-white"
          style={{ background: restaurant.primary_color }}
        >
          {restaurant.logo_url ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={restaurant.logo_url} alt="" className="h-full w-full object-cover" />
          ) : (
            restaurant.name.slice(0, 1)
          )}
        </div>
        <div>
          <p className="font-brand text-xl font-semibold">{restaurant.name}</p>
          <p className="text-sm text-muted">{restaurant.tagline || "Join our WhatsApp offers"}</p>
        </div>
      </div>
      <form onSubmit={onSubmit} className="flex flex-col gap-3">
        <label className="text-xs text-muted">
          Name
          <input
            required
            className="mt-1 min-h-12 w-full rounded-2xl border border-ink/10 bg-white px-4"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
          />
        </label>
        <label className="text-xs text-muted">
          Phone (WhatsApp)
          <input
            required
            type="tel"
            className="mt-1 min-h-12 w-full rounded-2xl border border-ink/10 bg-white px-4"
            value={form.phone}
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
          />
        </label>
        <label className="text-xs text-muted">
          Birthday (optional)
          <input
            type="date"
            className="mt-1 min-h-12 w-full rounded-2xl border border-ink/10 bg-white px-4"
            value={form.birthday}
            onChange={(e) => setForm({ ...form, birthday: e.target.value })}
          />
        </label>
        <label className="text-xs text-muted">
          Favourite dish (optional)
          <input
            className="mt-1 min-h-12 w-full rounded-2xl border border-ink/10 bg-white px-4"
            value={form.favorite_dish}
            onChange={(e) => setForm({ ...form, favorite_dish: e.target.value })}
          />
        </label>
        <label className="flex min-h-12 items-start gap-3 rounded-2xl bg-white p-4 text-sm ring-1 ring-ink/10">
          <input
            type="checkbox"
            className="mt-1 h-5 w-5"
            checked={form.consent}
            onChange={(e) => setForm({ ...form, consent: e.target.checked })}
            required
          />
          I agree to receive WhatsApp marketing offers from {restaurant.name}.
        </label>
        {error ? <p className="text-sm text-red-700">{error}</p> : null}
        <button disabled={busy} className="min-h-12 rounded-2xl bg-brand font-semibold text-white" type="submit">
          {busy ? "Joining…" : "Join the table"}
        </button>
      </form>
    </div>
  );
}
