"use client";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div
      className="rounded-lg border border-red-900 bg-surface px-6 py-10 text-center"
      role="alert"
    >
      <h1 className="text-base font-semibold text-red-200">
        Something went wrong
      </h1>
      <p className="mx-auto mt-1 max-w-md text-sm text-muted">
        {error.message || "An unexpected error occurred while rendering."}
      </p>
      <button
        type="button"
        onClick={() => reset()}
        className="mt-4 rounded-md border border-border px-4 py-2 text-sm text-text hover:border-secondary"
      >
        Try again
      </button>
    </div>
  );
}
