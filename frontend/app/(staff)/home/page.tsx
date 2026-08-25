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
    </div>
  );
}
