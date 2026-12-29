"""SQLite WAL state machine, schema management, FTS5 indexes, views, and query helpers."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .config import DEFAULT_DB_PATH, SLIDER_AXES
from .filters import extract_framing_template, normalize_whitespace, validate_record_for_production
from .taxonomy import TAXONOMY_ENTRIES

SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA foreign_keys = ON;
PRAGMA busy_timeout = 30000;

CREATE TABLE IF NOT EXISTS questions (
    id TEXT PRIMARY KEY,

    -- Bilingual Spoken-Ready Content (100% Parity Required for Production)
    text_en TEXT NOT NULL,
    text_ar TEXT NOT NULL DEFAULT '',
    follow_up_en TEXT,
    follow_up_ar TEXT,
    twist_variant_en TEXT,
    twist_variant_ar TEXT,
    dynamic_mode TEXT NOT NULL DEFAULT '',
    dynamic_text_en TEXT NOT NULL DEFAULT '',
    dynamic_text_ar TEXT NOT NULL DEFAULT '',
    choice_prompt_en TEXT NOT NULL DEFAULT '',
    choice_prompt_ar TEXT NOT NULL DEFAULT '',
    choice_options_en TEXT NOT NULL DEFAULT '[]',
    choice_options_ar TEXT NOT NULL DEFAULT '[]',
    text_nl TEXT NOT NULL DEFAULT '',
    follow_up_nl TEXT NOT NULL DEFAULT '',
    twist_variant_nl TEXT NOT NULL DEFAULT '',
    dynamic_text_nl TEXT NOT NULL DEFAULT '',
    choice_prompt_nl TEXT NOT NULL DEFAULT '',
    choice_options_nl TEXT NOT NULL DEFAULT '[]',
    text_nl_a2 TEXT NOT NULL DEFAULT '',
    follow_up_nl_a2 TEXT NOT NULL DEFAULT '',
    twist_variant_nl_a2 TEXT NOT NULL DEFAULT '',
    dynamic_text_nl_a2 TEXT NOT NULL DEFAULT '',
    choice_prompt_nl_a2 TEXT NOT NULL DEFAULT '',
    choice_options_nl_a2 TEXT NOT NULL DEFAULT '[]',

    original_language TEXT NOT NULL DEFAULT 'en',
    raw_text_original TEXT NOT NULL,

    -- Structural & Anti-Repetition Axes
    primary_category TEXT NOT NULL DEFAULT 'icebreaker',
    boundary_tier TEXT NOT NULL DEFAULT 'tier_1_universal_safe',
    concept_cluster_id TEXT NOT NULL DEFAULT 'unclustered',
    framing_template TEXT NOT NULL DEFAULT '',

    -- Continuous Slider Dimensions (0 to 100 integers, strictly anchor-calibrated)
    score_intellectual INTEGER NOT NULL DEFAULT 0 CHECK (score_intellectual BETWEEN 0 AND 100),
    score_embarrassing INTEGER NOT NULL DEFAULT 0 CHECK (score_embarrassing BETWEEN 0 AND 100),
    score_emotional_depth INTEGER NOT NULL DEFAULT 0 CHECK (score_emotional_depth BETWEEN 0 AND 100),
    score_sensitivity INTEGER NOT NULL DEFAULT 0 CHECK (score_sensitivity BETWEEN 0 AND 100),
    score_spice_unfiltered INTEGER NOT NULL DEFAULT 0 CHECK (score_spice_unfiltered BETWEEN 0 AND 100),
    score_familiarity_req INTEGER NOT NULL DEFAULT 0 CHECK (score_familiarity_req BETWEEN 0 AND 100),
    score_humor_playful INTEGER NOT NULL DEFAULT 0 CHECK (score_humor_playful BETWEEN 0 AND 100),
    score_controversy INTEGER NOT NULL DEFAULT 0 CHECK (score_controversy BETWEEN 0 AND 100),
    score_energy_pace INTEGER NOT NULL DEFAULT 0 CHECK (score_energy_pace BETWEEN 0 AND 100),

    -- Rich Multi-Dimensional Tagging (Indexed JSON arrays + normalized join table)
    vibe_tags TEXT NOT NULL DEFAULT '[]',
    relationship_tiers TEXT NOT NULL DEFAULT '[]',
    group_formats TEXT NOT NULL DEFAULT '[]',
    theme_flavors TEXT NOT NULL DEFAULT '["universal"]',
    is_theme_sprinkle BOOLEAN NOT NULL DEFAULT 0,
    answer_mechanic TEXT NOT NULL DEFAULT 'story',
    est_discussion_mins INTEGER NOT NULL DEFAULT 5,

    -- Collaborative Review, Quality, Localization & Provenance
    quality_score INTEGER NOT NULL DEFAULT 0 CHECK (quality_score BETWEEN 0 AND 100),
    playtest_engagement_score INTEGER NOT NULL DEFAULT 0 CHECK (playtest_engagement_score BETWEEN 0 AND 100),
    originality_score INTEGER NOT NULL DEFAULT 0 CHECK (originality_score BETWEEN 0 AND 100),
    translation_quality_score INTEGER NOT NULL DEFAULT 0 CHECK (translation_quality_score BETWEEN 0 AND 100),
    arabic_naturalness_score INTEGER NOT NULL DEFAULT 0 CHECK (arabic_naturalness_score BETWEEN 0 AND 100),
    rewrite_cycles INTEGER NOT NULL DEFAULT 0,
    retranslation_cycles INTEGER NOT NULL DEFAULT 0,
    agent_critique_log TEXT NOT NULL DEFAULT '[]',
    edit_status TEXT NOT NULL DEFAULT 'ai_refined',
    source_urls TEXT NOT NULL DEFAULT '[]',
    source_domain TEXT NOT NULL DEFAULT '',
    discovered_by_agent TEXT NOT NULL DEFAULT 'unknown',
    wave_id TEXT NOT NULL DEFAULT 'wave_0',
    status TEXT NOT NULL DEFAULT 'deduped',
    rejection_reason TEXT,
    claimed_at TIMESTAMP,
    claimed_by TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS tag_taxonomy (
    slug TEXT PRIMARY KEY,
    tag_group TEXT NOT NULL,
    label_en TEXT NOT NULL,
    label_ar TEXT NOT NULL,
    description_en TEXT NOT NULL,
    description_ar TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS question_tags (
    question_id TEXT NOT NULL,
    tag_slug TEXT NOT NULL,
    tag_group TEXT NOT NULL,
    PRIMARY KEY (question_id, tag_slug),
    FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE,
    FOREIGN KEY (tag_slug) REFERENCES tag_taxonomy(slug)
);

CREATE TABLE IF NOT EXISTS crawl_sources (
    domain TEXT PRIMARY KEY,
    hunter_type TEXT NOT NULL,
    urls_crawled INTEGER NOT NULL DEFAULT 0,
    candidates_extracted INTEGER NOT NULL DEFAULT 0,
    production_yield INTEGER NOT NULL DEFAULT 0,
    robots_allowed INTEGER NOT NULL DEFAULT 1,
    last_crawled_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS crawl_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT UNIQUE NOT NULL,
    domain TEXT NOT NULL,
    hunter_type TEXT NOT NULL,
    focus_hint TEXT NOT NULL DEFAULT '',
    priority INTEGER NOT NULL DEFAULT 50,
    depth INTEGER NOT NULL DEFAULT 0,
    discovered_from_url TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    http_status INTEGER,
    content_hash TEXT,
    candidates_found INTEGER NOT NULL DEFAULT 0,
    attempts INTEGER NOT NULL DEFAULT 0,
    wave_id TEXT NOT NULL DEFAULT 'wave_0',
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS raw_candidates (
    id TEXT PRIMARY KEY,
    raw_text TEXT NOT NULL,
    text_hash TEXT UNIQUE NOT NULL,
    language TEXT NOT NULL DEFAULT 'en',
    source_url TEXT NOT NULL,
    domain TEXT NOT NULL,
    hunter_type TEXT NOT NULL,
    focus_hint TEXT NOT NULL DEFAULT '',
    context_snippet TEXT,
    wave_id TEXT NOT NULL DEFAULT 'wave_0',
    status TEXT NOT NULL DEFAULT 'raw',
    question_id TEXT,
    rejection_reason TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS concept_clusters (
    cluster_id TEXT PRIMARY KEY,
    canonical_label TEXT NOT NULL,
    theme_hint TEXT NOT NULL DEFAULT 'universal',
    production_count INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS embeddings (
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    model_name TEXT NOT NULL,
    dim INTEGER NOT NULL,
    vector_blob BLOB NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (entity_type, entity_id)
);

CREATE TABLE IF NOT EXISTS wave_runs (
    wave_id TEXT PRIMARY KEY,
    mode TEXT NOT NULL,
    focus TEXT NOT NULL DEFAULT 'all',
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    finished_at TIMESTAMP,
    duration_seconds REAL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'running',
    stats_json TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS calibration_audits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    audit_type TEXT NOT NULL,
    wave_id TEXT NOT NULL,
    passed INTEGER NOT NULL DEFAULT 0,
    summary_json TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for high-throughput multi-agent state machine & app queries
CREATE INDEX IF NOT EXISTS idx_questions_status ON questions(status);
CREATE INDEX IF NOT EXISTS idx_questions_status_tier ON questions(status, boundary_tier);
CREATE INDEX IF NOT EXISTS idx_questions_category ON questions(primary_category);
CREATE INDEX IF NOT EXISTS idx_questions_cluster ON questions(concept_cluster_id);
CREATE INDEX IF NOT EXISTS idx_questions_wave ON questions(wave_id);
CREATE INDEX IF NOT EXISTS idx_questions_domain ON questions(source_domain);
CREATE INDEX IF NOT EXISTS idx_questions_template ON questions(framing_template);
CREATE INDEX IF NOT EXISTS idx_questions_sprinkle ON questions(is_theme_sprinkle);
CREATE INDEX IF NOT EXISTS idx_qtags_slug ON question_tags(tag_slug, question_id);
CREATE INDEX IF NOT EXISTS idx_qtags_group ON question_tags(tag_group, tag_slug);
CREATE INDEX IF NOT EXISTS idx_crawl_queue_status_prio ON crawl_queue(status, priority DESC);
CREATE INDEX IF NOT EXISTS idx_crawl_queue_domain ON crawl_queue(domain);
CREATE INDEX IF NOT EXISTS idx_raw_candidates_status ON raw_candidates(status);
CREATE INDEX IF NOT EXISTS idx_raw_candidates_domain ON raw_candidates(domain);
CREATE INDEX IF NOT EXISTS idx_embeddings_type ON embeddings(entity_type);

-- FTS5 Virtual Tables for Bilingual Full-Text Search
CREATE VIRTUAL TABLE IF NOT EXISTS questions_fts_en USING fts5(
    question_id UNINDEXED,
    text_en,
    follow_up_en,
    twist_variant_en,
    tokenize='unicode61'
);

CREATE VIRTUAL TABLE IF NOT EXISTS questions_fts_ar USING fts5(
    question_id UNINDEXED,
    text_ar,
    follow_up_ar,
    twist_variant_ar,
    tokenize='unicode61'
);

-- Pre-built App Preset Views
CREATE VIEW IF NOT EXISTS v_production_questions AS
SELECT * FROM questions WHERE status = 'production';

CREATE VIEW IF NOT EXISTS v_preset_office_safe AS
SELECT * FROM questions
WHERE status = 'production'
  AND boundary_tier = 'tier_1_universal_safe'
  AND score_spice_unfiltered <= 20
  AND score_embarrassing <= 35;

CREATE VIEW IF NOT EXISTS v_preset_casual_friends AS
SELECT * FROM questions
WHERE status = 'production'
  AND boundary_tier IN ('tier_1_universal_safe', 'tier_2_casual_candid', 'tier_3_bold_personal');

CREATE VIEW IF NOT EXISTS v_preset_deep_midnight AS
SELECT * FROM questions
WHERE status = 'production'
  AND score_emotional_depth >= 65
  AND boundary_tier IN ('tier_3_bold_personal', 'tier_4_spicy_deep', 'tier_5_no_limits');

CREATE VIEW IF NOT EXISTS v_preset_theme_sprinkles AS
SELECT * FROM questions
WHERE status = 'production'
  AND is_theme_sprinkle = 1;

CREATE VIEW IF NOT EXISTS v_preset_maximum_no_limits AS
SELECT * FROM questions
WHERE status = 'production'
  AND boundary_tier IN ('tier_4_spicy_deep', 'tier_5_no_limits');
"""


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def text_sha256(text: str) -> str:
    norm = normalize_whitespace(text).lower()
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


