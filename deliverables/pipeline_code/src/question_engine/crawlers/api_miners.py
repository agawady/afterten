"""Structured API miners (HN Algolia, Reddit JSON + comment trees, StackExchange, Podcast RSS, Web Search Discovery)."""

from __future__ import annotations

import asyncio
import html as html_lib
import logging
from urllib.parse import parse_qs, quote_plus, unquote, urlparse

from bs4 import BeautifulSoup
import feedparser
import httpx

from ..db import Database
from .extractors import clean_candidate_text, extract_questions_from_text_block, extract_root_domain, is_valid_question_candidate
from .seeds import SEARCH_QUERY_PACKS

logger = logging.getLogger(__name__)

# Subreddits mapped to (hunter_type, focus_hint)
REDDIT_TARGETS: list[tuple[str, str, str]] = [
    ("AskReddit", "playful_debate", "universal"),
    ("CasualConversation", "cool_casual", "icebreaker"),
    ("TooAfraidToAsk", "spicy_unfiltered", "tier_4_spicy_deep"),
    ("NoStupidQuestions", "intellectual", "intellectual"),
    ("AskMen", "familiarity", "bold_personal"),
    ("AskWomen", "familiarity", "bold_personal"),
    ("WouldYouRather", "playful_debate", "playful_debate"),
    ("DeepThoughts", "deep_bond", "deep_bond"),
    ("AskPhilosophy", "intellectual", "intellectual"),
    ("unpopularopinion", "playful_debate", "controversy"),
    ("AskRedditAfterDark", "spicy_unfiltered", "tier_5_no_limits"),
    ("confessions", "spicy_unfiltered", "tier_5_no_limits"),
    ("TrueOffMyChest", "deep_bond", "tier_4_spicy_deep"),
    ("dating_advice", "familiarity", "couples"),
    ("relationships", "deep_bond", "couples"),
    ("movies", "theme_sprinkle", "movies_tv"),
    ("television", "theme_sprinkle", "movies_tv"),
    ("Music", "theme_sprinkle", "music"),
    ("travel", "theme_sprinkle", "travel"),
    ("Cooking", "theme_sprinkle", "food"),
    ("Food", "theme_sprinkle", "food"),
    ("gaming", "theme_sprinkle", "gaming"),
    ("boardgames", "theme_sprinkle", "gaming"),
    ("books", "theme_sprinkle", "books_ideas"),
    ("psychology", "theme_sprinkle", "psychology"),
    ("sports", "theme_sprinkle", "sports"),
    ("personalfinance", "theme_sprinkle", "money_lifestyle"),
    ("careerguidance", "theme_sprinkle", "work_ambition"),
    ("antiwork", "theme_sprinkle", "work_ambition"),
    ("Futurology", "theme_sprinkle", "tech_ai"),
    ("technology", "theme_sprinkle", "tech_ai"),
    ("PopCultureChat", "theme_sprinkle", "pop_culture"),
    ("Egypt", "arabic_native", "arabic_general"),
    ("SaudiArabia", "arabic_native", "arabic_general"),
    ("arabs", "arabic_native", "arabic_general"),
    ("Jordan", "arabic_native", "arabic_general"),
    ("AskMiddleEast", "arabic_native", "arabic_debate"),
]

STACKEXCHANGE_SITES: list[tuple[str, str, str]] = [
    ("interpersonal", "familiarity", "familiarity"),
    ("workplace", "theme_sprinkle", "work_ambition"),
    ("philosophy", "intellectual", "intellectual"),
    ("movies", "theme_sprinkle", "movies_tv"),
    ("travel", "theme_sprinkle", "travel"),
    ("cooking", "theme_sprinkle", "food"),
    ("literature", "theme_sprinkle", "books_ideas"),
    ("psychology", "theme_sprinkle", "psychology"),
    ("boardgames", "theme_sprinkle", "gaming"),
    ("sports", "theme_sprinkle", "sports"),
    ("money", "theme_sprinkle", "money_lifestyle"),
    ("worldbuilding", "intellectual", "playful_chaos"),
]

