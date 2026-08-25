"use client";

import { useEffect, useState } from "react";

import { AppHeader } from "@/components/AppHeader";
import { useMe } from "@/components/StaffProvider";
import { api } from "@/lib/api";
import type { Campaign, CampaignMessage, CampaignRun, CampaignRunResult } from "@/lib/types";

const RULE_COPY: Record<string, string> = {
  lapsed_30: "Quiet for 30 days",
  birthday: "Birthday window",
  high_spender: "High spenders",
  frequent: "Regulars",
  weekend: "Friday for weekend guests",
};

export default function CampaignsPage() {
  const { me } = useMe();
  const connected = Boolean(me?.restaurant.whatsapp_connected);
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [messages, setMessages] = useState<CampaignMessage[]>([]);
  const [runs, setRuns] = useState<CampaignRun[]>([]);
  const [editing, setEditing] = useState<string | null>(null);
  const [offer, setOffer] = useState("");
  const [busy, setBusy] = useState(false);
  const [runNote, setRunNote] = useState("");

  async function load() {
    const [c, m, r] = await Promise.all([
      api<Campaign[]>("/api/v1/campaigns"),
      api<CampaignMessage[]>("/api/v1/campaigns/messages"),
      api<CampaignRun[]>("/api/v1/campaigns/runs"),
    ]);
    setCampaigns(c);
    setMessages(m);
    setRuns(r);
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

  async function saveOffer(c: Campaign) {
    setBusy(true);
    try {
      await api(`/api/v1/campaigns/${c.id}`, {
        method: "PATCH",
        body: JSON.stringify({ offer }),
      });
      setEditing(null);
      await load();
    } finally {
      setBusy(false);
    }
  }

  async function sendNow() {
    setBusy(true);
    setRunNote("");
    try {
      const result = await api<CampaignRunResult>("/api/v1/campaigns/run", { method: "POST" });
      setRunNote(`${result.sent} sent · ${result.skipped} skipped · ${result.failed} failed`);
      await load();
    } catch (err) {
      setRunNote(err instanceof Error ? err.message : "Send failed");
    } finally {
      setBusy(false);
    }
  }

  const last = runs[0];

  return (
    <div className="screen">
      <AppHeader title="Offers" restaurant={me?.restaurant} />
      <p className="mb-3 text-sm text-muted">
        Five house rules. {connected ? `Live from ${me?.restaurant.business_phone}.` : `Mock send from ${me?.restaurant.business_phone}.`}
      </p>
      <button
        disabled={busy}
        onClick={sendNow}
        className="mb-4 min-h-12 w-full rounded-2xl bg-brand font-semibold text-white"
      >
        {busy ? "Running…" : "Send now"}
      </button>
      {runNote ? <p className="mb-3 text-sm text-forest">{runNote}</p> : null}
      {last ? (
        <p className="mb-4 text-xs text-muted">
          Last {last.trigger} run: {last.sent} sent · {last.skipped} skipped · {last.failed} failed
        </p>
      ) : null}
      <div className="flex flex-col gap-3">
        {campaigns.map((c) => (
          <div key={c.id} className="rounded-3xl bg-white p-4 text-left ring-1 ring-ink/5">
            <div className="flex items-start justify-between gap-3">
              <button onClick={() => toggle(c)} className="flex-1 text-left">
                <p className="font-semibold">{c.name}</p>
                <p className="text-xs text-muted">{RULE_COPY[c.rule_type] || c.rule_type}</p>
                <p className="mt-1 text-sm">{c.offer}</p>
                <p className="mt-2 text-xs text-muted">
                  {c.sent_count} sent · {c.redeemed_count} redeemed
                </p>
              </button>
              <span
                className={`rounded-full px-3 py-1 text-xs font-semibold ${
                  c.is_active ? "bg-forest text-white" : "bg-ink/10 text-muted"
                }`}
              >
                {c.is_active ? "On" : "Off"}
              </span>
            </div>
            {editing === c.id ? (
              <div className="mt-3 flex flex-col gap-2">
                <textarea
                  className="min-h-20 w-full rounded-2xl border border-ink/10 px-3 py-2 text-sm"
                  value={offer}
                  onChange={(e) => setOffer(e.target.value)}
                />
                <div className="flex gap-2">
                  <button
                    disabled={busy}
                    onClick={() => saveOffer(c)}
                    className="min-h-11 flex-1 rounded-2xl bg-brand text-sm font-semibold text-white"
                  >
                    Save offer
                  </button>
                  <button onClick={() => setEditing(null)} className="min-h-11 flex-1 rounded-2xl bg-ink/5 text-sm">
                    Cancel
                  </button>
                </div>
              </div>
            ) : (
              <button
                onClick={() => {
                  setEditing(c.id);
                  setOffer(c.offer);
                }}
                className="mt-3 text-sm text-forest"
              >
                Edit offer
              </button>
            )}
          </div>
        ))}
      </div>
      <h2 className="mb-2 mt-6 text-xs uppercase tracking-[0.16em] text-muted">
        {connected ? "Recent WhatsApp" : "Recent mock WhatsApp"}
      </h2>
      <div className="flex flex-col gap-2 pb-4">
        {messages.map((m) => (
          <div key={m.id} className="rounded-2xl bg-white px-4 py-3 text-sm ring-1 ring-ink/5">
            <p className="font-medium">{m.customer_name}</p>
            <p className="text-muted">
              {m.campaign_name} · {m.status}
              {m.provider === "meta" ? " · live" : ""}
            </p>
            {m.error_message ? <p className="mt-1 text-xs text-red-700">{m.error_message}</p> : null}
          </div>
        ))}
        {messages.length === 0 ? <p className="text-sm text-muted">No sends yet. Tap Send now.</p> : null}
      </div>
    </div>
  );
}
