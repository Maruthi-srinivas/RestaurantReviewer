"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";

import { AppHeader } from "@/components/AppHeader";
import { useMe } from "@/components/StaffProvider";
import { api } from "@/lib/api";
import type { ImportJob } from "@/lib/types";

export default function ImportPage() {
  const { me } = useMe();
  const [jobs, setJobs] = useState<ImportJob[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    setJobs(await api<ImportJob[]>("/api/v1/imports"));
  }

  useEffect(() => {
    load().catch(() => undefined);
  }, []);

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const input = e.currentTarget.elements.namedItem("file") as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      const body = new FormData();
      body.append("file", file);
      const job = await api<ImportJob>("/api/v1/imports", { method: "POST", body });
      setJobs((prev) => [job, ...prev]);
      const timer = setInterval(async () => {
        const fresh = await api<ImportJob>(`/api/v1/imports/${job.id}`);
        setJobs((prev) => prev.map((j) => (j.id === fresh.id ? fresh : j)));
        if (fresh.status === "completed" || fresh.status === "failed") clearInterval(timer);
      }, 1200);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setBusy(false);
      input.value = "";
    }
  }

  return (
    <div className="screen">
      <AppHeader title="Import" restaurant={me?.restaurant} />
      <Link href="/more" className="mb-3 text-sm text-forest">
        ← More
      </Link>
      <p className="mb-4 text-sm text-muted">Export guests from the POS, then drop the file here. Duplicates merge on phone.</p>
      <form onSubmit={onSubmit} className="rounded-3xl bg-white p-4 ring-1 ring-ink/5">
        <input name="file" type="file" accept=".csv,.xlsx,.xls" className="w-full text-sm" required />
        <button disabled={busy} className="mt-3 min-h-12 w-full rounded-2xl bg-brand font-semibold text-white" type="submit">
          {busy ? "Uploading…" : "Upload file"}
        </button>
      </form>
      {error ? <p className="mt-3 text-sm text-red-700">{error}</p> : null}
      <div className="mt-5 flex flex-col gap-2">
        {jobs.map((j) => (
          <div key={j.id} className="rounded-2xl bg-white px-4 py-3 text-sm ring-1 ring-ink/5">
            <p className="font-medium">{j.filename}</p>
            <p className="text-muted">{j.status}</p>
            {j.stats?.error ? <p className="text-red-700">{j.stats.error}</p> : null}
            {j.stats && j.status === "completed" ? (
              <p className="text-muted">
                {j.stats.created || 0} new · {j.stats.updated || 0} merged · {j.stats.errors || 0} row errors
              </p>
            ) : null}
          </div>
        ))}
      </div>
    </div>
  );
}
