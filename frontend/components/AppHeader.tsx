import type { Restaurant } from "@/lib/types";

export function AppHeader({
  title,
  restaurant,
}: {
  title: string;
  restaurant?: Restaurant | null;
}) {
  return (
    <header className="flex shrink-0 items-center gap-3 px-5 pb-3 pt-3">
      <div
        className="flex h-11 w-11 items-center justify-center overflow-hidden rounded-2xl text-sm font-semibold text-white shadow-sm"
        style={{ background: "var(--color-primary)" }}
      >
        {restaurant?.logo_url ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={restaurant.logo_url} alt="" className="h-full w-full object-cover" />
        ) : (
          (restaurant?.name || "R").slice(0, 1).toUpperCase()
        )}
      </div>
      <div className="min-w-0 flex-1">
        <p className="truncate text-[11px] uppercase tracking-[0.18em] text-muted">
          {restaurant?.name || "Retention"}
        </p>
        <h1 className="truncate font-brand text-xl font-semibold leading-tight">{title}</h1>
      </div>
    </header>
  );
}
