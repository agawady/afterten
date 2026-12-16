"""Layer A Discovery Orchestrator coordinating seeds, live search, API miners, and snowball crawls."""

from __future__ import annotations

import asyncio
from typing import Any

from ..db import Database
from .api_miners import (
    discover_urls_via_search,
    mine_hacker_news,
    mine_podcast_rss,
    mine_reddit_public,
    mine_stackexchange,
)
from .fetcher import crawl_queue_batch
from .seeds import get_seed_queue_items


async def run_discovery_wave(
    db: Database,
    wave_id: str,
    focus: str | None = None,
    max_urls: int = 350,
    max_search_queries: int = 90,
    run_apis: bool = True,
) -> dict[str, Any]:
    """Execute a full Layer A discovery wave across seeds, search, APIs, and snowball crawls."""
    stats: dict[str, Any] = {}

    # 1. Load curated seeds (idempotent via INSERT OR IGNORE)
    seed_added = db.enqueue_urls(get_seed_queue_items(), wave_id=wave_id)
    stats["seeds_enqueued"] = seed_added

    # 2. Run search discovery + API miners concurrently
    tasks: list[tuple[str, Any]] = [
        ("search_discovery", discover_urls_via_search(db, wave_id=wave_id, focus=focus, max_queries=max_search_queries)),
    ]
    if run_apis:
        tasks.extend([
            ("hacker_news", mine_hacker_news(db, wave_id=wave_id, focus=focus)),
            ("reddit", mine_reddit_public(db, wave_id=wave_id, focus=focus)),
            ("stackexchange", mine_stackexchange(db, wave_id=wave_id, focus=focus)),
            ("podcasts", mine_podcast_rss(db, wave_id=wave_id)),
        ])

    results = await asyncio.gather(*[coro for _, coro in tasks], return_exceptions=True)
    for (name, _), res in zip(tasks, results):
        if isinstance(res, Exception):
            stats[name] = {"error": str(res)}
        else:
            stats[name] = res

    # 3. Crawl round 1 (seeds + newly search-discovered domains)
    crawl_r1 = await crawl_queue_batch(
        db,
        wave_id=wave_id,
        max_urls=max_urls,
        concurrency=20,
        enable_snowball=True,
        max_depth=2,
        focus=focus,
    )
    stats["crawl_round_1"] = crawl_r1

    # 4. Snowball follow-up round (depth 1-2 outbound links discovered during round 1)
    if crawl_r1.get("snowball_enqueued", 0) > 0:
        crawl_r2 = await crawl_queue_batch(
            db,
            wave_id=wave_id,
            max_urls=max(80, max_urls // 2),
            concurrency=20,
            enable_snowball=True,
            max_depth=2,
            focus=focus,
        )
        stats["crawl_round_2_snowball"] = crawl_r2

    return stats
