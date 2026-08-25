"use client";

import { useEffect, useState } from "react";

import { AppHeader } from "@/components/AppHeader";
import { useMe } from "@/components/StaffProvider";
import { api } from "@/lib/api";
import type { Analytics } from "@/lib/types";

export default function HomePage() {
  const { me } = useMe();
  const [stats, setStats] = useState<Analytics | null>(null);

  useEffect(() => {
    api<Analytics>("/api/v1/analytics").then(setStats).catch(() => undefined);
  }, []);

  const cards = stats
    ? [
        ["Guests", stats.customer_count],
        ["Active", stats.active_customers],
        ["Quiet", stats.inactive_customers],
        ["Repeat", stats.repeat_customers],
        ["Sent", stats.campaigns_sent],
        ["Redeemed", stats.coupons_redeemed],
      ]
    : [];

  const maxBar = Math.max(1, ...(stats?.series || []).flatMap((p) => [p.sent, p.redeemed]));

  return (
    <div className="screen">
      <AppHeader title="Tonight’s book" restaurant={me?.restaurant} />
      <p className="mb-4 text-sm text-muted">
        {me?.restaurant.tagline || "A living list of people who already love your food."}
      </p>
      <div className="grid grid-cols-2 gap-3">
        {cards.map(([label, value]) => (
          <div key={String(label)} className="rounded-3xl bg-white p-4 shadow-sm ring-1 ring-ink/5">
            <p className="text-[11px] uppercase tracking-[0.16em] text-muted">{label}</p>
            <p className="mt-2 font-brand text-3xl font-semibold">{value}</p>
          </div>
        ))}
      </div>
      <div className="mt-4 rounded-3xl bg-forest p-5 text-white">
        <p className="text-[11px] uppercase tracking-[0.16em] text-white/70">Campaign revenue</p>
        <p className="mt-1 font-brand text-3xl font-semibold">₹{stats ? stats.attributed_revenue.toFixed(0) : "—"}</p>
        <p className="mt-2 text-sm text-white/75">
          {stats ? `${stats.redemption_rate}% of sent offers came back` : "Loading yield…"}
        </p>
      </div>
      {stats?.series?.length ? (
        <div className="mt-4 rounded-3xl bg-white p-4 ring-1 ring-ink/5">
          <p className="text-[11px] uppercase tracking-[0.16em] text-muted">Last 30 days</p>
          <div className="mt-3 flex h-20 items-end gap-[2px]">
            {stats.series.map((point) => (
              <div key={point.date} className="flex flex-1 flex-col justify-end gap-px" title={point.date}>
                <div
                  className="w-full rounded-t bg-brand/80"
                  style={{ height: `${Math.max(2, (point.sent / maxBar) * 52)}px` }}
                />
                <div
                  className="w-full rounded-t bg-forest/70"
                  style={{ height: `${Math.max(point.redeemed ? 2 : 0, (point.redeemed / maxBar) * 28)}px` }}
                />
              </div>
            ))}
          </div>
          <p className="mt-2 text-[11px] text-muted">Brand bars are sends. Forest bars are redemptions.</p>
        </div>
      ) : null}
      {stats?.campaigns?.length ? (
        <div className="mt-4 flex flex-col gap-2 pb-4">
          <p className="text-[11px] uppercase tracking-[0.16em] text-muted">By offer</p>
          {stats.campaigns.map((c) => (
            <div key={c.id} className="rounded-3xl bg-white px-4 py-3 ring-1 ring-ink/5">
              <p className="font-semibold">{c.name}</p>
              <p className="text-xs text-muted">
                {c.sent} sent · {c.delivered} delivered · {c.read} read · {c.redeemed} stamped
              </p>
              <p className="mt-1 text-sm">₹{c.attributed_revenue.toFixed(0)} · {c.redemption_rate}%</p>
            </div>
          ))}
        </div>
      ) : null}
    </div>
  );
}
