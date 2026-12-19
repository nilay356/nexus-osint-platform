"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { apiFetch } from "../../lib/api-client";
import { GraphSvg } from "./GraphSvg";
import { Timeline } from "./Timeline";

export type GraphNode = {
  id: string;
  type?: string;
  node_type?: string;
  name: string;
  risk_score?: number;
  description?: string;
};

export type GraphEdge = {
  id: string;
  source_id: string;
  target_id: string;
  relation_type: string;
  strength?: number;
  evidence?: string | null;
};

export type TimelineItem = {
  kind: string;
  id: string;
  content?: string;
  source_id?: string;
  confidence?: number;
  observed_at?: string;
  created_at?: string;
};

/** Static demo fallback so the route builds/renders without the API.
 * Node IDs mirror the backend demo corpus (`ent-001…`) so fallback selections
 * still resolve against the live API when it comes back. Synthetic fixtures only. */
export const DEMO_GRAPH: { nodes: GraphNode[]; edges: GraphEdge[] } = {
  nodes: [
    { id: "ent-001", node_type: "domain", type: "domain", name: "login.example.com" },
    { id: "ent-003", node_type: "ip", type: "ip", name: "192.0.2.10" },
    { id: "ent-006", node_type: "person", type: "person", name: "Alex Demo" },
    { id: "ent-007", node_type: "organization", type: "organization", name: "Example Holdings Ltd" },
    { id: "ent-008", node_type: "social", type: "social", name: "@demo_researcher" },
    { id: "ent-009", node_type: "breach", type: "breach", name: "ExampleBreach-2024-demo" },
    { id: "ent-010", node_type: "certificate", type: "certificate", name: "login.example.com cert" },
  ],
  edges: [
    { id: "de-1", source_id: "ent-001", target_id: "ent-003", relation_type: "points_to", strength: 90, evidence: "Demo DNS A record" },
    { id: "de-2", source_id: "ent-006", target_id: "ent-007", relation_type: "affiliated", strength: 60, evidence: "Demo employment fixture" },
    { id: "de-3", source_id: "ent-010", target_id: "ent-001", relation_type: "related", strength: 95, evidence: "Demo cert SAN" },
    { id: "de-4", source_id: "ent-008", target_id: "ent-009", relation_type: "related", strength: 55, evidence: "Demo breach mention" },
    { id: "de-5", source_id: "ent-003", target_id: "ent-007", relation_type: "related", strength: 70, evidence: "Demo hosting fixture" },
  ],
};

const DEMO_TIMELINE: TimelineItem[] = [
  { kind: "observation", id: "dt-1", content: "Domain login.example.com registered via Example Registrar.", source_id: "src-whois", confidence: 80, observed_at: "2026-09-20T10:00:00Z" },
  { kind: "observation", id: "dt-2", content: "Domain resolves to 192.0.2.10 (demo DNS).", source_id: "src-dns", confidence: 90, observed_at: "2026-09-21T10:00:00Z" },
  { kind: "observation", id: "dt-3", content: "Credential set linked to analyst@example.com (redacted).", source_id: "src-breach", confidence: 70, observed_at: "2026-09-22T10:00:00Z" },
];

export function GraphExplorer() {
  const [entityId, setEntityId] = useState("ent-001");
  const [depth, setDepth] = useState(2);
  const [nodes, setNodes] = useState<GraphNode[]>(DEMO_GRAPH.nodes);
  const [edges, setEdges] = useState<GraphEdge[]>(DEMO_GRAPH.edges);
  const [items, setItems] = useState<TimelineItem[]>(DEMO_TIMELINE);
  const [status, setStatus] = useState("demo data (API unreachable — showing static fallback)");
  const [selected, setSelected] = useState<string | null>(null);

  const load = useCallback(async (id: string, d: number) => {
    const capped = Math.max(1, Math.min(3, d));
    try {
      const g = await apiFetch<{ data: { nodes: GraphNode[]; edges: GraphEdge[] } }>(
        `/entities/${encodeURIComponent(id)}/graph?depth=${capped}`,
      );
      setNodes(g.data.nodes);
      setEdges(g.data.edges.slice(0, 200));
      setStatus(`live API · depth ${capped} · ${g.data.nodes.length} nodes / ${g.data.edges.length} edges`);
    } catch {
      setNodes(DEMO_GRAPH.nodes);
      setEdges(DEMO_GRAPH.edges);
      setStatus("demo data (API unreachable — showing static fallback)");
    }
    try {
      const t = await apiFetch<{ data: { items: TimelineItem[] } }>(
        `/entities/${encodeURIComponent(id)}/timeline?limit=50`,
      );
      setItems(t.data.items);
    } catch {
      setItems(DEMO_TIMELINE);
    }
  }, []);

  useEffect(() => {
    load(entityId, depth);
  }, [entityId, depth, load]);

  const selectedNode = useMemo(() => nodes.find((n) => n.id === selected) ?? null, [nodes, selected]);

  return (
    <div className="space-y-4">
      <form
        className="flex flex-wrap items-center gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          load(entityId, depth);
        }}
      >
        <label className="text-xs text-muted">
          Entity ID
          <input
            value={entityId}
            onChange={(e) => setEntityId(e.target.value)}
            className="ml-2 rounded border border-border bg-bg px-2 py-1 font-mono text-xs text-text"
          />
        </label>
        <label className="text-xs text-muted">
          Depth (≤ 3)
          <input
            type="range"
            min={1}
            max={3}
            step={1}
            value={depth}
            onChange={(e) => setDepth(Number(e.target.value))}
            className="mx-2 align-middle"
            aria-label="Graph traversal depth"
          />
          <span className="font-mono text-text">{depth}</span>
        </label>
        <button type="submit" className="rounded border border-border px-3 py-1 text-xs">
          Reload
        </button>
        <span className="text-xs text-muted" role="status">{status}</span>
      </form>

      <GraphSvg nodes={nodes} edges={edges} selectedId={selected} onSelect={(id) => setSelected(id)} onExpand={(id) => setEntityId(id)} />

      {selectedNode && (
        <p className="text-xs text-muted">
          Selected <span className="font-mono text-text">{selectedNode.id}</span> ({selectedNode.node_type ?? selectedNode.type}) —{" "}
          {selectedNode.name}
        </p>
      )}

      <Timeline items={items} />
    </div>
  );
}
