export interface DemoEntity {
  id: string;
  type: "person" | "domain" | "ip" | "organization" | "social" | "breach" | "certificate";
  name: string;
  riskScore: number;
  tags: string[];
  description: string;
}

/** Synthetic demo corpus only — RFC5737 / example.com fixtures. */
export const demoEntities: DemoEntity[] = [
  {
    id: "ent-demo-001",
    type: "domain",
    name: "login-portal.example.com",
    riskScore: 72,
    tags: ["phishing-suspect", "demo"],
    description: "Synthetic domain fixture for demo search and graph views.",
  },
  {
    id: "ent-demo-002",
    type: "ip",
    name: "192.0.2.44",
    riskScore: 41,
    tags: ["demo", "rfc5737"],
    description: "Documentation IP used as a placeholder observation target.",
  },
  {
    id: "ent-demo-003",
    type: "person",
    name: "Alex Rivera (demo)",
    riskScore: 18,
    tags: ["demo"],
    description: "Fictional analyst-created entity for investigation workflows.",
  },
  {
    id: "ent-demo-004",
    type: "breach",
    name: "ExampleBreach-2024 (demo)",
    riskScore: 63,
    tags: ["breach", "demo"],
    description: "Synthetic breach fixture with redacted demo records.",
  },
  {
    id: "ent-demo-005",
    type: "organization",
    name: "Example Org Ltd (demo)",
    riskScore: 25,
    tags: ["org", "demo"],
    description: "Fictional organization for relationship graph demos.",
  },
  {
    id: "ent-demo-006",
    type: "certificate",
    name: "203.0.113.10 cert (demo)",
    riskScore: 35,
    tags: ["cert", "demo"],
    description: "Synthetic certificate observation fixture.",
  },
];

export function searchDemoEntities(q: string): DemoEntity[] {
  const needle = q.trim().toLowerCase();
  if (!needle) return demoEntities;
  return demoEntities.filter(
    (e) =>
      e.name.toLowerCase().includes(needle) ||
      e.type.includes(needle) ||
      e.tags.some((t) => t.includes(needle)),
  );
}
