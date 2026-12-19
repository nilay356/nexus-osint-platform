"""GitHub-public adapter — synthetic repo observations / lawful public API (live).

Live policy: unauthenticated `api.github.com` search/repositories for public
repos ONLY; honors GitHub ToS + rate limits; never accesses private repos,
never uses scraped credentials, never bypasses authentication.
"""
from __future__ import annotations

from .base import Collector, LiveFetchRefused, Observation


class GithubCollector(Collector):
    name = "github"
    kind = "github"
    reliability = 75
    calls_per_min = 10  # strict: mirrors unauthenticated GitHub budget etiquette
    source_id = "src-github"

    def demo_collect(self, target: str) -> tuple[object, list[Observation]]:
        src = self.source_for("", "Demo GitHub Public", "https://github.example.com", 75)
        t = (target or "example-osint").strip()
        obs = [
            Observation(entity_ref=t, source_id=src.id, confidence=80,
                        content=f"Public repo example-org/{t}-demo references login.example.com in README (demo).",
                        meta={"repo": f"example-org/{t}-demo", "visibility": "public"}),
            Observation(entity_ref=t, source_id=src.id, confidence=60,
                        content=f"Contributor @demo_researcher pushed to example-org/{t}-demo (demo).",
                        meta={"platform": "example-social"}),
        ]
        return src, obs

    def live_collect(self, target: str):
        import json, urllib.request
        if not target or len(target) > 100:
            raise LiveFetchRefused("github: refusing empty/oversized query")
        url = f"https://api.github.com/search/repositories?q={target}&per_page=5"
        req = urllib.request.Request(url, headers={"User-Agent": "NEXUS-OSINT/1.0",
                                                   "Accept": "application/vnd.github+json"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:  # noqa: S310
                items = json.loads(resp.read().decode("utf-8")).get("items", [])
        except Exception as exc:
            raise LiveFetchRefused(f"github: public API query failed: {exc}") from exc
        src = self.source_for("live", "GitHub Public API", "https://api.github.com", 75)
        obs = [Observation(entity_ref=target, source_id=src.id, confidence=70,
                           content=f"Public repo {i.get('full_name')} — { (i.get('description') or '')[:140]}",
                           meta={"method": "live-github-api", "url": i.get("html_url")})
               for i in items if not i.get("private")]
        return src, obs
