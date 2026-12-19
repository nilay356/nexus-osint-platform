import { Suspense } from "react";
import { SearchForm } from "@/components/SearchForm";
import { EntityTable } from "@/components/EntityTable";
import { Spinner } from "@nexus/ui";

export const metadata = { title: "Search" };

export default function SearchPage({
  searchParams,
}: {
  searchParams: { q?: string };
}) {
  const q = searchParams.q ?? "";
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-lg font-semibold">Search</h1>
        <p className="text-sm text-muted">
          Dual-path demo: filtered lookup over a synthetic corpus. Try{" "}
          <span className="font-mono">“example”</span> or{" "}
          <span className="font-mono">“192.0.2”</span>.
        </p>
      </div>
      <Suspense fallback={<Spinner label="Preparing search…" />}>
        <SearchForm initial={q} />
      </Suspense>
      <Suspense fallback={<Spinner label="Searching demo corpus…" />}>
        <EntityTable query={q} />
      </Suspense>
    </div>
  );
}
