"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { AppHeader } from "@/components/AppHeader";
import { useMe } from "@/components/StaffProvider";
import { api } from "@/lib/api";
import type { Customer } from "@/lib/types";

export default function CustomersPage() {
  const { me } = useMe();
  const [q, setQ] = useState("");
  const [items, setItems] = useState<Customer[]>([]);
  const [total, setTotal] = useState(0);

  async function load(search = q) {
    const params = new URLSearchParams();
    if (search) params.set("q", search);
    const data = await api<{ total: number; items: Customer[] }>(`/api/v1/customers?${params}`);
    setItems(data.items);
    setTotal(data.total);
  }

  useEffect(() => {
    load("").catch(() => undefined);
  }, []);

  return (
    <div className="screen">
      <AppHeader title="Guests" restaurant={me?.restaurant} />
      <form
        className="mb-3"
        onSubmit={(e) => {
          e.preventDefault();
          load().catch(() => undefined);
        }}
      >
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search name or phone"
          className="min-h-12 w-full rounded-2xl border border-ink/10 bg-white px-4 text-base outline-none"
        />
      </form>
      <p className="mb-2 text-xs text-muted">{total} in the book</p>
      <div className="flex flex-col gap-2">
        {items.map((c) => (
          <Link
            key={c.id}
            href={`/customers/${c.id}`}
            className="rounded-3xl bg-white px-4 py-3 shadow-sm ring-1 ring-ink/5"
          >
            <div className="flex items-center justify-between gap-3">
              <div className="min-w-0">
                <p className="truncate font-semibold">{c.name}</p>
                <p className="text-sm text-muted">{c.phone}</p>
              </div>
              <div className="text-right text-xs text-muted">
                <p>{c.visit_count} visits</p>
                <p className={c.consent ? "text-forest" : "text-red-700"}>{c.consent ? "WhatsApp on" : "No consent"}</p>
              </div>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
