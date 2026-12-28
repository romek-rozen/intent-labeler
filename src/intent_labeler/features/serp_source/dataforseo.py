"""DataForSEO client for the Google organic live/advanced endpoint."""
from __future__ import annotations

import base64
import json
import os
import time
import urllib.request

from intent_labeler.core.config import load_dotenv
from intent_labeler.core.types import Snapshot
from intent_labeler.features.serp_source.normalize import snapshot_from_dataforseo
from intent_labeler.features.serp_source.redirects import resolve_redirects

BASE = "https://api.dataforseo.com/v3/serp/google/organic"
# The method reads the first page of Google: ten organic results.
DEFAULT_DEPTH = 10
# Three ways to buy the same result, measured 2026-12-28 on one US query with AI Overview loading:
#   live      one request,        ready in 103 s, $0.004
#   priority  task + polling,     ready in 117 s, $0.0024
#   standard  task + polling,     ready in 331 s, $0.0012 (DataForSEO: 5 min on average, target 45 min)
# Live used to answer in 6 s; resolving `google.com/goto?url=...` results (`resolve_goto_urls`, without
# which pages cannot be fetched) made it as slow as the priority queue, which costs 40% less. Hence the
# default. Each entry: (task priority or None for live, seconds to wait before giving up).
QUEUES = {"live": (None, 300), "priority": (2, 900), "standard": (1, 3600)}
DEFAULT_QUEUE = "priority"
POLL_S = 10
# Task handed to the engine, task in queue, task created: not an error, keep waiting.
PENDING = (20100, 40601, 40602)

class SerpApiError(RuntimeError):
    pass


def credentials() -> str:
    """Basic-auth token for DataForSEO, shared with the traffic feature."""
    load_dotenv()
    username = os.environ.get("DATAFORSEO_USERNAME", "").strip()
    password = os.environ.get("DATAFORSEO_PASSWORD", "").strip()
    if not username or not password:
        raise SerpApiError("DATAFORSEO_USERNAME and DATAFORSEO_PASSWORD are required")
    return base64.b64encode(f"{username}:{password}".encode()).decode()


def _call(url: str, task: dict | None, timeout: int) -> dict:
    """One request to DataForSEO: POST with a task, GET without."""
    request = urllib.request.Request(
        url, data=json.dumps([task]).encode() if task is not None else None,
        headers={"Authorization": f"Basic {credentials()}", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read())


def fetch_raw(keyword: str, *, location_code: int, language_code: str,
              depth: int = DEFAULT_DEPTH, device: str = "desktop",
              queue: str = DEFAULT_QUEUE, timeout: int | None = None, sleep=time.sleep) -> dict:
    """Raw DataForSEO response for one query. `queue` trades waiting time for price (see QUEUES)."""
    if queue not in QUEUES:
        raise SerpApiError(f"unknown queue {queue!r}; use one of {', '.join(QUEUES)}")
    priority, wait_s = QUEUES[queue]
    task = {"keyword": keyword, "location_code": location_code,
            "language_code": language_code, "device": device, "depth": depth,
            "load_async_ai_overview": True, "resolve_goto_urls": True}
    if priority is None:
        payload = _call(f"{BASE}/live/advanced", task, timeout or wait_s)
    else:
        posted = _call(f"{BASE}/task_post", {**task, "priority": priority}, 60)
        task_id = _task(posted, PENDING).get("id")
        if not task_id:
            raise SerpApiError("SERP task was not created")
        deadline = time.monotonic() + (timeout or wait_s)
        while True:
            sleep(POLL_S)
            payload = _call(f"{BASE}/task_get/advanced/{task_id}", None, 60)
            if (payload.get("tasks") or [{}])[0].get("status_code") not in PENDING:
                break
            if time.monotonic() > deadline:
                # The task is paid for and DataForSEO keeps the result for 30 days.
                raise SerpApiError(f"SERP task {task_id} is still in the {queue} queue after "
                                   f"{timeout or wait_s} s; try again later or use a faster queue")
    if not (_task(payload, (None, 20000)).get("result") or []):
        raise SerpApiError("SERP task returned no result")
    return payload


def _task(payload: dict, accepted) -> dict:
    task = (payload.get("tasks") or [{}])[0]
    if task.get("status_code") not in accepted:
        raise SerpApiError(task.get("status_message") or "SERP task failed")
    return task


def fetch_snapshot(keyword: str, *, location_code: int = 2840, language_code: str = "en",
                   depth: int = DEFAULT_DEPTH, queue: str = DEFAULT_QUEUE) -> Snapshot:
    """Fetch and normalise. Default location 2840 = United States."""
    raw = fetch_raw(keyword, location_code=location_code,
                    language_code=language_code, depth=depth, queue=queue)
    snapshot = resolve_redirects(snapshot_from_dataforseo(raw, language=language_code, max_results=depth))
    snapshot.location = str(location_code)
    snapshot.costs["serp"] = float(raw["tasks"][0].get("cost") or 0)
    return snapshot
