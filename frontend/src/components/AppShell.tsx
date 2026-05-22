import { Suspense, type ReactNode } from "react";

import { Navbar } from "./Navbar";

type AppShellProps = {
  children: ReactNode;
};

export function AppShell({ children }: AppShellProps) {
  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_top,_rgba(15,118,110,0.08),_transparent_35%),linear-gradient(180deg,_#fffef9,_#f6f3ec)] text-slate-900">
      <div className="mx-auto max-w-7xl px-4 pb-10 pt-6 sm:px-6 lg:px-8">
        <Suspense fallback={<div className="h-[104px] rounded-[28px] border border-white/60 bg-white/85 shadow-soft" />}>
          <Navbar />
        </Suspense>
        <div className="mt-8">{children}</div>
      </div>
    </div>
  );
}
