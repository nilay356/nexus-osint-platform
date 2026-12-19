"""Synthetic demo corpus. RFC5737 / example.* ONLY. No real PII."""
from __future__ import annotations

DEMO_SOURCES = [
    {"id": "src-whois", "name": "Demo WHOIS", "url": "https://whois.example.com", "kind": "whois", "reliability": 80, "meta": {}},
    {"id": "src-dns", "name": "Demo DNS", "url": "https://dns.example.com", "kind": "dns", "reliability": 85, "meta": {}},
    {"id": "src-breach", "name": "Demo Breach Feed", "url": "https://breach.example.com", "kind": "breach", "reliability": 70, "meta": {}},
    {"id": "src-cert", "name": "Demo CT Log", "url": "https://ct.example.com", "kind": "cert", "reliability": 90, "meta": {}},
    {"id": "src-manual", "name": "Analyst Note", "url": None, "kind": "manual", "reliability": 60, "meta": {}},
]

DEMO_ENTITIES = [
    {"id": "ent-001", "type": "domain", "name": "login.example.com", "description": "Demo phishing-like domain under test", "risk_score": 72, "tags": ["demo", "phishing"], "meta": {"registrar": "Example Registrar"}},
    {"id": "ent-002", "type": "domain", "name": "portal.example.com", "description": "Demo corporate portal", "risk_score": 20, "tags": ["demo"], "meta": {}},
    {"id": "ent-003", "type": "ip", "name": "192.0.2.10", "description": "Demo host (TEST-NET-1)", "risk_score": 65, "tags": ["demo", "hosting"], "meta": {"asn": "AS64496"}},
    {"id": "ent-004", "type": "ip", "name": "198.51.100.23", "description": "Demo mail relay (TEST-NET-2)", "risk_score": 40, "tags": ["demo", "mail"], "meta": {}},
    {"id": "ent-005", "type": "ip", "name": "203.0.113.45", "description": "Demo exit node (TEST-NET-3)", "risk_score": 81, "tags": ["demo", "tor"], "meta": {}},
    {"id": "ent-006", "type": "person", "name": "Alex Demo", "description": "Synthetic persona for UI tests", "risk_score": 35, "tags": ["demo"], "meta": {"handle": "@alexdemo"}},
    {"id": "ent-007", "type": "organization", "name": "Example Holdings Ltd", "description": "Synthetic org fixture", "risk_score": 15, "tags": ["demo"], "meta": {}},
    {"id": "ent-008", "type": "social", "name": "@demo_researcher", "description": "Synthetic social fixture", "risk_score": 25, "tags": ["demo", "osint"], "meta": {"platform": "example-social"}},
    {"id": "ent-009", "type": "breach", "name": "ExampleBreach-2024-demo", "description": "Synthetic breach fixture (redacted)", "risk_score": 90, "tags": ["demo", "breach"], "meta": {"records": 1200}},
    {"id": "ent-010", "type": "certificate", "name": "login.example.com cert", "description": "Demo CT-log certificate", "risk_score": 30, "tags": ["demo", "tls"], "meta": {"issuer": "Example CA"}},
    {"id": "ent-011", "type": "domain", "name": "cdn-assets.example.com", "description": "Demo CDN fixture", "risk_score": 10, "tags": ["demo", "cdn"], "meta": {}},
    {"id": "ent-012", "type": "organization", "name": "Demo Research Lab", "description": "Synthetic research org", "risk_score": 5, "tags": ["demo"], "meta": {}},
]

DEMO_OBSERVATIONS = [
    {"id": "obs-001", "entity_id": "ent-001", "source_id": "src-whois", "content": "Domain login.example.com registered via Example Registrar.", "confidence": 80, "meta": {}},
    {"id": "obs-002", "entity_id": "ent-001", "source_id": "src-dns", "content": "login.example.com resolves to 192.0.2.10 (demo).", "confidence": 90, "meta": {}},
    {"id": "obs-003", "entity_id": "ent-003", "source_id": "src-dns", "content": "PTR record points to host-10.example.com.", "confidence": 75, "meta": {}},
    {"id": "obs-004", "entity_id": "ent-009", "source_id": "src-breach", "content": "Redacted credential set linked to demo persona; raw PII withheld.", "confidence": 70, "meta": {}},
    {"id": "obs-005", "entity_id": "ent-010", "source_id": "src-cert", "content": "Certificate issued for login.example.com by Example CA.", "confidence": 95, "meta": {}},
]

DEMO_RELATIONSHIPS = [
    {"id": "rel-001", "source_id": "ent-001", "target_id": "ent-003", "relation_type": "points_to", "strength": 90, "evidence": "Demo DNS A record"},
    {"id": "rel-002", "source_id": "ent-006", "target_id": "ent-007", "relation_type": "affiliated", "strength": 60, "evidence": "Demo employment fixture"},
    {"id": "rel-003", "source_id": "ent-010", "target_id": "ent-001", "relation_type": "related", "strength": 95, "evidence": "Demo cert SAN"},
]
