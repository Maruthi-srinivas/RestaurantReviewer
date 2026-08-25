"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

import { AppHeader } from "@/components/AppHeader";
import { useMe } from "@/components/StaffProvider";
import { api } from "@/lib/api";
import type { Coupon } from "@/lib/types";

const TABS = [
  { id: "live", label: "Live" },
  { id: "redeemed", label: "Stamped" },
  { id: "expired", label: "Expired" },
] as const;

export default function CouponsPage() {
  const { me } = useMe();
  const [status, setStatus] = useState<(typeof TABS)[number]["id"]>("live");
  const [rows, setRows] = useState<Coupon[]>([]);

  useEffect(() => {
    api<Coupon[]>(`/api/v1/coupons?status=${status}`).then(setRows).catch(() => setRows([]));
  }, [status]);

  return (
    <div className="screen">
      <AppHeader title="Redemptions" restaurant={me?.restaurant} />
      <Link href="/more" className="mb-3 text-sm text-forest">
        ← More
      </Link>
      <div className="mb-4 grid grid-cols-3 gap-2">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setStatus(tab.id)}
            className={`min-h-11 rounded-2xl text-sm font-semibold ${
              status === tab.id ? "bg-brand text-white" : "bg-white ring-1 ring-ink/5"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>
      <div className="flex flex-col gap-2 pb-4">
        {rows.map((c) => (
          <div key={c.id} className="rounded-3xl bg-white px-4 py-3 ring-1 ring-ink/5">
            <p className="font-mono text-lg tracking-widest">{c.code}</p>
            <p className="font-medium">{c.customer_name}</p>
            <p className="text-sm text-muted">{c.offer}</p>
            <p className="mt-1 text-xs text-muted">
              {c.campaign_name} · {c.status}
              {c.redeemed_at ? ` · ${new Date(c.redeemed_at).toLocaleString()}` : ""}
            </p>
          </div>
        ))}
        {rows.length === 0 ? <p className="text-sm text-muted">Nothing in this list yet.</p> : null}
      </div>
    </div>
  );
}
