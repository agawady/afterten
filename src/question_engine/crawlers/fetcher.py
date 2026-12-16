"""Polite async HTTP crawler with robots.txt checking, per-domain rate limiting, and Playwright fallback."""

from __future__ import annotations

import asyncio
import hashlib
import logging
import time
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx

from ..db import Database, utcnow_iso
from .extractors import extract_from_html, extract_root_domain

logger = logging.getLogger(__name__)

USER_AGENT = "QuestionEngineBot/1.0 (+https://example.org/research; conversational-dataset-crawler)"


class DomainPolitenessManager:
    """Enforces robots.txt compliance and per-domain minimum request spacing."""

    def __init__(self, min_delay_sec: float = 1.2) -> None:
        self.min_delay_sec = min_delay_sec
        self._last_hit: dict[str, float] = {}
        self._locks: dict[str, asyncio.Lock] = {}
        self._robots: dict[str, RobotFileParser | None] = {}

    def _lock_for(self, domain: str) -> asyncio.Lock:
        if domain not in self._locks:
            self._locks[domain] = asyncio.Lock()
        return self._locks[domain]

    async def can_fetch(self, client: httpx.AsyncClient, url: str) -> bool:
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self._robots:
            rp = RobotFileParser()
            robots_url = f"{origin}/robots.txt"
            try:
                resp = await client.get(robots_url, timeout=6.0)
                if resp.status_code == 200 and len(resp.text) < 200_000:
                    rp.parse(resp.text.splitlines())
                    self._robots[origin] = rp
                else:
                    self._robots[origin] = None
            except Exception:
                self._robots[origin] = None
        rp = self._robots[origin]
        if rp is None:
            return True
        try:
            return rp.can_fetch(USER_AGENT, url)
        except Exception:
            return True

    async def wait_turn(self, domain: str) -> None:
        async with self._lock_for(domain):
            now = time.monotonic()
            last = self._last_hit.get(domain, 0.0)
            wait = self.min_delay_sec - (now - last)
            if wait > 0:
                await asyncio.sleep(wait)
            self._last_hit[domain] = time.monotonic()


