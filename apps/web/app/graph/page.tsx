import { Badge, Card } from "@nexus/ui";
import { GraphExplorer } from "../../components/graph/GraphExplorer";
import { EDGE_TYPES, NODE_TYPES } from "../../components/graph/constants";

export const metadata = { title: "Graph" };

export default function GraphPage() {
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <h1 className="text-lg font-semibold">Graph</h1>
        <Badge tone="secondary">depth ≤ 3</Badge>
        <Badge tone="default">max 200 edges</Badge>
        <Badge tone="default">cycle guard</Badge>
      </div>
      <p className="max-w-2xl text-sm text-muted">
        Node types: {NODE_TYPES.join(" · ")}. Edge types: {EDGE_TYPES.join(" · ")}. Traversal is depth-capped with a
        visited-set cycle guard and per-edge dedupe.
      </p>
      <Card title="Neighborhood" subtitle="live API with static demo fallback">
        <GraphExplorer />
      </Card>
    </div>
  );
}
