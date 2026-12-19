"""DNS adapter — synthetic DNS observations (DEMO_MODE) / lawful public DNS (live).

Live policy: read-only queries against public resolvers for the *target the
user explicitly supplied*; honors per-adapter rate limit; no zone transfers
(AXFR refused), no cache poisoning, no amplification.
"""
from __future__ import annotations

from .base import Collector, LiveFetchRefused, Observation


class DnsCollector(Collector):
    name = "dns"
    kind = "dns"
    reliability = 85
    calls_per_min = 60
    source_id = "src-dns"

    DEMO_A = {
        "login.example.com": ["192.0.2.10"],
        "portal.example.com": ["192.0.2.11"],
        "cdn-assets.example.com": ["203.0.113.8"],
    }
    DEMO_PTR = {
        "192.0.2.10": "host-10.example.com",
        "198.51.100.23": "relay-23.example.com",
        "203.0.113.45": "exit-45.example.com",
    }

    def demo_collect(self, target: str) -> tuple[object, list[Observation]]:
        src = self.source_for("", "Demo DNS", "https://dns.example.com", 85)
        obs: list[Observation] = []
        t = target.strip().lower()
        if t in self.DEMO_A:
            for ip in self.DEMO_A[t]:
                obs.append(Observation(entity_ref=t, source_id=src.id, confidence=90,
                                       content=f"{t} has A record {ip} (demo).",
                                       meta={"rtype": "A", "value": ip}))
        elif t in self.DEMO_PTR:
            obs.append(Observation(entity_ref=t, source_id=src.id, confidence=75,
                                   content=f"PTR record for {t} points to {self.DEMO_PTR[t]}.",
                                   meta={"rtype": "PTR", "value": self.DEMO_PTR[t]}))
        else:
            obs.append(Observation(entity_ref=t or "login.example.com", source_id=src.id,
                                   confidence=50,
                                   content="No demo DNS records for target; returned default fixture login.example.com -> 192.0.2.10.",
                                   meta={"rtype": "A", "value": "192.0.2.10", "fallback": True}))
        return src, obs

    def live_collect(self, target: str):
        # Lawful live path: only plain A/AAAA lookups via stdlib; AXFR refused.
        import socket
        if not target or "/" in target or " " in target:
            raise LiveFetchRefused(f"dns: refusing out-of-scope target {target!r}")
        try:
            _, _, ips = socket.gethostbyname_ex(target)
        except OSError as exc:
            raise LiveFetchRefused(f"dns: resolution failed for {target!r}: {exc}") from exc
        src = self.source_for("live", "Public DNS", None, 80)
        return src, [Observation(entity_ref=target, source_id=src.id, confidence=80,
                                 content=f"{target} resolves to {', '.join(ips[:4])}.",
                                 meta={"rtype": "A", "method": "live-stdlib"})]