PODCAST_RSS_FEEDS: list[tuple[str, str, str]] = [
    ("https://feeds.npr.org/510308/podcast.xml", "intellectual", "psychology"),          # Hidden Brain
    ("https://feeds.simplecast.com/Y8lFbOT4", "intellectual", "money_lifestyle"),         # Freakonomics
    ("https://feeds.npr.org/510298/podcast.xml", "deep_bond", "storytelling"),            # TED Radio Hour
    ("https://feeds.prx.org/themoth", "deep_bond", "storytelling"),                       # The Moth
    ("https://feeds.simplecast.com/54nAGcIl", "intellectual", "books_ideas"),             # The Daily / interviews
    ("https://feeds.megaphone.fm/VMP5705694065", "playful_debate", "pop_culture"),        # Pop culture / banter
]

HN_QUERIES: list[tuple[str, str, str]] = [
    ("Ask HN: What is", "intellectual", "intellectual"),
    ("Ask HN: What was your", "deep_bond", "work_ambition"),
    ("Ask HN: Which book", "theme_sprinkle", "books_ideas"),
    ("Ask HN: What unpopular opinion", "playful_debate", "controversy"),
    ("Ask HN: What small habit", "cool_casual", "psychology"),
    ("Ask HN: What movie", "theme_sprinkle", "movies_tv"),
    ("Ask HN: What travel", "theme_sprinkle", "travel"),
    ("Ask HN: What AI", "theme_sprinkle", "tech_ai"),
    ("Ask HN: What career", "theme_sprinkle", "work_ambition"),
    ("Ask HN: What money", "theme_sprinkle", "money_lifestyle"),
    ("Ask HN: What game", "theme_sprinkle", "gaming"),
    ("Ask HN: What mistake", "deep_bond", "deep_bond"),
    ("Ask HN: What funny", "playful_debate", "humor"),
    ("Ask HN: What question do you ask", "cool_casual", "icebreaker"),
]


async def mine_hacker_news(db: Database, wave_id: str, focus: str | None = None) -> dict[str, int]:
    """Mine Ask HN questions and top discussion comments via Algolia HN Search API."""
    added = 0
    threads_checked = 0
    queries = HN_QUERIES if not focus or focus == "all" else [q for q in HN_QUERIES if focus.lower() in q[2].lower() or focus.lower() in q[1].lower()] or HN_QUERIES[:4]

    async with httpx.AsyncClient(timeout=15.0) as client:
        for query, hunter, hint in queries:
            try:
                resp = await client.get(
                    "https://hn.algolia.com/api/v1/search",
                    params={"query": query, "tags": "ask_hn", "hitsPerPage": 40},
                )
                if resp.status_code != 200:
                    continue
                hits = resp.json().get("hits", [])
                cands = []
                top_story_ids = []
                for h in hits:
                    title = (h.get("title") or "").replace("Ask HN:", "").strip()
                    obj_id = h.get("objectID")
                    url = f"https://news.ycombinator.com/item?id={obj_id}"
                    ok, lang = is_valid_question_candidate(clean_candidate_text(title))
                    if ok:
                        cands.append(
                            {
                                "raw_text": clean_candidate_text(title),
                                "language": lang,
                                "source_url": url,
                                "domain": "news.ycombinator.com",
                                "hunter_type": f"hn_{hunter}",
                                "focus_hint": hint,
                                "context_snippet": f"HN points={h.get('points', 0)}",
                            }
                        )
                    if int(h.get("num_comments") or 0) >= 30 and obj_id:
                        top_story_ids.append((obj_id, url))
                added += db.add_raw_candidates(cands, wave_id=wave_id)
                threads_checked += len(hits)

                # Deep comment-tree mining on top 3 high-discussion Ask HN threads per query
                for story_id, story_url in top_story_ids[:3]:
                    try:
                        c_resp = await client.get(f"https://hn.algolia.com/api/v1/items/{story_id}")
                        if c_resp.status_code != 200:
                            continue
                        children = c_resp.json().get("children", [])[:25]
                        comment_cands = []
                        for ch in children:
                            raw_html = ch.get("text") or ""
                            if "?" not in raw_html:
                                continue
                            plain = BeautifulSoup(raw_html, "lxml").get_text(" ", strip=True)
                            for qtxt, lang in extract_questions_from_text_block(plain):
                                comment_cands.append(
                                    {
                                        "raw_text": qtxt,
                                        "language": lang,
                                        "source_url": story_url,
                                        "domain": "news.ycombinator.com",
                                        "hunter_type": f"hn_comment_{hunter}",
                                        "focus_hint": hint,
                                        "context_snippet": plain[:200],
                                    }
                                )
                        added += db.add_raw_candidates(comment_cands, wave_id=wave_id)
                    except Exception:
                        continue
            except Exception as exc:
                logger.debug("HN query failed %s: %s", query, exc)
    return {"hn_threads": threads_checked, "hn_candidates_added": added}


