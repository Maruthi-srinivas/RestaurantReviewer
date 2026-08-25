"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";

import { AppHeader } from "@/components/AppHeader";
import { useMe } from "@/components/StaffProvider";
import { api } from "@/lib/api";
import type { CustomerDetail } from "@/lib/types";

export default function CustomerDetailPage() {
  const { me } = useMe();
  const params = useParams<{ id: string }>();
  const [customer, setCustomer] = useState<CustomerDetail | null>(null);

  useEffect(() => {
    api<CustomerDetail>(`/api/v1/customers/${params.id}`).then(setCustomer).catch(() => undefined);
  }, [params.id]);

  if (!customer) return <div className="p-6 text-sm text-muted">Loading guest…</div>;

  return (
    <div className="screen">
      <AppHeader title={customer.name} restaurant={me?.restaurant} />
      <Link href="/customers" className="mb-3 text-sm text-forest">
        ← All guests
      </Link>
      <div className="rounded-3xl bg-white p-4 ring-1 ring-ink/5">
        <p className="text-sm">{customer.phone}</p>
        <p className="mt-1 text-sm text-muted">{customer.favorite_dish || "No favourite yet"}</p>
        <p className="mt-1 text-sm text-muted">Birthday {customer.birthday || "—"} · via {customer.source}</p>
        <p className="mt-2 text-sm font-medium">₹{customer.total_spend.toFixed(0)} lifetime · {customer.visit_count} visits</p>
      </div>
      <h2 className="mb-2 mt-5 text-xs uppercase tracking-[0.16em] text-muted">Visits</h2>
      <div className="flex flex-col gap-2">
        {customer.visits.map((v) => (
          <div key={v.id} className="rounded-2xl bg-white px-4 py-3 text-sm ring-1 ring-ink/5">
            <div className="flex justify-between">
              <span>{v.visit_date}</span>
              <span className="font-semibold">₹{Number(v.amount).toFixed(0)}</span>
            </div>
            {Array.isArray(v.items) ? <p className="mt-1 text-muted">{v.items.join(", ")}</p> : null}
          </div>
        ))}
        {customer.visits.length === 0 ? <p className="text-sm text-muted">No visits on file.</p> : null}
      </div>
    </div>
  );
}
