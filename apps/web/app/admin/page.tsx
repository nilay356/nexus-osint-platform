import { Card, Badge } from "@nexus/ui";

export const metadata = { title: "Admin" };

export default function AdminPage() {
  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <h1 className="text-lg font-semibold">Admin</h1>
        <Badge tone="danger">admin only</Badge>
      </div>
      <p className="text-sm text-muted">
        Audit logs, users, and API keys. Demo placeholder with static rows.
      </p>
      <Card title="Recent audit events" subtitle="append-only · demo rows">
        <div className="overflow-x-auto">
          <table className="nexus-table w-full border-collapse">
            <caption className="sr-only">Demo audit log</caption>
            <thead>
              <tr>
                <th scope="col">Action</th>
                <th scope="col">Resource</th>
                <th scope="col">Actor</th>
              </tr>
            </thead>
            <tbody className="font-mono text-xs">
              <tr><td>search.create</td><td>q=example</td><td>demo-analyst</td></tr>
              <tr><td>entity.view</td><td>ent-demo-001</td><td>demo-analyst</td></tr>
              <tr><td>export.request</td><td>demo-inv-001</td><td>demo-analyst</td></tr>
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
