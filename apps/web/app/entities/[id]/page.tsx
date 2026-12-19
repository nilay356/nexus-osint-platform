import Link from "next/link";
import { notFound } from "next/navigation";
import { Card, Badge, Empty } from "@nexus/ui";
import { demoEntities } from "@/lib/demo-data";

export function generateStaticParams() {
  return demoEntities.map((e) => ({ id: e.id }));
}

export async function generateMetadata({ params }: { params: { id: string } }) {
  const entity = demoEntities.find((e) => e.id === params.id);
  return { title: entity ? `Entity · ${entity.name}` : "Entity not found" };
}

export default function EntityPage({ params }: { params: { id: string } }) {
  const entity = demoEntities.find((e) => e.id === params.id);
  if (!entity) notFound();

  return (
    <div className="space-y-4">
      <nav aria-label="Breadcrumb" className="text-xs text-muted">
        <Link href="/search" className="hover:text-text">
          Search
        </Link>
        <span aria-hidden="true"> / </span>
        <span aria-current="page">{entity.name}</span>
      </nav>
      <div className="flex flex-wrap items-center gap-2">
        <h1 className="font-mono text-lg font-semibold">{entity.name}</h1>
        <Badge tone="secondary">{entity.type}</Badge>
        <Badge tone={entity.riskScore >= 60 ? "danger" : "default"}>
          risk {entity.riskScore}
        </Badge>
      </div>
      <p className="max-w-2xl text-sm text-muted">{entity.description}</p>
      <div className="grid gap-4 md:grid-cols-2">
        <Card title="Observations" subtitle="Each row links to a source">
          <ul className="space-y-2 text-sm">
            <li className="rounded-md border border-border p-3">
              <p>Synthetic DNS fixture points at 192.0.2.44.</p>
              <p className="mt-1 text-xs text-muted">
                Source: demo-dns · reliability 80 · confidence 70
              </p>
            </li>
            <li className="rounded-md border border-border p-3">
              <p>Synthetic certificate observed for demo host.</p>
              <p className="mt-1 text-xs text-muted">
                Source: demo-cert · reliability 75 · confidence 60
              </p>
            </li>
          </ul>
        </Card>
        <Card title="Relationships" subtitle="Depth capped at 3">
          <p className="text-sm text-muted">
            Demo edge: <span className="font-mono">{entity.name}</span> →{" "}
            <span className="font-mono">Example Org Ltd (demo)</span> (
            <span className="font-mono">affiliated</span>).
          </p>
          <Link
            href="/graph"
            className="mt-3 inline-block text-sm text-secondary hover:underline"
          >
            Open in graph →
          </Link>
        </Card>
      </div>
      {entity.tags.length === 0 && (
        <Empty title="No tags" body="This entity has no tags yet." />
      )}
    </div>
  );
}
