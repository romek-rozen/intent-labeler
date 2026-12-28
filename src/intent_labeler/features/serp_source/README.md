# serp_source

Turns a keyword into a `Snapshot` of Google's organic results via DataForSEO
(`serp/google/organic/live/advanced`).

## Flow

```mermaid
flowchart LR
    K([keyword]) --> T[build task<br/>location, language, depth 10]
    T --> API[DataForSEO<br/>organic live/advanced]
    API --> RAW[(raw payload)]
    RAW --> N{item type}
    N -->|organic| R[Result r01..r10]
    N -->|people_also_ask| PAA[snapshot.people_also_ask]
    N -->|related_searches| REL[snapshot.related_searches]
    N -->|ai_overview| AIO[snapshot.ai_overview]
    R --> S[(Snapshot source=serp)]
    PAA --> S
    REL --> S
    AIO --> S
```

## Public API

| Function | Does |
|---|---|
| `fetch_snapshot(keyword, location_code=2840, language_code="en", depth=10, queue="priority")` | DataForSEO call + normalisation; `queue` is `priority`, `standard` or `live` |
| `snapshot_from_dataforseo(payload, language, max_results=10)` | normalise a saved raw response (offline) |
| `resolve_redirects(snapshot, resolver=follow)` | replaces `google.com/goto?url=...` results with the page they redirect to and recomputes `domain` |
| `credentials()` | Basic-auth token; shared with `traffic` |

## Output

`Snapshot(source="serp")` with `Result`s `r01..r10` carrying `rank`, `url`, `domain`, `title`,
`description` and up to 4 `highlighted` phrases. People Also Ask, related searches, AI Overview text
and SERP item types are kept on the snapshot as context for the labeler - they are not counted.

## Cost and waiting time

The same result can be bought three ways (`queue`, `--serp-queue`, `serp_queue` in the API). Measured
2026-12-28 on one US query with AI Overview loading:

| Queue | How | Ready in | Cost |
|---|---|---|---|
| `priority` (default) | task posted, polled every 10 s | 117 s | $0.0024 |
| `standard` | task posted, polled every 10 s | 331 s (DataForSEO: 5 min on average, target 45 min) | $0.0012 |
| `live` | one request | 103 s | $0.004 |

Live answered in 6 s until Google redirect URLs had to be resolved (see Rules); now it is no faster
than the priority queue and costs 40% more. DataForSEO quotes a higher price when the task is posted
($0.0036, $0.0018) and settles it when the result is ready; the settled `cost` is stored in
`snapshot.costs["serp"]`. A task still queued after 15 min (priority) or 60 min (standard) raises
`SerpApiError` with the task ID; it is paid for and DataForSEO keeps the result for 30 days.

## Rules

- Only `type == "organic"` items become results. Ads, shopping and video packs are SERP features.
- Default depth is 10: the method reads Google's first page.
- Location codes: 2616 Poland, 2840 United States, 2826 United Kingdom.
- Needs `DATAFORSEO_USERNAME` / `DATAFORSEO_PASSWORD`.

- Google redirect URLs are resolved before anything reads them. Measured 2026-11-08: Warsaw
  (1011419, pl) returned every organic `url` as `google.com/goto?url=...` and every `domain` as
  `google.com` in 35 of 35 queries; pages were fetched for 0-3 of 10 results and brands showed only
  google.com. A redirect that cannot be followed keeps its URL and the fetch step records the failure.
  The CLI also resolves them for saved snapshots (unless `--no-fetch`).
- The request sets `resolve_goto_urls: true`, so DataForSEO resolves the redirects. Measured
  2026-12-28: redirects in 10 of 10 results for Poland (2616) and the US (2840) too; following them
  from the client resolved 1 of 10 (Google served its own page for the rest); with the parameter 0 of
  10 were left. It costs nothing extra but takes 106 s instead of 6 s in live mode (timeout 300 s).
- Google's `srsltid` click identifier is removed from result URLs: with it, the traffic lookup by URL
  finds nothing.

## Tests

`tests/test_sources.py::test_dataforseo_payload_is_normalised` (offline, fixture payload),
`tests/test_sources.py::test_google_redirect_urls_are_resolved_to_targets` (offline, fake resolver),
`tests/test_sources.py::test_serp_request_asks_dataforseo_to_resolve_redirects`,
`tests/test_sources.py::test_queued_serp_task_is_posted_then_polled_until_ready`,
`tests/test_sources.py::test_standard_queue_uses_normal_priority_and_a_failed_task_is_an_error`,
`tests/test_sources.py::test_google_click_identifier_is_removed_from_result_urls`.
