#!/usr/bin/env python3
"""NEXUS demo seeder — SYNTHETIC DATA ONLY (db-agent lane).

Allowed demo values (ARCHITECTURE.md section 1, DEMO_MODE.md):
  - hostnames: *.example.com, *.example.org, *.example.net
  - IPv4: 192.0.2.0/24, 198.51.100.0/24, 203.0.113.0/24 (RFC 5737 TEST-NET)
  - emails: *@example.com / *@example.org / *@example.net

Demo guard:
  - Refuses to run unless DEMO_MODE=true, or --force-live-ack is passed
    (which still seeds the SAME synthetic fixture and logs a warning).
  - Every hostname / IP / email in the fixture is validated against the
    allowlist before any write; violations abort with exit code 2.
  - No network access, no live collectors, no real PII.

Outputs:
  - infra/seed/demo_data.json  (canonical fixture)
  - infra/seed/seed.sql         (PostgreSQL INSERTs, idempotent via ON CONFLICT DO NOTHING)
  - optional: --sqlite PATH loads the fixture into a SQLite file (stdlib
    sqlite3; for local dev/tests without Postgres).

Usage:
    DEMO_MODE=true python infra/seed/seed_demo.py [--sqlite dev.db]
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import os
import re
import sqlite3
import sys
import uuid

SEED_DIR = os.path.dirname(os.path.abspath(__file__))

# ----------------------------------------------------------------------------
# Demo-guard allowlist
# ----------------------------------------------------------------------------

ALLOWED_HOST_SUFFIXES = (".example.com", ".example.org", ".example.net")
ALLOWED_EMAIL_RE = re.compile(
    r"^[^@\s]+@([^@\s]+\.)?example\.(com|org|net)$", re.IGNORECASE
)
ALLOWED_NETS = [
    ipaddress.ip_network("192.0.2.0/24"),
    ipaddress.ip_network("198.51.100.0/24"),
    ipaddress.ip_network("203.0.113.0/24"),
]
HOST_RE = re.compile(r"\b([A-Za-z0-9][A-Za-z0-9.-]*\.[A-Za-z]{2,})\b")
IP_RE = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b")
EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")

# Real-looking fixtures that must NEVER appear in demo data.
BLOCKED_RE = re.compile(
    r"\b\d{3}-\d{2}-\d{4}\b|\bgmail\.com\b|\byahoo\.com\b|\boutlook\.com\b",
    re.IGNORECASE,
)


def _is_allowed_host(host: str) -> bool:
    h = host.lower().rstrip(".")
    return h in ("example.com", "example.org", "example.net") or h.endswith(
        ALLOWED_HOST_SUFFIXES
    )


def _is_allowed_ip(value: str) -> bool:
    try:
        ip = ipaddress.ip_address(value)
    except ValueError:
        return False
    return any(ip in net for net in ALLOWED_NETS)


def _is_allowed_email(value: str) -> bool:
    return bool(ALLOWED_EMAIL_RE.match(value))


def demo_guard(obj: object, path: str = "$") -> list[str]:
    """Recursively validate every string in the fixture. Returns violations."""
    violations: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            violations += demo_guard(v, f"{path}.{k}")
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            violations += demo_guard(v, f"{path}[{i}]")
    elif isinstance(obj, str):
        if BLOCKED_RE.search(obj):
            violations.append(f"{path}: blocked pattern in {obj!r}")
        for m in EMAIL_RE.finditer(obj):
            if not _is_allowed_email(m.group(0)):
                violations.append(f"{path}: non-demo email {m.group(0)!r}")
        for m in IP_RE.finditer(obj):
            if not _is_allowed_ip(m.group(0)):
                violations.append(f"{path}: non-demo IP {m.group(0)!r}")
        for m in HOST_RE.finditer(obj):
            host = m.group(1)
            # Skip strings already classified as email host or IP.
            if "@" in obj or host.replace(".", "").isdigit():
                continue
            if not _is_allowed_host(host):
                violations.append(f"{path}: non-demo hostname {host!r}")
    return violations


def check_demo_mode(force_live_ack: bool) -> None:
    demo = os.getenv("DEMO_MODE", "").lower() == "true"
    if demo:
        return
    if force_live_ack:
        print(
            "WARNING: --force-live-ack given without DEMO_MODE=true; "
            "seeding SYNTHETIC fixture anyway. No live data is collected.",
            file=sys.stderr,
        )
        return
    print(
        "REFUSED: demo seed requires DEMO_MODE=true "
        "(or --force-live-ack, synthetic-only).",
        file=sys.stderr,
    )
    sys.exit(1)


# ----------------------------------------------------------------------------
# Synthetic fixture (deterministic UUIDs via uuid5 for idempotent re-seeds)
# ----------------------------------------------------------------------------

def _uid(*parts: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "nexus-demo:" + ":".join(parts)))


def build_fixture() -> dict:
    analyst_id = _uid("user", "analyst")
    admin_id = _uid("user", "admin")
    src_dns = _uid("source", "demo-dns")
    src_whois = _uid("source", "demo-whois")
    src_breach = _uid("source", "demo-breach")
    src_manual = _uid("source", "demo-manual")

    ent_web = _uid("entity", "web-example")
    ent_ip = _uid("entity", "ip-192-0-2-1")
    ent_org = _uid("entity", "org-example")
    ent_person = _uid("entity", "person-jdoe")
    ent_breach = _uid("entity", "breach-example")

    inv_id = _uid("investigation", "demo-phishing-lookalike")
    wl_id = _uid("watchlist", "demo-brand-watch")

    return {
        "users": [
            {
                "id": admin_id, "email": "admin@example.com",
                "password_hash": "DEMO-NOT-A-REAL-HASH",
                "full_name": "Demo Admin", "role": "admin", "is_active": True,
            },
            {
                "id": analyst_id, "email": "analyst@example.com",
                "password_hash": "DEMO-NOT-A-REAL-HASH",
                "full_name": "Demo Analyst", "role": "analyst",
                "is_active": True,
            },
        ],
        "sources": [
            {"id": src_dns, "name": "Demo DNS", "url": "https://example.com/dns",
             "kind": "dns", "reliability": 80, "meta": {}},
            {"id": src_whois, "name": "Demo WHOIS",
             "url": "https://example.com/whois", "kind": "whois",
             "reliability": 70, "meta": {}},
            {"id": src_breach, "name": "Demo Breach Corpus",
             "url": "https://example.org/breaches", "kind": "breach",
             "reliability": 60, "meta": {}},
            {"id": src_manual, "name": "Manual (analyst)",
             "url": None, "kind": "manual", "reliability": 50, "meta": {}},
        ],
        "entities": [
            {"id": ent_web, "type": "domain", "name": "portal.example.com",
             "normalized_name": "portal.example.com",
             "description": "Demo customer portal (synthetic)",
             "risk_score": 35, "tags": ["demo", "web"],
             "meta": {"asn": "AS64496"}, "created_by": analyst_id,
             "deleted_at": None},
            {"id": ent_ip, "type": "ip", "name": "192.0.2.1",
             "normalized_name": "192.0.2.1",
             "description": "Demo host (TEST-NET-1)", "risk_score": 55,
             "tags": ["demo", "infra"], "meta": {"ptr": "host1.example.com"},
             "created_by": analyst_id, "deleted_at": None},
            {"id": ent_org, "type": "organization", "name": "Example Org",
             "normalized_name": "example org",
             "description": "Demo organization", "risk_score": 10,
             "tags": ["demo"], "meta": {"domain": "example.org"},
             "created_by": analyst_id, "deleted_at": None},
            {"id": ent_person, "type": "person", "name": "J. Doe",
             "normalized_name": "j. doe",
             "description": "Synthetic persona for UI demos",
             "risk_score": 20, "tags": ["demo", "persona"],
             "meta": {"email": "user@example.com"}, "created_by": analyst_id,
             "deleted_at": None},
            {"id": ent_breach, "type": "breach", "name": "ExampleBreach-2026",
             "normalized_name": "examplebreach-2026",
             "description": "Synthetic breach fixture", "risk_score": 75,
             "tags": ["demo", "breach"],
             "meta": {"source": "breach.example.net"}, "created_by": admin_id,
             "deleted_at": None},
            {"id": _uid("entity", "retired"), "type": "domain",
             "name": "old.example.net", "normalized_name": "old.example.net",
             "description": "Soft-deleted demo row", "risk_score": 5,
             "tags": ["demo"], "meta": {}, "created_by": analyst_id,
             "deleted_at": "2026-01-02T00:00:00+00:00"},
        ],
        "observations": [
            {"id": _uid("obs", "1"), "entity_id": ent_web,
             "source_id": src_dns,
             "content": "portal.example.com resolves to 192.0.2.1 (demo)",
             "confidence": 90, "meta": {}},
            {"id": _uid("obs", "2"), "entity_id": ent_ip,
             "source_id": src_dns,
             "content": "198.51.100.1 seen in same demo ASN as 192.0.2.1",
             "confidence": 70, "meta": {}},
            {"id": _uid("obs", "3"), "entity_id": ent_person,
             "source_id": src_manual,
             "content": "Contact user@example.com linked to Example Org (demo)",
             "confidence": 60, "meta": {}},
            {"id": _uid("obs", "4"), "entity_id": ent_breach,
             "source_id": src_breach,
             "content": "203.0.113.1 appears in synthetic breach sample",
             "confidence": 65, "meta": {}},
        ],
        "relationships": [
            {"id": _uid("rel", "1"), "source_id": ent_web,
             "target_id": ent_ip, "relation_type": "points_to",
             "strength": 85, "evidence": "Demo DNS fixture",
             "created_by": analyst_id},
            {"id": _uid("rel", "2"), "source_id": ent_person,
             "target_id": ent_org, "relation_type": "affiliated",
             "strength": 60, "evidence": "Demo HR fixture",
             "created_by": analyst_id},
        ],
        "investigations": [
            {"id": inv_id, "title": "Demo: lookalike domain review",
             "description": "Synthetic investigation for UI demos",
             "status": "open", "owner_id": analyst_id,
             "collaborators": [], "is_shared": True}
        ],
        "investigation_entities": [
            {"id": _uid("ie", "1"), "investigation_id": inv_id,
             "entity_id": ent_web, "note": "Primary demo indicator",
             "added_by": analyst_id}
        ],
        "saved_searches": [
            {"id": _uid("ss", "1"), "user_id": analyst_id,
             "query": "portal.example.com", "filters": {"type": "domain"},
             "notify": True}
        ],
        "watchlists": [
            {"id": wl_id, "user_id": analyst_id, "name": "Demo brand watch",
             "description": "Synthetic watchlist", "cadence": "daily",
             "enabled": True, "webhook_url": None}
        ],
        "watchlist_items": [
            {"id": _uid("wi", "1"), "watchlist_id": wl_id,
             "entity_id": ent_web, "threshold": 30,
             "last_notified_at": None}
        ],
        "notifications": [
            {"id": _uid("n", "1"), "user_id": analyst_id, "kind": "system",
             "title": "Welcome to the NEXUS demo",
             "body": "Synthetic notification; no real data.",
             "ref_type": None, "ref_id": None, "is_read": False}
        ],
    }


# ----------------------------------------------------------------------------
# Writers
# ----------------------------------------------------------------------------

def _sql_str(v: object) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, (dict, list)):
        return "'" + json.dumps(v).replace("'", "''") + "'::jsonb"
    return "'" + str(v).replace("'", "''") + "'"


def write_json(fixture: dict) -> str:
    path = os.path.join(SEED_DIR, "demo_data.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(fixture, fh, indent=2)
    return path


def write_sql(fixture: dict) -> str:
    path = os.path.join(SEED_DIR, "seed.sql")
    cols_rows: dict[str, tuple[list[str], list[dict]]] = {
        t: (list(rows[0].keys()), rows)
        for t, rows in fixture.items() if rows
    }
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("-- NEXUS demo seed (SYNTHETIC ONLY). Generated by seed_demo.py\n")
        for table, (cols, rows) in cols_rows.items():
            collist = ", ".join(cols)
            for row in rows:
                fh.write(
                    f"INSERT INTO {table} ({collist}) VALUES "
                    f"({', '.join(_sql_str(row[c]) for c in cols)}) "
                    "ON CONFLICT DO NOTHING;\n"
                )
    return path


SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL,
 password_hash TEXT NOT NULL, full_name TEXT, role TEXT NOT NULL DEFAULT 'analyst',
 is_active INTEGER DEFAULT 1, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 updated_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS sources(id TEXT PRIMARY KEY, name TEXT NOT NULL, url TEXT,
 kind TEXT, reliability INTEGER, last_checked_at TEXT, meta TEXT DEFAULT '{}',
 created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS entities(id TEXT PRIMARY KEY, type TEXT NOT NULL, name TEXT NOT NULL,
 normalized_name TEXT NOT NULL, description TEXT, risk_score INTEGER, tags TEXT DEFAULT '[]',
 meta TEXT DEFAULT '{}', created_by TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 updated_at TEXT DEFAULT CURRENT_TIMESTAMP, deleted_at TEXT);
CREATE TABLE IF NOT EXISTS observations(id TEXT PRIMARY KEY, entity_id TEXT NOT NULL,
 source_id TEXT NOT NULL, content TEXT NOT NULL, observed_at TEXT, confidence INTEGER,
 meta TEXT DEFAULT '{}', created_by TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS relationships(id TEXT PRIMARY KEY, source_id TEXT NOT NULL,
 target_id TEXT NOT NULL, relation_type TEXT NOT NULL DEFAULT 'related', strength INTEGER,
 evidence TEXT, created_by TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(source_id, target_id, relation_type), CHECK(source_id != target_id));
CREATE TABLE IF NOT EXISTS investigations(id TEXT PRIMARY KEY, title TEXT NOT NULL,
 description TEXT, status TEXT NOT NULL DEFAULT 'open', owner_id TEXT NOT NULL,
 collaborators TEXT DEFAULT '[]', is_shared INTEGER DEFAULT 0,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS investigation_entities(id TEXT PRIMARY KEY, investigation_id TEXT NOT NULL,
 entity_id TEXT NOT NULL, note TEXT, added_by TEXT, added_at TEXT DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(investigation_id, entity_id));
CREATE TABLE IF NOT EXISTS saved_searches(id TEXT PRIMARY KEY, user_id TEXT NOT NULL,
 query TEXT NOT NULL, filters TEXT DEFAULT '{}', notify INTEGER DEFAULT 0,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS watchlists(id TEXT PRIMARY KEY, user_id TEXT NOT NULL, name TEXT NOT NULL,
 description TEXT, cadence TEXT NOT NULL DEFAULT 'daily', enabled INTEGER DEFAULT 1,
 webhook_url TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 updated_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS watchlist_items(id TEXT PRIMARY KEY, watchlist_id TEXT NOT NULL,
 entity_id TEXT NOT NULL, threshold INTEGER DEFAULT 0, last_notified_at TEXT,
 UNIQUE(watchlist_id, entity_id));
CREATE TABLE IF NOT EXISTS notifications(id TEXT PRIMARY KEY, user_id TEXT NOT NULL,
 kind TEXT NOT NULL DEFAULT 'system', title TEXT, body TEXT, ref_type TEXT, ref_id TEXT,
 is_read INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
"""


