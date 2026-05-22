"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { LayoutDashboard, LineChart, MessageSquareMore, Package2, Sparkles } from "lucide-react";

import { useLanguage } from "../lib/api-hooks";
import { t } from "../lib/i18n";

const navigation = [
  { href: "/", labelKey: "nav.overview", icon: LayoutDashboard },
  { href: "/products", labelKey: "nav.products", icon: Package2 },
  { href: "/forecast", labelKey: "nav.forecast", icon: LineChart },
  { href: "/insights", labelKey: "nav.insights", icon: Sparkles },
  { href: "/chatbot", labelKey: "nav.chatbot", icon: MessageSquareMore }
] as const;

export function Navbar() {
  const pathname = usePathname();
  const language = useLanguage();

  return (
    <header className="rounded-[28px] border border-white/60 bg-white/85 px-4 py-4 shadow-soft backdrop-blur md:px-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <p className="text-xs uppercase tracking-[0.35em] text-brand-ocean">{t(language, "brand.badge")}</p>
          <p className="mt-2 text-xl font-semibold tracking-tight text-slate-950">{t(language, "brand.title")}</p>
        </div>
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center">
          <nav className="flex flex-wrap gap-2">
            {navigation.map((item) => {
              const Icon = item.icon;
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`inline-flex items-center gap-2 rounded-full px-4 py-2 text-sm font-medium transition ${
                    active
                      ? "bg-brand-ocean text-white shadow-sm"
                      : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  {t(language, item.labelKey)}
                </Link>
              );
            })}
          </nav>
        </div>
      </div>
    </header>
  );
}
