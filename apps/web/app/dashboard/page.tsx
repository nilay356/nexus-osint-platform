import Link from "next/link";
import { Card, Badge } from "@nexus/ui";
import { demoEntities } from "@/lib/demo-data";

export const metadata = { title: "Dashboard" };

export default function DashboardPage() {
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-lg font-semibold">Dashboard</h1>
        <p className="text-sm text-muted">
          Operational overview across the synthetic demo corpus.
        </p>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: "Entities", value: String(demoEntities.length), hint: "demo corpus" },
          { label: "High risk (≥60)", value: String(demoEntities.filter((e) => e.riskScore >= 60).length), hint: "risk_score" },
          { label: "Watchlists", value: "2", hint: "daily cadence" },
          { label: "Open investigations", value: "1", hint: "demo-inv-001" },
        ].map((s) => (
          <Card key={s.label} className="!p-4">
            <p className="text-xs uppercase tracking-wide text-muted">{s.label}</p>
            <p className="mt-1 font-mono text-2xl text-text">{s.value}</p>
            <p className="text-xs text-muted">{s.hint}</p>
          </Card>
        ))}
      </div>
      <Card
        title="Recent entities"
        subtitle="Synthetic fixtures only"
        actions={
          <Link href="/search" className="text-sm text-secondary hover:underline">
            View all →
          </Link>
        }
      >
        <ul className="divide-y divide-border">
          {demoEntities.slice(0, 4).map((e) => (
            <li key={e.id} className="flex items-center gap-3 py-2">
              <Badge tone="secondary">{e.type}</Badge>
              <Link
                href={`/entities/${e.id}`}
                className="truncate text-sm text-text hover:text-secondary"
              >
                {e.name}
              </Link>
              <span className="ml-auto font-mono text-xs text-muted">
                risk {e.riskScore}
              </span>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