class Database:
    """Thread/process-safe SQLite WAL state machine wrapper."""

    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=60.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA busy_timeout = 60000;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA_SQL)
            for entry in TAXONOMY_ENTRIES:
                conn.execute(
                    """
                    INSERT INTO tag_taxonomy (slug, tag_group, label_en, label_ar, description_en, description_ar)
                    VALUES (:slug, :tag_group, :label_en, :label_ar, :description_en, :description_ar)
                    ON CONFLICT(slug) DO UPDATE SET
                        tag_group=excluded.tag_group,
                        label_en=excluded.label_en,
                        label_ar=excluded.label_ar,
                        description_en=excluded.description_en,
                        description_ar=excluded.description_ar
                    """,
                    entry,
                )

    def start_wave(self, wave_id: str, mode: str, focus: str = "all") -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO wave_runs (wave_id, mode, focus, started_at, status, stats_json)
                VALUES (?, ?, ?, ?, 'running', '{}')
                ON CONFLICT(wave_id) DO UPDATE SET
                    status='running',
                    mode=excluded.mode,
                    focus=excluded.focus
                """,
                (wave_id, mode, focus, utcnow_iso()),
            )

    def finish_wave(self, wave_id: str, stats: dict[str, Any], status: str = "completed") -> None:
        with self.connect() as conn:
            row = conn.execute("SELECT started_at FROM wave_runs WHERE wave_id = ?", (wave_id,)).fetchone()
            now_dt = datetime.now(timezone.utc)
            dur = 0.0
            if row and row["started_at"]:
                try:
                    start_dt = datetime.strptime(row["started_at"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
                    dur = max(0.0, (now_dt - start_dt).total_seconds())
                except ValueError:
                    dur = 0.0
            conn.execute(
                """
                UPDATE wave_runs
                SET finished_at = ?, duration_seconds = ?, status = ?, stats_json = ?
                WHERE wave_id = ?
                """,
                (utcnow_iso(), round(dur, 2), status, json.dumps(stats, ensure_ascii=False), wave_id),
            )

    def enqueue_urls(self, items: list[dict[str, Any]], wave_id: str = "wave_0") -> int:
        inserted = 0
        with self.connect() as conn:
            for item in items:
                try:
                    cur = conn.execute(
                        """
                        INSERT OR IGNORE INTO crawl_queue
                            (url, domain, hunter_type, focus_hint, priority, depth, discovered_from_url, wave_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            item["url"],
                            item["domain"],
                            item.get("hunter_type", "general"),
                            item.get("focus_hint", ""),
                            int(item.get("priority", 50)),
                            int(item.get("depth", 0)),
                            item.get("discovered_from_url"),
                            wave_id,
                        ),
                    )
                    if cur.rowcount > 0:
                        inserted += 1
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO crawl_sources (domain, hunter_type)
                        VALUES (?, ?)
                        """,
                        (item["domain"], item.get("hunter_type", "general")),
                    )
                except sqlite3.Error:
                    continue
        return inserted

    def add_raw_candidates(self, candidates: list[dict[str, Any]], wave_id: str = "wave_0") -> int:
        inserted = 0
        with self.connect() as conn:
            for c in candidates:
                raw_text = normalize_whitespace(c["raw_text"])
                if len(raw_text) < 12 or len(raw_text) > 450:
                    continue
                thash = text_sha256(raw_text)
                cid = str(uuid.uuid4())
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO raw_candidates
                        (id, raw_text, text_hash, language, source_url, domain, hunter_type, focus_hint, context_snippet, wave_id)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cid,
                        raw_text,
                        thash,
                        c.get("language", "en"),
                        c["source_url"],
                        c["domain"],
                        c.get("hunter_type", "general"),
                        c.get("focus_hint", ""),
                        (c.get("context_snippet") or "")[:400],
                        wave_id,
                    ),
                )
                if cur.rowcount > 0:
                    inserted += 1
                    conn.execute(
                        """
                        INSERT INTO crawl_sources (domain, hunter_type, candidates_extracted, last_crawled_at)
                        VALUES (?, ?, 1, ?)
                        ON CONFLICT(domain) DO UPDATE SET
                            candidates_extracted = candidates_extracted + 1,
                            last_crawled_at = excluded.last_crawled_at
                        """,
                        (c["domain"], c.get("hunter_type", "general"), utcnow_iso()),
                    )
        return inserted

    def promote_raw_to_question(
        self,
        raw_id: str,
        raw_text: str,
        language: str,
        source_url: str,
        domain: str,
        hunter_type: str,
        wave_id: str,
        focus_hint: str = "",
    ) -> str:
        qid = str(uuid.uuid4())
        text_en = raw_text if language == "en" else ""
        text_ar = raw_text if language == "ar" else ""
        template = extract_framing_template(text_en) if text_en else ""
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO questions (
                    id, text_en, text_ar, original_language, raw_text_original,
                    framing_template, source_urls, source_domain, discovered_by_agent,
                    wave_id, status, agent_critique_log
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'deduped', ?)
                """,
                (
                    qid,
                    text_en,
                    text_ar,
                    language,
                    raw_text,
                    template,
                    json.dumps([source_url], ensure_ascii=False),
                    domain,
                    hunter_type,
                    wave_id,
                    json.dumps(
                        [{"agent": "agent_deduper", "action": "admitted", "focus_hint": focus_hint, "ts": utcnow_iso()}],
                        ensure_ascii=False,
                    ),
                ),
            )
            conn.execute(
                "UPDATE raw_candidates SET status = 'promoted', question_id = ? WHERE id = ?",
                (qid, raw_id),
            )
        return qid

    def sync_question_tags(self, conn: sqlite3.Connection, question_id: str, row: dict[str, Any]) -> None:
        conn.execute("DELETE FROM question_tags WHERE question_id = ?", (question_id,))
        tag_pairs: list[tuple[str, str]] = []
        if row.get("boundary_tier"):
            tag_pairs.append((row["boundary_tier"], "boundary"))
        for col, group in (
            ("vibe_tags", "vibe"),
            ("relationship_tiers", "relationship"),
            ("group_formats", "group_format"),
            ("theme_flavors", "theme_flavor"),
        ):
            val = row.get(col)
            items = json.loads(val) if isinstance(val, str) else (val or [])
            for slug in items:
                tag_pairs.append((slug, group))
        for slug, group in tag_pairs:
            conn.execute(
                """
                INSERT OR IGNORE INTO question_tags (question_id, tag_slug, tag_group)
                SELECT ?, slug, tag_group FROM tag_taxonomy WHERE slug = ?
                """,
                (question_id, slug),
            )

    def sync_fts_for_question(self, conn: sqlite3.Connection, q: dict[str, Any]) -> None:
        qid = q["id"]
        conn.execute("DELETE FROM questions_fts_en WHERE question_id = ?", (qid,))
        conn.execute("DELETE FROM questions_fts_ar WHERE question_id = ?", (qid,))
        if q.get("status") == "production":
            conn.execute(
                "INSERT INTO questions_fts_en (question_id, text_en, follow_up_en, twist_variant_en) VALUES (?, ?, ?, ?)",
                (qid, q.get("text_en") or "", q.get("follow_up_en") or "", q.get("twist_variant_en") or ""),
            )
            conn.execute(
                "INSERT INTO questions_fts_ar (question_id, text_ar, follow_up_ar, twist_variant_ar) VALUES (?, ?, ?, ?)",
                (qid, q.get("text_ar") or "", q.get("follow_up_ar") or "", q.get("twist_variant_ar") or ""),
            )

    def rebuild_all_fts_and_clusters(self) -> dict[str, int]:
        with self.connect() as conn:
            conn.execute("DELETE FROM questions_fts_en")
            conn.execute("DELETE FROM questions_fts_ar")
            rows = conn.execute("SELECT * FROM questions WHERE status = 'production'").fetchall()
            for r in rows:
                d = dict(r)
                self.sync_question_tags(conn, d["id"], d)
                self.sync_fts_for_question(conn, d)

            # Refresh concept_clusters production counts
            conn.execute("UPDATE concept_clusters SET production_count = 0")
            cluster_counts = conn.execute(
                """
                SELECT concept_cluster_id, COUNT(*) AS cnt, MAX(theme_flavors) AS tf
                FROM questions
                WHERE status = 'production'
                GROUP BY concept_cluster_id
                """
            ).fetchall()
            for c in cluster_counts:
                cid = c["concept_cluster_id"] or "unclustered"
                conn.execute(
                    """
                    INSERT INTO concept_clusters (cluster_id, canonical_label, theme_hint, production_count)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(cluster_id) DO UPDATE SET production_count = excluded.production_count
                    """,
                    (cid, cid.replace("_", " ").title(), c["tf"] or "universal", c["cnt"]),
                )

            # Refresh crawl_sources production_yield
            conn.execute("UPDATE crawl_sources SET production_yield = 0")
            dom_counts = conn.execute(
                """
                SELECT source_domain, COUNT(*) AS cnt
                FROM questions
                WHERE status = 'production' AND source_domain != ''
                GROUP BY source_domain
                """
            ).fetchall()
            for d in dom_counts:
                conn.execute(
                    """
                    INSERT INTO crawl_sources (domain, hunter_type, production_yield)
                    VALUES (?, 'mixed', ?)
                    ON CONFLICT(domain) DO UPDATE SET production_yield = excluded.production_yield
                    """,
                    (d["source_domain"], d["cnt"]),
                )
            return {"production_count": len(rows), "clusters": len(cluster_counts), "domains": len(dom_counts)}

    def append_critique(self, conn: sqlite3.Connection, question_id: str, entry: dict[str, Any]) -> None:
        row = conn.execute("SELECT agent_critique_log FROM questions WHERE id = ?", (question_id,)).fetchone()
        log_list = json.loads(row["agent_critique_log"] or "[]") if row else []
        entry["ts"] = utcnow_iso()
        log_list.append(entry)
        conn.execute(
            "UPDATE questions SET agent_critique_log = ?, updated_at = ? WHERE id = ?",
            (json.dumps(log_list, ensure_ascii=False), utcnow_iso(), question_id),
        )

    def try_promote_bilingual_verified(self, question_ids: list[str] | None = None) -> dict[str, Any]:
        """Run deterministic promotion gate on bilingual_verified records."""
        promoted = 0
        failed: dict[str, int] = {}
        with self.connect() as conn:
            if question_ids:
                placeholders = ",".join("?" for _ in question_ids)
                rows = conn.execute(
                    f"SELECT * FROM questions WHERE status = 'bilingual_verified' AND id IN ({placeholders})",
                    question_ids,
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM questions WHERE status = 'bilingual_verified'").fetchall()

            for r in rows:
                d = dict(r)
                parsed = dict(d)
                for col in ("vibe_tags", "relationship_tiers", "group_formats", "theme_flavors"):
                    parsed[col] = json.loads(d[col] or "[]")
                errs = validate_record_for_production(parsed)
                if not errs:
                    tpl = extract_framing_template(d["text_en"])
                    conn.execute(
                        "UPDATE questions SET status = 'production', framing_template = ?, updated_at = ? WHERE id = ?",
                        (tpl, utcnow_iso(), d["id"]),
                    )
                    d["status"] = "production"
                    self.sync_question_tags(conn, d["id"], d)
                    self.sync_fts_for_question(conn, d)
                    self.append_critique(conn, d["id"], {"agent": "promotion_gate", "action": "promoted"})
                    promoted += 1
                else:
                    # Route specific recoverable issues back to appropriate agent
                    ar_only = all(e.startswith(("ar:", "follow_up_ar:", "translation_", "arabic_naturalness_")) for e in errs)
                    if ar_only and int(d["retranslation_cycles"]) < 2:
                        conn.execute(
                            "UPDATE questions SET status = 'needs_retranslation', updated_at = ? WHERE id = ?",
                            (utcnow_iso(), d["id"]),
                        )
                        self.append_critique(
                            conn,
                            d["id"],
                            {"agent": "promotion_gate", "action": "bounce_retranslation", "errors": errs},
                        )
                    else:
                        reason = "; ".join(errs[:5])
                        conn.execute(
                            "UPDATE questions SET status = 'rejected', rejection_reason = ?, updated_at = ? WHERE id = ?",
                            (reason, utcnow_iso(), d["id"]),
                        )
                        self.append_critique(
                            conn,
                            d["id"],
                            {"agent": "promotion_gate", "action": "rejected", "errors": errs},
                        )
                    for e in errs:
                        key = e.split(":")[0]
                        failed[key] = failed.get(key, 0) + 1
        return {"promoted": promoted, "failed_breakdown": failed}

    def query_deck_weighted_soft_ranking(
        self,
        allowed_boundary_tiers: list[str],
        target_sliders: dict[str, int],
        slider_weights: dict[str, float] | None = None,
        required_relationship: str | None = None,
        theme_sprinkle_ratio: float = 0.20,
        preferred_themes: list[str] | None = None,
        seen_ids: set[str] | None = None,
        deck_size: int = 40,
    ) -> list[dict[str, Any]]:
        """Reference App Query: Hard filters on boundary_tier/seen_ids + weighted-distance soft ranking + cluster spacing."""
        weights = slider_weights or {axis: 1.0 for axis in target_sliders}
        seen = seen_ids or set()
        placeholders = ",".join("?" for _ in allowed_boundary_tiers)

        dist_terms = []
        params: list[Any] = []
        for axis, target in target_sliders.items():
            if axis in SLIDER_AXES:
                w = float(weights.get(axis, 1.0))
                dist_terms.append(f"({w} * ABS({axis} - ?))")
                params.append(int(target))
        distance_expr = " + ".join(dist_terms) if dist_terms else "0"

        sql = f"""
        SELECT q.*,
               ({distance_expr}) - (0.15 * q.quality_score) - (0.10 * q.playtest_engagement_score) AS rank_cost
        FROM questions q
        WHERE q.status = 'production'
          AND q.boundary_tier IN ({placeholders})
        ORDER BY rank_cost ASC, q.quality_score DESC
        LIMIT 800
        """
        params.extend(allowed_boundary_tiers)

        with self.connect() as conn:
            rows = [dict(r) for r in conn.execute(sql, params).fetchall()]

        # Filter seen_ids and optional relationship tier
        pool = []
        for r in rows:
            if r["id"] in seen:
                continue
            if required_relationship:
                rels = json.loads(r["relationship_tiers"] or "[]")
                if required_relationship not in rels:
                    continue
            pool.append(r)

        # Separate universal vs preferred theme sprinkles, enforce concept_cluster_id anti-repetition spacing
        want_sprinkles = int(round(deck_size * theme_sprinkle_ratio))
        want_universal = deck_size - want_sprinkles

        pref_set = set(preferred_themes or [])
        sprinkle_candidates = []
        universal_candidates = []
        for r in pool:
            tfs = set(json.loads(r["theme_flavors"] or '["universal"]'))
            if r["is_theme_sprinkle"] and (not pref_set or bool(tfs & pref_set)):
                sprinkle_candidates.append(r)
            elif not r["is_theme_sprinkle"]:
                universal_candidates.append(r)

        selected: list[dict[str, Any]] = []
        used_clusters: set[str] = set()
        used_ids: set[str] = set()

        def pick_from(candidates: list[dict[str, Any]], quota: int) -> None:
            taken = 0
            for item in candidates:
                if taken >= quota:
                    break
                cid = item["concept_cluster_id"]
                if item["id"] in used_ids or (cid != "unclustered" and cid in used_clusters):
                    continue
                selected.append(item)
                used_ids.add(item["id"])
                if cid != "unclustered":
                    used_clusters.add(cid)
                taken += 1

        pick_from(universal_candidates, want_universal)
        pick_from(sprinkle_candidates, want_sprinkles)
        # Backfill if either bucket was short
        if len(selected) < deck_size:
            pick_from(pool, deck_size - len(selected))

        return selected[:deck_size]

    def get_status_counts(self) -> dict[str, Any]:
        with self.connect() as conn:
            q_counts = {
                r["status"]: r["cnt"]
                for r in conn.execute("SELECT status, COUNT(*) AS cnt FROM questions GROUP BY status").fetchall()
            }
            raw_counts = {
                r["status"]: r["cnt"]
                for r in conn.execute("SELECT status, COUNT(*) AS cnt FROM raw_candidates GROUP BY status").fetchall()
            }
            crawl_counts = {
                r["status"]: r["cnt"]
                for r in conn.execute("SELECT status, COUNT(*) AS cnt FROM crawl_queue GROUP BY status").fetchall()
            }
            domains = conn.execute(
                "SELECT COUNT(DISTINCT source_domain) AS d FROM questions WHERE status = 'production' AND source_domain != ''"
            ).fetchone()["d"]
            raw_domains = conn.execute("SELECT COUNT(DISTINCT domain) AS d FROM raw_candidates").fetchone()["d"]
            waves = [dict(r) for r in conn.execute("SELECT * FROM wave_runs ORDER BY started_at DESC LIMIT 10").fetchall()]
            return {
                "questions": q_counts,
                "raw_candidates": raw_counts,
                "crawl_queue": crawl_counts,
                "production_unique_domains": domains,
                "raw_unique_domains": raw_domains,
                "recent_waves": waves,
            }
