type ErrorStateProps = {
  message: string;
  compact?: boolean;
};

export function ErrorState({ message, compact = false }: ErrorStateProps) {
  return (
    <div
      className={`rounded-2xl border border-rose-200 bg-rose-50 text-rose-800 ${
        compact ? "px-4 py-5" : "px-5 py-6"
      }`}
    >
      <p className="text-sm font-medium">{message}</p>
      <p className="mt-2 text-xs text-rose-700">python -m uvicorn src.api.main:app --reload</p>
    </div>
  );
}
