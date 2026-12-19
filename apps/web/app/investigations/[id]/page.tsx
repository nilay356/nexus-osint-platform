import Link from "next/link";
import { Card, Badge } from "@nexus/ui";
import { InvestigationNoteForm } from "@/components/forms";

export const metadata = { title: "Investigation" };

const NOTES = [
  { author: "demo-analyst", at: "2026-10-01", body: "Seeded investigation with two demo entities. All fixtures synthetic." },
  { author: "demo-analyst", at: "2026-10-03", body: "Graph edge verified against demo-dns source (reliability 80)." },
];

export default function InvestigationPage({
  params,
}: {
  params: { id: string };
}) {
  return (
    <div className="space-y-4">
      <nav aria-label="Breadcrumb" className="text-xs text-muted">
        <Link href="/dashboard" className="hover:text-text">
          Dashboard
        </Link>
        <span aria-hidden="true"> / </span>
        <span aria-current="page">{params.id}</span>
      </nav>
      <div className="flex flex-wrap items-center gap-2">
        <h1 className="text-lg font-semibold">
          Demo investigation <span className="font-mono">{params.id}</span>
        </h1>
        <Badge tone="primary">open</Badge>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <Card title="Linked entities" subtitle="investigation_entities">
          <ul className="space-y-2 text-sm">
            <li>
              <Link href="/entities/ent-demo-001" className="text-secondary hover:underline">
                login-portal.example.com
              </Link>
              <p className="text-xs text-muted">note: possible phishing fixture</p>
            </li>
            <li>
              <Link href="/entities/ent-demo-002" className="text-secondary hover:underline">
                192.0.2.44
              </Link>
              <p className="text-xs text-muted">note: resolution target</p>
            </li>
          </ul>
        </Card>
        <Card title="Notes" subtitle="Audit-trailed collaboration">
          <ul className="space-y-3">
            {NOTES.map((n, i) => (
              <li key={i} className="rounded-md border border-border p-3">
                <p className="text-sm">{n.body}</p>
                <p className="mt-1 font-mono text-[11px] text-muted">
                  {n.author} · {n.at}
                </p>
              </li>
            ))}
          </ul>
          <InvestigationNoteForm />
        </Card>
      </div>
    </div>
  );
}
