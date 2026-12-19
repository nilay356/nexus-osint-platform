"use client";

import { useMemo } from "react";
import type { GraphEdge, GraphNode } from "./GraphExplorer";

const COLORS: Record<string, string> = {
  email: "#5EE7FF",
  username: "#B7FF3C",
  domain: "#8EC5FF",
  ip: "#FFC46B",
  url: "#D3A6FF",
  organization: "#7DF0C4",
  source: "#F2F4F8",
};

const W = 640;
const H = 360;

function layout(nodes: GraphNode[]): Map<string, { x: number; y: number }> {
  const pos = new Map<string, { x: number; y: number }>();
  if (nodes.length === 0) return pos;
  const [root, ...rest] = nodes;
  pos.set(root.id, { x: W / 2, y: H / 2 });
  rest.forEach((n, i) => {
    const angle = (2 * Math.PI * i) / Math.max(rest.length, 1) - Math.PI / 2;
    const rx = W * 0.38;
    const ry = H * 0.36;
    pos.set(n.id, { x: W / 2 + rx * Math.cos(angle), y: H / 2 + ry * Math.sin(angle) });
  });
  return pos;
}

export function GraphSvg({
  nodes,
  edges,
  selectedId,
  onSelect,
  onExpand,
}: {
  nodes: GraphNode[];
  edges: GraphEdge[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  onExpand: (id: string) => void;
}) {
  const pos = useMemo(() => layout(nodes), [nodes]);
  const shown = edges.slice(0, 200);

  return (
    <div className="rounded-md border border-border bg-bg p-2">
      <svg role="img" aria-label={`Graph with ${nodes.length} nodes and ${shown.length} edges`} viewBox={`0 0 ${W} ${H}`} className="w-full">
        {shown.map((e) => {
          const a = pos.get(e.source_id);
          const b = pos.get(e.target_id);
          if (!a || !b) return null;
          const mx = (a.x + b.x) / 2;
          const my = (a.y + b.y) / 2;
          return (
            <g key={e.id}>
              <line x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="#334155" strokeWidth={1 + (e.strength ?? 50) / 100} />
              <text x={mx} y={my - 4} textAnchor="middle" fontSize="9" fill="#94A3B8" fontFamily="monospace">
                {e.relation_type}
              </text>
            </g>
          );
        })}
        {nodes.map((n) => {
          const p = pos.get(n.id);
          if (!p) return null;
          const kind = (n.node_type ?? n.type ?? "source").toLowerCase();
          const fill = COLORS[kind] ?? "#F2F4F8";
          const isSel = n.id === selectedId;
          return (
            <g key={n.id} transform={`translate(${p.x},${p.y})`} onClick={() => onSelect(n.id)} onDoubleClick={() => onExpand(n.id)} style={{ cursor: "pointer" }}>
              <title>{`${n.id} · ${kind} · ${n.name}`}</title>
              <circle r={isSel ? 14 : 10} fill={fill} stroke={isSel ? "#F5F7FA" : "none"} strokeWidth={isSel ? 2 : 0} />
              <text y={24} textAnchor="middle" fontSize="10" fill="#F5F7FA" fontFamily="monospace">
                {n.name.length > 28 ? `${n.name.slice(0, 27)}…` : n.name}
              </text>
              <text y={-16} textAnchor="middle" fontSize="8" fill="#94A3B8" fontFamily="monospace">
                {kind}
              </text>
            </g>
          );
        })}
      </svg>
      <p className="px-1 pb-1 text-[11px] text-muted">Click a node to select · double-click to re-root the traversal. Edge labels show canonical types; max 200 edges.</p>
    </div>
  );
}
