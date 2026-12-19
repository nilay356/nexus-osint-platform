"""Public-webpage adapter — synthetic page snapshots / lawful single-URL fetch (live).

Live policy: fetches ONLY the exact user-supplied http(s) URL, checks
robots.txt first, sends identifying User-Agent, 1 MB cap, HTML-sanitized
excerpt; no crawling, no login-wall bypass, no paywall circumvention.
"""
from __future__ import annotations

import re

from .base import Collector, LiveFetchRefused, Observation, robots_allows

_TAG_RE = re.compile(r"<[^>]+>")


class WebCollector(Collector):
    name = "web"
    kind = "web"
    reliability = 65
    calls_per_min = 15
    source_id = "src-web"

    def demo_collect(self, target: str) -> tuple[object, list[Observation]]:
        src = self.source_for("", "Demo Web Snapshot", "https://web.example.com", 65)
        t = (target or "https://www.example.com/research").strip()
        obs = [
            Observation(entity_ref=t, source_id=src.id, confidence=65,
                        content=f"Public page {t} mentions Example Holdings Ltd (demo snapshot).",
                        meta={"url": t}),
            Observation(entity_ref=t, source_id=src.id, confidence=55,
                        content="Contact page lists info@example.com (demo fixture).",
                        meta={"url": t}),
        ]
        return src, obs

    def live_collect(self, target: str):
        from apps.api.src.core.security import sanitize_html, validate_fetch_url
        import urllib.request
        try:
            target = validate_fetch_url(target, allow_http=True)
        except ValueError as exc:
            raise LiveFetchRefused(f"web: SSRF guard refused target: {exc}") from exc
        if not robots_allows(target):
            raise LiveFetchRefused(f"web: robots.txt disallows {target}")
        # NoRedirect: SSRF via open-redirect chains — refuse 3xx instead of following.
        class _NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                from collectors.base import LiveFetchRefused as _Ref
                raise _Ref(f"web: redirects are not followed (got {code} -> {newurl})")
        opener = urllib.request.build_opener(_NoRedirect)
        req = urllib.request.Request(target, headers={"User-Agent": "NEXUS-OSINT/1.0 (+contact: admin@example.com)"})
        try:
            with opener.open(req, timeout=10) as resp:  # noqa: S310
                ctype = resp.headers.get("Content-Type", "")
                if "text/html" not in ctype and "text/plain" not in ctype and ctype:
                    raise LiveFetchRefused(f"web: refusing non-text content-type {ctype!r}")
                raw = resp.read(1_000_000).decode("utf-8", "replace")
        except LiveFetchRefused:
            raise
        except Exception as exc:
            raise LiveFetchRefused(f"web: fetch failed: {exc}") from exc
        excerpt = sanitize_html(raw, max_len=500)
        src = self.source_for("live", "Public Webpage", target, 60)
        return src, [Observation(entity_ref=target, source_id=src.id, confidence=55,
                                 content=f"Page excerpt: {excerpt}", meta={"method": "live-single-url"})]
