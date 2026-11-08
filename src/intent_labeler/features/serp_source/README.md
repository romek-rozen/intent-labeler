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
| `fetch_snapshot(keyword, location_code=2840, language_code="en", depth=10)` | live call + normalisation |
| `snapshot_from_dataforseo(payload, language, max_results=10)` | normalise a saved raw response (offline) |
| `resolve_redirects(snapshot, resolver=follow)` | replaces `google.com/goto?url=...` results with the page they redirect to and recomputes `domain` |
| `credentials()` | Basic-auth token; shared with `traffic` |

## Output

`Snapshot(source="serp")` with `Result`s `r01..r10` carrying `rank`, `url`, `domain`, `title`,
`description` and up to 4 `highlighted` phrases. People Also Ask, related searches, AI Overview text
and SERP item types are kept on the snapshot as context for the labeler - they are not counted.

## Cost

Live mode, one page of results: $0.002 per query (DataForSEO pricing; standard queue is $0.0006
but takes minutes). The reported `cost` is stored in `snapshot.costs["serp"]`.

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

## Tests

`tests/test_sources.py::test_dataforseo_payload_is_normalised` (offline, fixture payload),
`tests/test_sources.py::test_google_redirect_urls_are_resolved_to_targets` (offline, fake resolver).
