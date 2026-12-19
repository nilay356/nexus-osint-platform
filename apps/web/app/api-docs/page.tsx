import { Card, Badge } from "@nexus/ui";

export const metadata = { title: "API docs" };

const ENDPOINTS = [
  { method: "GET", path: "/search?q=&type=&page=", note: "60/min/IP" },
  { method: "GET", path: "/entities/{id}", note: "RBAC analyst+" },
  { method: "GET", path: "/entities/{id}/graph?depth=2", note: "depth ≤ 3" },
  { method: "POST", path: "/export/investigation/{id}", note: "5/hr" },
];

export default function ApiDocsPage() {
  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <h1 className="text-lg font-semibold">API dashboard</h1>
        <Badge tone="secondary">/api/v1</Badge>
      </div>
      <p className="max-w-2xl text-sm text-muted">
        Contract placeholder. Source of truth is{" "}
        <span className="font-mono">packages/contracts/openapi.yaml</span>;
        responses use the <span className="font-mono">{"{ data, meta, error }"}</span>{" "}
        envelope.
      </p>
      <Card title="Key endpoints" subtitle="Auth: Bearer JWT or X-API-Key">
        <ul className="space-y-2">
          {ENDPOINTS.map((e) => (
            <li key={e.path} className="flex flex-wrap items-center gap-2 rounded-md border border-border p-3">
              <Badge tone="primary">{e.method}</Badge>
              <code className="font-mono text-xs text-text">{e.path}</code>
              <span className="ml-auto text-xs text-muted">{e.note}</span>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
