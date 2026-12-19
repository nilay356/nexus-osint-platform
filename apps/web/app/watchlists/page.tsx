import { Card, Badge, Empty } from "@nexus/ui";

export const metadata = { title: "Watchlists" };

export default function WatchlistsPage() {
  return (
    <div className="space-y-4">
      <h1 className="text-lg font-semibold">Watchlists</h1>
      <p className="text-sm text-muted">
        Cadence checks enqueue worker jobs. Demo shows static state.
      </p>
      <div className="grid gap-4 md:grid-cols-2">
        <Card
          title="Demo phishing watch"
          subtitle="daily · 2 items · enabled"
          actions={<Badge tone="primary">enabled</Badge>}
        >
          <ul className="space-y-1 font-mono text-sm">
            <li>login-portal.example.com</li>
            <li>192.0.2.44</li>
          </ul>
        </Card>
        <Card
          title="Demo cert watch"
          subtitle="weekly · 0 items · paused"
          actions={<Badge tone="default">paused</Badge>}
        >
          <Empty
            title="No items"
            body="Add an entity to start receiving demo notifications."
          />
        </Card>
      </div>
    </div>
  );
}
