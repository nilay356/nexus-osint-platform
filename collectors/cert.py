"""Certificate-Transparency adapter — synthetic CT observations / lawful crt.sh (live).

Live policy: queries only the public crt.sh JSON API for the user-supplied
domain; respects robots + rate limit; never probes private CAs.
"""
from __future__ import annotations

from .base import Collector, LiveFetchRefused, Observation, robots_allows


class CertCollector(Collector):
    name = "cert"
    kind = "cert"
    reliability = 90
    calls_per_min = 20
    source_id = "src-cert"

    def demo_collect(self, target: str) -> tuple[object, list[Observation]]:
        src = self.source_for("", "Demo CT Log", "https://ct.example.com", 90)
        t = (target or "login.example.com").strip().lower()
        obs = [
            Observation(entity_ref=t, source_id=src.id, confidence=95,
                        content=f"Certificate issued for {t} by Example CA (demo CT log).",
                        meta={"issuer": "Example CA", "san": [t]}),
            Observation(entity_ref=t, source_id=src.id, confidence=70,
                        content=f"Precertificate for cdn-assets.example.com shares issuer with {t} (demo).",
                        meta={"issuer": "Example CA"}),
        ]
        return src, obs

    def live_collect(self, target: str):
        import json, urllib.request
        url = f"https://crt.sh/?q={target}&output=json"
        if not robots_allows("https://crt.sh/"):
            raise LiveFetchRefused("cert: robots.txt disallows crt.sh")
        try:
            with urllib.request.urlopen(url, timeout=15) as resp:  # noqa: S310
                rows = json.loads(resp.read().decode("utf-8") or "[]")[:10]
        except Exception as exc:
            raise LiveFetchRefused(f"cert: crt.sh query failed: {exc}") from exc
        src = self.source_for("live", "crt.sh CT", "https://crt.sh", 90)
        obs = [Observation(entity_ref=target, source_id=src.id, confidence=85,
                           content=f"CT entry: {r.get('name_value', '?')} (issuer {r.get('issuer_name', '?')}).",
                           meta={"method": "live-crtsh"}) for r in rows]
        return src, obs
