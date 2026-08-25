"use client";

import { createContext, useContext, useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";

import { TabBar } from "@/components/TabBar";
import { api } from "@/lib/api";
import { applyTheme } from "@/lib/theme";
import type { Me } from "@/lib/types";

const Ctx = createContext<{ me: Me | null; refresh: () => Promise<void> }>({
  me: null,
  refresh: async () => undefined,
});

export function useMe() {
  return useContext(Ctx);
}

export function StaffProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const path = usePathname();
  const [me, setMe] = useState<Me | null>(null);
  const [ready, setReady] = useState(false);

  async function refresh() {
    const data = await api<Me>("/api/v1/auth/me");
    setMe(data);
    applyTheme(data.restaurant);
  }

  useEffect(() => {
    refresh()
      .catch(() => router.replace("/login"))
      .finally(() => setReady(true));
  }, [path]);

  if (!ready || !me) {
    return <div className="flex flex-1 items-center justify-center text-sm text-muted">Opening the pass…</div>;
  }

  return (
    <Ctx.Provider value={{ me, refresh }}>
      <div className="flex min-h-0 flex-1 flex-col">
        <div className="min-h-0 flex-1 overflow-y-auto">{children}</div>
        <TabBar />
      </div>
    </Ctx.Provider>
  );
}
