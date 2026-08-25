"use client";

import Link from "next/link";

import { AppHeader } from "@/components/AppHeader";
import { useMe } from "@/components/StaffProvider";

export default function QrPage() {
  const { me } = useMe();
  const joinUrl = typeof window !== "undefined" ? `${window.location.origin}/r/${me?.restaurant.slug}` : "";

  return (
    <div className="screen">
      <AppHeader title="Table QR" restaurant={me?.restaurant} />
      <Link href="/more" className="mb-3 text-sm text-forest">
        ← More
      </Link>
      <p className="mb-4 text-sm text-muted">Guests scan this to join WhatsApp offers. Print it for tables and receipts.</p>
      <div className="rounded-3xl bg-white p-5 text-center ring-1 ring-ink/5">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src="/api/v1/restaurants/me/qr" alt="Join QR" className="mx-auto w-56" />
        <p className="mt-3 break-all text-xs text-muted">{joinUrl}</p>
        <a
          href="/api/v1/restaurants/me/qr"
          download={`${me?.restaurant.slug || "restaurant"}-qr.png`}
          className="mt-4 inline-flex min-h-12 items-center rounded-2xl bg-brand px-5 font-semibold text-white"
        >
          Download PNG
        </a>
      </div>
    </div>
  );
}