async def mine_reddit_public(db: Database, wave_id: str, focus: str | None = None, max_subs: int = 38) -> dict[str, int]:
    """Mine Reddit posts & comment trees via Arctic Shift public archive API."""
    added = 0
    subs_ok = 0
    targets = REDDIT_TARGETS
    if focus and focus != "all":
        filtered = [t for t in targets if focus.lower() in t[2].lower() or focus.lower() in t[1].lower() or focus.lower() in t[0].lower()]
        if filtered:
            targets = filtered
    targets = targets[:max_subs]

    headers = {"User-Agent": "QuestionEngineResearch/1.0 (bilingual-conversational-corpus)"}
    async with httpx.AsyncClient(headers=headers, timeout=18.0, follow_redirects=True) as client:
        for sub, hunter, hint in targets:
            try:
                resp = await client.get(
                    "https://arctic-shift.photon-reddit.com/api/posts/search",
                    params={"subreddit": sub, "limit": 100, "sort": "desc"},
                )
                if resp.status_code != 200:
                    await asyncio.sleep(0.5)
                    continue
                posts = resp.json().get("data", [])
                cands = []
                for d in posts:
                    title = html_lib.unescape(d.get("title") or "")
                    selftext = html_lib.unescape(d.get("selftext") or "")
                    permalink = d.get("permalink") or f"/r/{sub}/comments/{d.get('id', '')}/"
                    full_url = permalink if permalink.startswith("http") else f"https://www.reddit.com{permalink}"
                    cleaned = clean_candidate_text(title)
                    ok, lang = is_valid_question_candidate(cleaned)
                    if ok:
                        cands.append(
                            {
                                "raw_text": cleaned,
                                "language": lang,
                                "source_url": full_url,
                                "domain": "reddit.com",
                                "hunter_type": f"reddit_{hunter}",
                                "focus_hint": hint,
                                "context_snippet": f"r/{sub} score={d.get('score', 0)}",
                            }
                        )
                    if selftext and ("?" in selftext or "؟" in selftext):
                        for qtxt, qlang in extract_questions_from_text_block(selftext)[:2]:
                            cands.append(
                                {
                                    "raw_text": qtxt,
                                    "language": qlang,
                                    "source_url": full_url,
                                    "domain": "reddit.com",
                                    "hunter_type": f"reddit_body_{hunter}",
                                    "focus_hint": hint,
                                    "context_snippet": f"r/{sub} body",
                                }
                            )
                # Also mine high-signal questions from recent comments in the subreddit
                c_resp = await client.get(
                    "https://arctic-shift.photon-reddit.com/api/comments/search",
                    params={"subreddit": sub, "limit": 60, "sort": "desc"},
                )
                if c_resp.status_code == 200:
                    for cm in c_resp.json().get("data", []):
                        body = html_lib.unescape(cm.get("body") or "")
                        if "?" not in body and "؟" not in body:
                            continue
                        link_id = (cm.get("link_id") or "").replace("t3_", "")
                        cm_url = f"https://www.reddit.com/r/{sub}/comments/{link_id}/"
                        for qtxt, qlang in extract_questions_from_text_block(body)[:2]:
                            cands.append(
                                {
                                    "raw_text": qtxt,
                                    "language": qlang,
                                    "source_url": cm_url,
                                    "domain": "reddit.com",
                                    "hunter_type": f"reddit_comment_{hunter}",
                                    "focus_hint": hint,
                                    "context_snippet": f"r/{sub} comment",
                                }
                            )
                added += db.add_raw_candidates(cands, wave_id=wave_id)
                subs_ok += 1
                await asyncio.sleep(0.35)
            except Exception as exc:
                logger.debug("Reddit ArcticShift r/%s failed: %s", sub, exc)
                await asyncio.sleep(0.5)
    return {"reddit_listings_ok": subs_ok, "reddit_candidates_added": added}


