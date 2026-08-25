export function PhoneShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-dvh bg-[#1A1210] md:flex md:items-center md:justify-center md:p-6">
      <div className="relative mx-auto flex h-dvh w-full flex-col overflow-hidden bg-paper text-ink md:h-[min(844px,100dvh)] md:w-[390px] md:rounded-[2rem] md:shadow-[0_40px_90px_rgba(0,0,0,0.55)] md:ring-1 md:ring-white/10">
        <div className="pointer-events-none hidden h-7 shrink-0 items-center justify-between px-6 text-[11px] font-medium text-ink/70 md:flex">
          <span>9:41</span>
          <span className="mx-auto h-3 w-20 rounded-full bg-ink/80" />
          <span>LTE</span>
        </div>
        <div className="flex min-h-0 flex-1 flex-col pt-[env(safe-area-inset-top)]">
          {children}
        </div>
      </div>
    </div>
  );
}
