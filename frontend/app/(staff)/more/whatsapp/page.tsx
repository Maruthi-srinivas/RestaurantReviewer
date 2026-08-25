"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";

import { AppHeader } from "@/components/AppHeader";
import { useMe } from "@/components/StaffProvider";
import { api } from "@/lib/api";
import type { Restaurant } from "@/lib/types";

export default function WhatsAppPage() {
  const { me, refresh } = useMe();
  const connected = Boolean(me?.restaurant.whatsapp_connected);
  const [form, setForm] = useState({
    whatsapp_account_id: me?.restaurant.whatsapp_account_id || "",
    whatsapp_phone_number_id: me?.restaurant.whatsapp_phone_number_id || "",
    whatsapp_access_token: "",
  });
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setMessage("");
    setError("");
    try {
      const body: Record<string, string | null> = {
        whatsapp_account_id: form.whatsapp_account_id || null,
        whatsapp_phone_number_id: form.whatsapp_phone_number_id || null,
      };
      if (form.whatsapp_access_token) body.whatsapp_access_token = form.whatsapp_access_token;
      const updated = await api<Restaurant>("/api/v1/restaurants/me", {
        method: "PATCH",
        body: JSON.stringify(body),
      });
      await refresh();
      setForm({ ...form, whatsapp_access_token: "" });
      setMessage(updated.whatsapp_connected ? "Connected. Offers will send from this number." : "Saved. Add a token to go live.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save");
    } finally {
      setBusy(false);
    }
  }

  async function disconnect() {
    setBusy(true);
    setError("");
    try {
      await api<Restaurant>("/api/v1/restaurants/me", {
        method: "PATCH",
        body: JSON.stringify({
          whatsapp_access_token: "",
          whatsapp_phone_number_id: null,
        }),
      });
      await refresh();
      setForm({ whatsapp_account_id: form.whatsapp_account_id, whatsapp_phone_number_id: "", whatsapp_access_token: "" });
      setMessage("Disconnected. Campaigns will use the local mock.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not disconnect");
    } finally {
      setBusy(false);
    }
  }

  async function testSend() {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await api("/api/v1/restaurants/me/whatsapp/test", { method: "POST" });
      setMessage("Test template sent to the restaurant number.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Test send failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="screen">
      <AppHeader title="WhatsApp" restaurant={me?.restaurant} />
      <Link href="/more" className="mb-3 text-sm text-forest">
        ← More
      </Link>
      <div className={`mb-4 rounded-3xl p-4 text-sm ${connected ? "bg-forest text-white" : "bg-white ring-1 ring-ink/5"}`}>
        {connected
          ? `Live. Messages send from ${me?.restaurant.business_phone}.`
          : "Not connected. Campaigns still run locally as a mock — nothing leaves this machine."}
      </div>
      <form onSubmit={onSubmit} className="flex flex-col gap-3 pb-8">
        <label className="text-xs text-muted">
          WABA id
          <input
            className="mt-1 min-h-12 w-full rounded-2xl border border-ink/10 bg-white px-4"
            value={form.whatsapp_account_id}
            onChange={(e) => setForm({ ...form, whatsapp_account_id: e.target.value })}
            placeholder="WhatsApp Business Account ID"
          />
        </label>
        <label className="text-xs text-muted">
          Phone number id
          <input
            className="mt-1 min-h-12 w-full rounded-2xl border border-ink/10 bg-white px-4"
            value={form.whatsapp_phone_number_id}
            onChange={(e) => setForm({ ...form, whatsapp_phone_number_id: e.target.value })}
            placeholder="Meta phone number ID"
          />
        </label>
        <label className="text-xs text-muted">
          Access token
          <input
            type="password"
            autoComplete="off"
            className="mt-1 min-h-12 w-full rounded-2xl border border-ink/10 bg-white px-4"
            value={form.whatsapp_access_token}
            onChange={(e) => setForm({ ...form, whatsapp_access_token: e.target.value })}
            placeholder={connected ? "Leave blank to keep current token" : "Paste token — never shown again"}
          />
        </label>
        <button disabled={busy} className="mt-2 min-h-12 rounded-2xl bg-brand font-semibold text-white" type="submit">
          {busy ? "Saving…" : "Save connection"}
        </button>
        {connected ? (
          <>
            <button
              type="button"
              disabled={busy}
              onClick={testSend}
              className="min-h-12 rounded-2xl bg-forest font-semibold text-white"
            >
              Send test
            </button>
            <button type="button" disabled={busy} onClick={disconnect} className="min-h-12 rounded-2xl bg-ink/5 font-medium">
              Disconnect
            </button>
          </>
        ) : null}
        {message ? <p className="text-sm text-forest">{message}</p> : null}
        {error ? <p className="text-sm text-red-700">{error}</p> : null}
      </form>
    </div>
  );
}