async def mine_stackexchange(db: Database, wave_id: str, focus: str | None = None) -> dict[str, int]:
    """Mine conversational human-interest questions from StackExchange API v2.3."""
    added = 0
    sites_ok = 0
    sites = STACKEXCHANGE_SITES
    if focus and focus != "all":
        filtered = [s for s in sites if focus.lower() in s[2].lower() or focus.lower() in s[0].lower()]
        if filtered:
            sites = filtered

    async with httpx.AsyncClient(timeout=15.0) as client:
        for site, hunter, hint in sites:
            try:
                resp = await client.get(
                    "https://api.stackexchange.com/2.3/questions",
                    params={"order": "desc", "sort": "votes", "site": site, "pagesize": 60},
                )
                if resp.status_code != 200:
                    continue
                items = resp.json().get("items", [])
                cands = []
                for it in items:
                    title = html_lib.unescape(it.get("title") or "")
                    cleaned = clean_candidate_text(title)
                    ok, lang = is_valid_question_candidate(cleaned)
                    if ok:
                        link = it.get("link") or f"https://{site}.stackexchange.com"
                        cands.append(
                            {
                                "raw_text": cleaned,
                                "language": lang,
                                "source_url": link,
                                "domain": f"{site}.stackexchange.com",
                                "hunter_type": f"se_{hunter}",
                                "focus_hint": hint,
                                "context_snippet": f"SE {site} score={it.get('score', 0)}",
                            }
                        )
                added += db.add_raw_candidates(cands, wave_id=wave_id)
                sites_ok += 1
                await asyncio.sleep(0.4)
            except Exception as exc:
                logger.debug("StackExchange %s failed: %s", site, exc)
    return {"se_sites_ok": sites_ok, "se_candidates_added": added}


async def mine_podcast_rss(db: Database, wave_id: str) -> dict[str, int]:
    """Mine discussion questions from curated podcast RSS episode descriptions."""
    added = 0
    feeds_ok = 0
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        for feed_url, hunter, hint in PODCAST_RSS_FEEDS:
            try:
                resp = await client.get(feed_url)
                if resp.status_code != 200:
                    continue
                parsed = feedparser.parse(resp.text)
                cands = []
                for entry in parsed.entries[:80]:
                    link = entry.get("link") or feed_url
                    domain = extract_root_domain(link) or extract_root_domain(feed_url)
                    summary = BeautifulSoup(entry.get("summary") or "", "lxml").get_text(" ", strip=True)
                    title = entry.get("title") or ""
                    for qtxt, lang in extract_questions_from_text_block(f"{title}\n{summary}"):
                        cands.append(
                            {
                                "raw_text": qtxt,
                                "language": lang,
                                "source_url": link,
                                "domain": domain,
                                "hunter_type": f"podcast_{hunter}",
                                "focus_hint": hint,
                                "context_snippet": title[:180],
                            }
                        )
                added += db.add_raw_candidates(cands, wave_id=wave_id)
                feeds_ok += 1
            except Exception:
                continue
    return {"podcast_feeds_ok": feeds_ok, "podcast_candidates_added": added}


