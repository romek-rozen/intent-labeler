"""Resolve Google redirect URLs in organic results to the pages they point to.

Measured on 2026-11-08: DataForSEO `organic/live/advanced` for Warsaw (location 1011419, pl)
returned every organic `url` as `https://google.com/goto?url=...` and every `domain` as
`google.com` - 35 of 35 queries. Page fetching then failed for most results (0-3 of 10
fetched) and the brand list showed only google.com. Following the redirect gives the real
page (e.g. `https://www.mlprzeprowadzki.pl/przeprowadzki-mokotow`), so the URL is resolved
before anything else reads it.

Since 2026-12 the redirects appear in country markets too (10 of 10 results for Poland 2616
and the US 2840), and following them from here stopped working: Google answered the first of
ten and served its own page for the other nine. The SERP request therefore asks DataForSEO to
resolve them (`resolve_goto_urls`, see `dataforseo.py`). This module stays as the fallback for
snapshots saved earlier and for anything the API leaves unresolved.
"""
from __future__ import annotations

import urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

from intent_labeler.core.types import Snapshot
from intent_labeler.features.serp_source.normalize import without_tracking

USER_AGENT = "Mozilla/5.0 (compatible; intent-labeler/0.5; +https://github.com/romek-rozen/intent-labeler)"


def is_google_redirect(url: str) -> bool:
    parsed = urlparse(url)
    host = parsed.netloc.lower().removeprefix("www.")
    return host.startswith("google.") and parsed.path in ("/goto", "/url")


def follow(url: str, timeout: int = 20) -> str:
    """Final URL after redirects. Reads no body: only the address matters here."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.geturl()


def resolve_redirects(snapshot: Snapshot, *, resolver=follow, workers: int = 8) -> Snapshot:
    """Replace Google redirect URLs with their targets and recompute `domain`.

    A redirect that cannot be followed keeps its URL; the page fetch later records
    the failure in `fetch_status`, so the result never disappears.
    """
    pending = [item for item in snapshot.results if is_google_redirect(item.url)]

    def one(item):
        try:
            target = resolver(item.url)
        except Exception:  # network errors vary by platform; the fetch step reports them
            return
        if target and not is_google_redirect(target):
            item.url = without_tracking(target)
            item.domain = urlparse(target).netloc

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(one, pending))
    return snapshot