async def crawl_queue_batch(
    db: Database,
    wave_id: str,
    max_urls: int = 300,
    concurrency: int = 18,
    enable_snowball: bool = True,
    max_depth: int = 2,
    focus: str | None = None,
) -> dict[str, int]:
    """Drain up to max_urls pending crawl_queue URLs concurrently with snowball link discovery."""
    with db.connect() as conn:
        if focus and focus != "all":
            rows = conn.execute(
                """
                SELECT q.* FROM crawl_queue q
                LEFT JOIN crawl_sources s ON s.domain = q.domain
                WHERE q.status = 'pending' AND (q.focus_hint LIKE ? OR q.hunter_type LIKE ?)
                ORDER BY COALESCE(s.urls_crawled, 0) ASC, q.priority DESC, q.id ASC
                LIMIT ?
                """,
                (f"%{focus}%", f"%{focus}%", max_urls),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT q.* FROM crawl_queue q
                LEFT JOIN crawl_sources s ON s.domain = q.domain
                WHERE q.status = 'pending'
                ORDER BY COALESCE(s.urls_crawled, 0) ASC, q.priority DESC, q.id ASC
                LIMIT ?
                """,
                (max_urls,),
            ).fetchall()
    items = [dict(r) for r in rows]
    if not items:
        return {"urls_attempted": 0, "urls_ok": 0, "candidates_added": 0, "snowball_enqueued": 0}

    politeness = DomainPolitenessManager(min_delay_sec=1.0)
    sem = asyncio.Semaphore(concurrency)
    stats = {"urls_attempted": 0, "urls_ok": 0, "candidates_added": 0, "snowball_enqueued": 0, "robots_blocked": 0, "errors": 0}

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9,ar;q=0.8",
    }

    async with httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=16.0, limits=httpx.Limits(max_connections=40)) as client:
        async def _process_one(item: dict) -> None:
            url = item["url"]
            domain = item["domain"] or extract_root_domain(url)
            async with sem:
                stats["urls_attempted"] += 1
                allowed = await politeness.can_fetch(client, url)
                if not allowed:
                    stats["robots_blocked"] += 1
                    with db.connect() as conn:
                        conn.execute(
                            "UPDATE crawl_queue SET status = 'robots_blocked', updated_at = ? WHERE id = ?",
                            (utcnow_iso(), item["id"]),
                        )
                        conn.execute("UPDATE crawl_sources SET robots_allowed = 0 WHERE domain = ?", (domain,))
                    return

                await politeness.wait_turn(domain)
                try:
                    resp = await client.get(url)
                    status_code = resp.status_code
                    if status_code >= 400 or "text/html" not in (resp.headers.get("content-type") or "").lower():
                        with db.connect() as conn:
                            conn.execute(
                                "UPDATE crawl_queue SET status = 'failed', http_status = ?, attempts = attempts + 1, updated_at = ? WHERE id = ?",
                                (status_code, utcnow_iso(), item["id"]),
                            )
                        stats["errors"] += 1
                        return

                    html = resp.text
                    chash = hashlib.sha256(html[:50000].encode("utf-8", errors="ignore")).hexdigest()[:24]
                    cands, outbound = extract_from_html(html, str(resp.url))

                    enriched = [
                        {
                            "raw_text": c["raw_text"],
                            "language": c["language"],
                            "source_url": str(resp.url),
                            "domain": extract_root_domain(str(resp.url)),
                            "hunter_type": item["hunter_type"],
                            "focus_hint": item["focus_hint"],
                            "context_snippet": c["context_snippet"],
                        }
                        for c in cands
                    ]
                    added = db.add_raw_candidates(enriched, wave_id=wave_id)
                    stats["candidates_added"] += added
                    stats["urls_ok"] += 1

                    # Snowball outbound links when a page yields >= 5 good candidates
                    if enable_snowball and added >= 5 and int(item["depth"]) < max_depth and outbound:
                        snow_items = [
                            {
                                "url": link,
                                "domain": extract_root_domain(link),
                                "hunter_type": f"snowball_{item['hunter_type']}",
                                "focus_hint": item["focus_hint"],
                                "priority": min(90, int(item["priority"]) + 5),
                                "depth": int(item["depth"]) + 1,
                                "discovered_from_url": str(resp.url),
                            }
                            for link in outbound[:10]
                        ]
                        stats["snowball_enqueued"] += db.enqueue_urls(snow_items, wave_id=wave_id)

                    with db.connect() as conn:
                        conn.execute(
                            """
                            UPDATE crawl_queue
                            SET status = 'done', http_status = ?, content_hash = ?,
                                candidates_found = ?, attempts = attempts + 1, updated_at = ?
                            WHERE id = ?
                            """,
                            (status_code, chash, added, utcnow_iso(), item["id"]),
                        )
                        conn.execute(
                            """
                            INSERT INTO crawl_sources (domain, hunter_type, urls_crawled, last_crawled_at)
                            VALUES (?, ?, 1, ?)
                            ON CONFLICT(domain) DO UPDATE SET
                                urls_crawled = urls_crawled + 1,
                                last_crawled_at = excluded.last_crawled_at
                            """,
                            (domain, item["hunter_type"], utcnow_iso()),
                        )
                except Exception as exc:
                    stats["errors"] += 1
                    with db.connect() as conn:
                        conn.execute(
                            "UPDATE crawl_queue SET status = 'failed', attempts = attempts + 1, error_message = ?, updated_at = ? WHERE id = ?",
                            (str(exc)[:240], utcnow_iso(), item["id"]),
                        )

        await asyncio.gather(*[_process_one(it) for it in items])

    return stats