def _decode_ddg_url(href: str) -> str:
    if "uddg=" in href:
        qs = parse_qs(urlparse(href).query)
        if "uddg" in qs and qs["uddg"]:
            return unquote(qs["uddg"][0])
    return href


async def discover_urls_via_search(
    db: Database,
    wave_id: str,
    focus: str | None = None,
    max_queries: int = 90,
) -> dict[str, int]:
    """Discover hundreds of diverse real root domains using DuckDuckGo HTML + Bing RSS search."""
    queries = SEARCH_QUERY_PACKS
    if focus and focus != "all":
        matched = [q for q in queries if focus.lower() in q[2].lower() or focus.lower() in q[1].lower() or focus.lower() in q[0].lower()]
        if matched:
            queries = matched
        else:
            # Generate targeted dynamic queries for custom horizontal focus/occasion packs
            queries = [
                (f"{focus} conversation starter questions for friends", "bounty_hunter", focus),
                (f"best {focus} hangout discussion questions adults", "bounty_hunter", focus),
                (f"deep funny {focus} questions to ask friends", "bounty_hunter", focus),
                (f"unfiltered {focus} debate confession questions", "bounty_hunter", focus),
            ]
    queries = queries[:max_queries]

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9,ar;q=0.8",
    }

    enqueued = 0
    queries_ok = 0
    discovered_domains: set[str] = set()
    blocked_domains = {"duckduckgo.com", "bing.com", "google.com", "youtube.com", "facebook.com", "instagram.com", "pinterest.com", "tiktok.com", "amazon.com", "wikipedia.org"}

    async with httpx.AsyncClient(headers=headers, timeout=15.0, follow_redirects=True) as client:
        for query, hunter, hint in queries:
            urls_found: list[str] = []
            # Try Bing RSS first (very reliable, returns 10-20 diverse clean domains per query)
            try:
                bing_url = f"https://www.bing.com/search?q={quote_plus(query)}&format=rss"
                resp = await client.get(bing_url)
                if resp.status_code == 200 and "<item>" in resp.text:
                    feed = feedparser.parse(resp.text)
                    for entry in feed.entries[:18]:
                        link = (entry.get("link") or "").strip()
                        if link.startswith("http"):
                            urls_found.append(link)
            except Exception:
                pass

            # Also try DuckDuckGo HTML if Bing returned few results
            if len(urls_found) < 8:
                try:
                    ddg_resp = await client.post("https://html.duckduckgo.com/html/", data={"q": query})
                    if ddg_resp.status_code == 200:
                        soup = BeautifulSoup(ddg_resp.text, "lxml")
                        for a in soup.select("a.result__a")[:18]:
                            href = _decode_ddg_url(a.get("href") or "")
                            if href.startswith("http"):
                                urls_found.append(href)
                except Exception:
                    pass

            batch_items = []
            for u in urls_found:
                dom = extract_root_domain(u)
                if not dom or dom in blocked_domains:
                    continue
                discovered_domains.add(dom)
                batch_items.append(
                    {
                        "url": u,
                        "domain": dom,
                        "hunter_type": hunter,
                        "focus_hint": hint,
                        "priority": 75,
                        "depth": 0,
                        "discovered_from_url": f"search:{query[:60]}",
                    }
                )
            if batch_items:
                enqueued += db.enqueue_urls(batch_items, wave_id=wave_id)
                queries_ok += 1
            await asyncio.sleep(0.45)

    return {
        "search_queries_ok": queries_ok,
        "search_urls_enqueued": enqueued,
        "search_unique_domains": len(discovered_domains),
    }
