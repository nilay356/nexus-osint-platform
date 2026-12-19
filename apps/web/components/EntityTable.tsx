import { demoEntities } from "@/lib/demo-data";
import { Badge } from "@nexus/ui";

/**
 * Map legacy frontend demo IDs (`ent-demo-001`) onto the backend corpus
 * namespace (`ent-001`) so deep links resolve against the live API.
 * IDs already in backend form pass through unchanged.
 */
export function toLiveEntityId(demoId: string): string {
  return demoId.replace(/^ent-demo-/, "ent-");
}

export function EntityTable({ query }: { query: string }) {
  const q = query.trim().toLowerCase();
  const rows = q
    ? demoEntities.filter(
        (e) =>
          e.name.toLowerCase().includes(q) ||
          e.type.includes(q) ||
          e.tags.some((t) => t.includes(q)),
      )
    : demoEntities;

  if (rows.length === 0) {
    return (
      <div className="rounded-lg border border-dashed border-border bg-surface px-6 py-10 text-center">
        <p className="text-sm font-semibold">No demo results for “{query}”</p>
        <p className="mx-auto mt-1 max-w-md text-xs text-muted">
          Try “example”, “192.0.2”, “breach”, or clear the query to browse the
          synthetic corpus.
        </p>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-border">
      <table className="nexus-table w-full border-collapse bg-surface">
        <caption className="sr-only">Demo entity results</caption>
        <thead>
          <tr>
            <th scope="col">Name</th>
            <th scope="col">Type</th>
            <th scope="col">Risk</th>
            <th scope="col">Tags</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((e) => (
            <tr key={e.id}>
              <td>
                <a
                  href={`/entities/${toLiveEntityId(e.id)}`}
                  className="text-secondary hover:underline"
                >
                  {e.name}
                </a>
                <p className="mt-0.5 max-w-md truncate text-xs text-muted">
                  {e.description}
                </p>
              </td>
              <td>
                <Badge tone="secondary">{e.type}</Badge>
              </td>
              <td className="font-mono">{e.riskScore}</td>
              <td className="font-mono text-xs text-muted">
                {e.tags.join(", ")}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
