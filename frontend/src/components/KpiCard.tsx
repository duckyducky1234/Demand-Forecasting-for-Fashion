import type { LucideIcon } from "lucide-react";

type KpiCardProps = {
  title: string;
  value: string;
  subtitle?: string;
  icon?: LucideIcon;
};

export function KpiCard({ title, value, subtitle, icon: Icon }: KpiCardProps) {
  return (
    <article className="rounded-[24px] border border-white/60 bg-white/90 p-5 shadow-soft">
      <div className="flex items-start justify-between gap-4">
        <div className="space-y-2">
          <p className="text-xs uppercase tracking-[0.24em] text-slate-500">{title}</p>
          <p className="text-3xl font-semibold tracking-tight text-slate-950">{value}</p>
          {subtitle ? <p className="text-sm text-slate-600">{subtitle}</p> : null}
        </div>
        {Icon ? (
          <div className="rounded-2xl bg-brand-ocean/10 p-3 text-brand-ocean">
            <Icon className="h-5 w-5" />
          </div>
        ) : null}
      </div>
    </article>
  );
}
