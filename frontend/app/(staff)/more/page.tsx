"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";

import { AppHeader } from "@/components/AppHeader";
import { useMe } from "@/components/StaffProvider";
import { api } from "@/lib/api";

const LINKS = [
  { href: "/more/import", title: "Import guests", hint: "CSV or Excel from your POS" },
  { href: "/more/qr", title: "Table QR", hint: "Print for receipts and tables" },
  { href: "/more/whatsapp", title: "WhatsApp", hint: "Connect the restaurant number" },
  { href: "/more/coupons", title: "Redemptions", hint: "Live, stamped, and expired codes" },
  { href: "/more/settings", title: "House style", hint: "Logo, colours, timezone, quiet hours" },
];

export default function MorePage() {
  const { me } = useMe();
  const router = useRouter();

  async function logout() {
    await api("/api/v1/auth/logout", { method: "POST" });
    router.replace("/login");
  }

  return (
    <div className="screen">
      <AppHeader title="More" restaurant={me?.restaurant} />
      <div className="flex flex-col gap-2">
        {LINKS.map((l) => (
          <Link key={l.href} href={l.href} className="rounded-3xl bg-white px-4 py-4 ring-1 ring-ink/5">
            <p className="font-semibold">{l.title}</p>
            <p className="text-sm text-muted">{l.hint}</p>
          </Link>
        ))}
      </div>
      <p className="mt-6 text-sm text-muted">{me?.user.email}</p>
      <button onClick={logout} className="mt-3 min-h-12 rounded-2xl bg-ink/5 font-medium">
        Sign out
      </button>
    </div>
  );
}