def load_sqlite(fixture: dict, path: str) -> str:
    con = sqlite3.connect(path)
    con.executescript(SQLITE_SCHEMA)
    for table, rows in fixture.items():
        if table == "sessions" or table == "api_keys" or table == "audit_logs":
            continue  # no demo rows for secrets / append-only log
        if not rows:
            continue
        cols = list(rows[0].keys())
        for row in rows:
            vals = [
                json.dumps(v) if isinstance(v, (dict, list))
                else (int(v) if isinstance(v, bool) else v)
                for v in (row[c] for c in cols)
            ]
            con.execute(
                f"INSERT OR IGNORE INTO {table} "
                f"({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                vals,
            )
    con.commit()
    con.close()
    return path


def main() -> None:
    ap = argparse.ArgumentParser(description="NEXUS synthetic demo seeder")
    ap.add_argument("--force-live-ack", action="store_true",
                    help="acknowledge DEMO_MODE!=true; still seeds synthetic only")
    ap.add_argument("--sqlite", metavar="PATH", default=None,
                    help="also load fixture into a SQLite file (dev/tests)")
    args = ap.parse_args()

    check_demo_mode(args.force_live_ack)
    fixture = build_fixture()

    violations = demo_guard(fixture)
    if violations:
        print("DEMO-GUARD FAIL:", file=sys.stderr)
        for v in violations:
            print(f"  - {v}", file=sys.stderr)
        sys.exit(2)

    json_path = write_json(fixture)
    sql_path = write_sql(fixture)
    counts = {t: len(r) for t, r in fixture.items()}
    print(f"demo-guard OK; wrote {json_path} and {sql_path} {counts}")
    if args.sqlite:
        out = load_sqlite(fixture, args.sqlite)
        print(f"sqlite seed OK: {out}")


if __name__ == "__main__":
    main()
