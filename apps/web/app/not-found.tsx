import Link from "next/link";

export default function NotFound() {
  return (
    <div className="rounded-lg border border-dashed border-border bg-surface px-6 py-16 text-center">
      <p className="font-mono text-xs uppercase tracking-widest text-muted">
        404
      </p>
      <h1 className="mt-2 text-lg font-semibold">Page not found</h1>
      <p className="mx-auto mt-1 max-w-md text-sm text-muted">
        The route you requested does not exist in this demo workspace.
      </p>
      <Link
        href="/dashboard"
        className="mt-4 inline-block rounded-md bg-primary px-4 py-2 text-sm font-semibold text-[#07090D]"
      >
        Back to dashboard
      </Link>
    </div>
  );
}
