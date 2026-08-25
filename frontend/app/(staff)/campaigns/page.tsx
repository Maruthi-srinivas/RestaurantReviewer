"use client";

import { useEffect, useState } from "react";

import { AppHeader } from "@/components/AppHeader";
import { useMe } from "@/components/StaffProvider";
import { api } from "@/lib/api";
import type { Campaign, CampaignMessage } from "@/lib/types";

const RULE_COPY: Record<string, string> = {
  lapsed_30: "Quiet for 30 days",
  birthday: "Birthday window",
  high_spender: "High spenders",
  frequent: "Regulars",
  weekend: "Friday for weekend guests",
};

export default function CampaignsPage() {
  const { me } = useMe();
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [messages, setMessages] = useState<CampaignMessage[]>([]);

  async function load() {
    const [c, m] = await Promise.all([
      api<Campaign[]>("/api/v1/campaigns"),
      api<CampaignMessage[]>("/api/v1/campaigns/messages"),
    ]);
    setCampaigns(c);
    setMessages(m);
  }

  useEffect(() => {
    load().catch(() => undefined);
  }, []);

  async function toggle(c: Campaign) {
    await api(`/api/v1/campaigns/${c.id}`, {
      method: "PATCH",
      body: JSON.stringify({ is_active: !c.is_active }),
    });
    await load();
  }

  return (
    <div className="screen">
      <AppHeader title="Offers" restaurant={me?.restaurant} />
      <p className="mb-4 text-sm text-muted">Five house rules. Messages send from {me?.restaurant.business_phone}.</p>
      <div className="flex flex-col gap-3">
        {campaigns.map((c) => (
          <button
            key={c.id}
            onClick={() => toggle(c)}
            className="rounded-3xl bg-white p-4 text-left ring-1 ring-ink/5"
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="font-semibold">{c.name}</p>
                <p className="text-xs text-muted">{RULE_COPY[c.rule_type] || c.rule_type}</p>
                <p className="mt-1 text-sm">{c.offer}</p>
                <p className="mt-2 text-xs text-muted">
                  {c.sent_count} sent · {c.redeemed_count} redeemed
                </p>
              </div>
              <span
                className={`rounded-full px-3 py-1 text-xs font-semibold ${
                  c.is_active ? "bg-forest text-white" : "bg-ink/10 text-muted"
                }`}
              >
                {c.is_active ? "On" : "Off"}
              </span>
            </div>
          </button>
        ))}
      </div>
      <h2 className="mb-2 mt-6 text-xs uppercase tracking-[0.16em] text-muted">Recent mock WhatsApp</h2>
      <div className="flex flex-col gap-2 pb-4">
        {messages.map((m) => (
          <div key={m.id} className="rounded-2xl bg-white px-4 py-3 text-sm ring-1 ring-ink/5">
            <p className="font-medium">{m.customer_name}</p>
            <p className="text-muted">{m.campaign_name} · {m.status}</p>
          </div>
        ))}
        {messages.length === 0 ? <p className="text-sm text-muted">No sends yet. Run the campaign worker once.</p> : null}
      </div>
    </div>
  );
}
