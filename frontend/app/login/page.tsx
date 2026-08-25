"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { api } from "@/lib/api";
import type { Me } from "@/lib/types";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("owner@demo.local");
  const [password, setPassword] = useState("DemoOwner123!");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api<Me>("/api/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      router.replace("/home");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not sign in");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-1 flex-col justify-between px-6 py-8">
      <div>
        <p className="text-[11px] uppercase tracking-[0.22em] text-muted">Staff pass</p>
        <h1 className="mt-2 font-brand text-3xl font-semibold leading-tight">Welcome back to the table.</h1>
        <p className="mt-3 text-sm text-muted">Offers go out from your restaurant number — never a generic one.</p>
      </div>
      <form onSubmit={onSubmit} className="flex flex-col gap-3">
        <label className="text-xs font-medium text-muted">
          Email
          <input
            className="mt-1 w-full rounded-2xl border border-ink/10 bg-white px-4 py-3.5 text-base outline-none focus:ring-2 focus:ring-brand/40"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </label>
        <label className="text-xs font-medium text-muted">
          Password
          <input
            className="mt-1 w-full rounded-2xl border border-ink/10 bg-white px-4 py-3.5 text-base outline-none focus:ring-2 focus:ring-brand/40"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>
        {error ? <p className="text-sm text-red-700">{error}</p> : null}
        <button
          disabled={busy}
          className="mt-2 min-h-12 rounded-2xl bg-brand text-base font-semibold text-white disabled:opacity-60"
          type="submit"
        >
          {busy ? "Signing in…" : "Open dashboard"}
        </button>
        <Link href="/register" className="py-3 text-center text-sm text-forest">
          New restaurant? Create an account
        </Link>
      </form>
    </div>
  );
}
