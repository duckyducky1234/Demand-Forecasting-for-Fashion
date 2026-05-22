type EmptyStateProps = {
  message: string;
  compact?: boolean;
};

export function EmptyState({ message, compact = false }: EmptyStateProps) {
  return (
    <div
      className={`rounded-2xl border border-dashed border-slate-200 bg-slate-50 text-slate-500 ${
        compact ? "px-4 py-6" : "px-6 py-10"
      }`}
    >
      <p className="text-sm">{message}</p>
    </div>
  );
}
