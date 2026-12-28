"""Feature: turn a keyword into a `Snapshot` of the live Google SERP."""
from intent_labeler.features.serp_source.dataforseo import DEFAULT_QUEUE, QUEUES, credentials, fetch_snapshot
from intent_labeler.features.serp_source.normalize import snapshot_from_dataforseo
from intent_labeler.features.serp_source.redirects import resolve_redirects

__all__ = ["DEFAULT_QUEUE", "QUEUES", "credentials", "fetch_snapshot", "resolve_redirects", "snapshot_from_dataforseo"]
