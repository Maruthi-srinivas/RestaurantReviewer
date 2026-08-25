"use client";

import { FormEvent, useEffect, useState } from "react";

import { AppHeader } from "@/components/AppHeader";
import { useMe } from "@/components/StaffProvider";
import { api } from "@/lib/api";
import type { Coupon } from "@/lib/types";

type RedeemResult = Coupon;

export default function RedeemPage() {
  const { me } = useMe();
  const [code, setCode] = useState("");
  const [result, setResult] = useState<RedeemResult | null>(null);
  const [recent, setRecent] = useState<Coupon[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function loadRecent() {
    const rows = await api<Coupon[]>("/api/v1/coupons?status=redeemed&limit=8");
    setRecent(rows);
  }

  useEffect(() => {
    loadRecent().catch(() => undefined);
  }, []);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const data = await api<RedeemResult>("/api/v1/coupons/redeem", {
        method: "POST",
        body: JSON.stringify({ code }),
      });
      setResult(data);
      setCode("");
      await loadRecent();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not redeem");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="screen">
      <AppHeader title="Redeem" restaurant={me?.restaurant} />
      <p className="mb-4 text-sm text-muted">Ask for the code on their WhatsApp. One tap, then the plate goes out.</p>
      <form onSubmit={onSubmit} className="flex flex-col gap-3">
        <input
          value={code}
          onChange={(e) => setCode(e.target.value.toUpperCase())}
          placeholder="CODE"
          className="min-h-16 rounded-3xl border border-ink/10 bg-white text-center font-brand text-3xl tracking-[0.3em] outline-none"
          required
        />
        <button disabled={busy} className="min-h-12 rounded-2xl bg-brand font-semibold text-white" type="submit">
          {busy ? "Checking…" : "Stamp the ticket"}
        </button>
      </form>
      {error ? <p className="mt-4 text-sm text-red-700">{error}</p> : null}
      {result ? (
        <div className="mt-5 rounded-3xl bg-forest p-5 text-white">
          <p className="text-[11px] uppercase tracking-[0.16em] text-white/70">
            {result.already_redeemed ? "Already stamped" : "Redeemed"}
          </p>
          <p className="mt-1 font-brand text-2xl">{result.customer_name}</p>
          <p className="mt-1 text-sm text-white/80">{result.offer}</p>
          <p className="mt-2 font-mono text-sm">{result.code}</p>
        </div>
      ) : null}
      <h2 className="mb-2 mt-6 text-xs uppercase tracking-[0.16em] text-muted">Recent stamps</h2>
      <div className="flex flex-col gap-2 pb-4">
        {recent.map((c) => (
          <div key={c.id} className="rounded-2xl bg-white px-4 py-3 text-sm ring-1 ring-ink/5">
            <p className="font-medium">{c.customer_name}</p>
            <p className="text-muted">
              {c.code} · {c.offer}
            </p>
          </div>
        ))}
        {recent.length === 0 ? <p className="text-sm text-muted">No redemptions yet.</p> : null}
      </div>
    </div>
  );
}
