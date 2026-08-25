"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { api } from "@/lib/api";
import type { Me } from "@/lib/types";

export default function RegisterPage() {
  const router = useRouter();
  const [form, setForm] = useState({
    restaurant_name: "",
    tagline: "",
    business_phone: "",
    email: "",
    password: "",
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api<Me>("/api/v1/auth/register", {
        method: "POST",
        body: JSON.stringify(form),
      });
      router.replace("/home");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not register");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-1 flex-col overflow-y-auto px-6 py-8">
      <p className="text-[11px] uppercase tracking-[0.22em] text-muted">New restaurant</p>
      <h1 className="mt-2 font-brand text-3xl font-semibold">Set the table.</h1>
      <form onSubmit={onSubmit} className="mt-6 flex flex-col gap-3">
        {(
          [
            ["restaurant_name", "Restaurant name", "text"],
            ["tagline", "Tagline (optional)", "text"],
            ["business_phone", "WhatsApp / business phone", "tel"],
            ["email", "Owner email", "email"],
            ["password", "Password", "password"],
          ] as const
        ).map(([key, label, type]) => (
          <label key={key} className="text-xs font-medium text-muted">
            {label}
            <input
              className="mt-1 w-full rounded-2xl border border-ink/10 bg-white px-4 py-3.5 text-base outline-none focus:ring-2 focus:ring-brand/40"
              type={type}
              value={form[key]}
              onChange={(e) => setForm({ ...form, [key]: e.target.value })}
              required={key !== "tagline"}
              minLength={key === "password" ? 8 : undefined}
            />
          </label>
        ))}
        {error ? <p className="text-sm text-red-700">{error}</p> : null}
        <button disabled={busy} className="mt-2 min-h-12 rounded-2xl bg-brand font-semibold text-white" type="submit">
          {busy ? "Creating…" : "Create restaurant"}
        </button>
        <Link href="/login" className="py-3 text-center text-sm text-forest">
          Already have an account
        </Link>
      </form>
    </div>
  );
}
