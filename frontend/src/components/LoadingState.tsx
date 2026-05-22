type LoadingStateProps = {
  label: string;
  compact?: boolean;
};

export function LoadingState({ label, compact = false }: LoadingStateProps) {
  return (
    <div
      className={`flex items-center justify-center gap-3 rounded-2xl border border-dashed border-slate-200 bg-slate-50 text-slate-600 ${
        compact ? "px-4 py-6" : "px-6 py-10"
      }`}
    >
      <span className="h-3 w-3 animate-pulse rounded-full bg-brand-ocean" />
      <span className="text-sm">{label}</span>
    </div>
  );
}
