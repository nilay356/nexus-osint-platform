export default function GlobalLoading() {
  return (
    <div className="py-16" role="status" aria-live="polite">
      <div className="flex items-center gap-2 text-sm text-muted">
        <span className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-muted border-t-primary" />
        <span>Loading workspace…</span>
      </div>
      <div className="mt-4 space-y-2" aria-hidden="true">
        {[1, 2, 3].map((i) => (
          <div
            key={i}
            className="h-12 animate-pulse rounded-lg border border-border bg-surface"
          />
        ))}
      </div>
    </div>
  );
}
