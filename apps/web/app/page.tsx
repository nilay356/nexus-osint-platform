import Link from "next/link";
import { SearchForm } from "../components/SearchForm";
import { Card, Badge } from "@nexus/ui";

export default function LandingPage() {
  return (
    <div className="space-y-6">
      <section className="rounded-lg border border-border bg-surface p-6 md:p-10">
        <Badge tone="primary">demo mode · synthetic data only</Badge>
        <h1 className="mt-3 max-w-2xl text-2xl font-bold leading-tight md:text-4xl">
          Entity-centric OSINT investigations, without the noise.
        </h1>
        <p className="mt-3 max-w-2xl text-sm text-muted">
          Search entities, map relationships, track watchlists, and export
          audit-trailed reports. This demo runs on fictional fixtures such as{" "}
          <span className="font-mono text-text">example.com</span> and{" "}
          <span className="font-mono text-text">192.0.2.0/24</span> — no live
          collection, no real PII.
        </p>
        <div className="mt-5 max-w-xl">
          <SearchForm />
        </div>
        <div className="mt-4 flex flex-wrap gap-2">
          <Link
            href="/dashboard"
            className="rounded-md bg-primary px-4 py-2 text-sm font-semibold text-[#07090D]"
          >
            Open dashboard
          </Link>
          <Link
            href="/api-docs"
            className="rounded-md border border-border px-4 py-2 text-sm text-text hover:border-secondary"
          >
            Explore API
          </Link>
        </div>
      </section>

      <div className="grid gap-4 md:grid-cols-3">
        <Card title="Search" subtitle="Postgres + OpenSearch demo path">
          <p className="text-sm text-muted">
            Filtered lookup with relevance ranking, suggestions, and saved
            searches.
          </p>
          <Link
            href="/search"
            className="mt-3 inline-block text-sm text-secondary hover:underline"
          >
            Try search →
          </Link>
        </Card>
        <Card title="Graph" subtitle="Depth-capped relationships">
          <p className="text-sm text-muted">
            Two-hop neighborhoods with evidence links and cycle guards.
          </p>
          <Link
            href="/graph"
            className="mt-3 inline-block text-sm text-secondary hover:underline"
          >
            View graph →
          </Link>
        </Card>
        <Card title="Investigations" subtitle="Workspaces with audit trail">
          <p className="text-sm text-muted">
            Collect entities, notes, watchlists, and exports in one place.
          </p>
          <Link
            href="/investigations/demo-inv-001"
            className="mt-3 inline-block text-sm text-secondary hover:underline"
          >
            Open investigation →
          </Link>
        </Card>
      </div>
    </div>
  );
}
