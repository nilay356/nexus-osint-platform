import * as React from "react";

export interface FieldProps
  extends React.InputHTMLAttributes<HTMLInputElement> {
  label: string;
  hint?: string;
  error?: string;
}

export function Field({ label, hint, error, id, ...rest }: FieldProps) {
  const inputId = id ?? `field-${label.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`;
  return (
    <div>
      <label htmlFor={inputId} className="nexus-label">
        {label}
      </label>
      <input
        id={inputId}
        className="nexus-input"
        aria-invalid={Boolean(error)}
        aria-describedby={hint || error ? `${inputId}-meta` : undefined}
        {...rest}
      />
      {(hint || error) && (
        <p
          id={`${inputId}-meta`}
          className={`mt-1 text-xs ${error ? "text-red-300" : "text-muted"}`}
          role={error ? "alert" : undefined}
        >
          {error ?? hint}
        </p>
      )}
    </div>
  );
}

export function Spinner({ label = "Loading…" }: { label?: string }) {
  return (
    <div
      className="flex items-center gap-2 text-sm text-muted"
      role="status"
      aria-live="polite"
    >
      <span className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-muted border-t-primary" />
      <span>{label}</span>
    </div>
  );
}

export function Empty({
  title,
  body,
  action,
}: {
  title: string;
  body?: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="rounded-lg border border-dashed border-border bg-surface px-6 py-10 text-center">
      <p className="text-sm font-semibold text-text">{title}</p>
      {body && <p className="mx-auto mt-1 max-w-md text-xs text-muted">{body}</p>}
      {action && <div className="mt-4 flex justify-center">{action}</div>}
    </div>
  );
}

export function ErrorState({
  title = "Something went wrong",
  body = "Try again. If the problem persists, contact an administrator.",
  onRetry,
}: {
  title?: string;
  body?: string;
  onRetry?: () => void;
}) {
  return (
    <div
      className="rounded-lg border border-red-900 bg-surface px-6 py-8 text-center"
      role="alert"
    >
      <p className="text-sm font-semibold text-red-200">{title}</p>
      <p className="mx-auto mt-1 max-w-md text-xs text-muted">{body}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-4 rounded-md border border-border px-3 py-1.5 text-xs text-text hover:border-secondary"
        >
          Retry
        </button>
      )}
    </div>
  );
}
