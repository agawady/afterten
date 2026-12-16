"""Import exported web feedback JSON (or pasted GitHub Issue JSON payloads) into SQLite `data/engine.sqlite`."""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from question_engine.config import DEFAULT_DB_PATH

FEEDBACK_SCHEMA = """
CREATE TABLE IF NOT EXISTS question_feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id TEXT NOT NULL,
    vote TEXT NOT NULL CHECK(vote IN ('up', 'down', 'skip')),
    reason TEXT,
    language TEXT,
    room_code TEXT,
    preset TEXT,
    boundary_tier TEXT,
    player_name TEXT,
    voted_at TEXT,
    imported_at TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_feedback_dedupe
    ON question_feedback(question_id, vote, COALESCE(room_code, ''), COALESCE(player_name, ''), COALESCE(voted_at, ''));
CREATE INDEX IF NOT EXISTS idx_feedback_qid ON question_feedback(question_id);
"""


def _extract_events(raw_text: str) -> list[dict[str, Any]]:
    """Accept raw JSON array, `{events: [...]}` object, or GitHub Issue markdown wrapping a JSON code block."""
    text = raw_text.strip()
    if "```json" in text:
        start = text.index("```json") + len("```json")
        end = text.index("```", start)
        text = text[start:end].strip()
    elif "```" in text:
        start = text.index("```") + 3
        end = text.index("```", start)
        text = text[start:end].strip()

    parsed = json.loads(text)
    if isinstance(parsed, list):
        return parsed
    if isinstance(parsed, dict):
        if isinstance(parsed.get("events"), list):
            return parsed["events"]
        if isinstance(parsed.get("feedback"), list):
            return parsed["feedback"]
    raise ValueError("Input JSON must be a list of feedback events or an object containing 'events'.")


def import_events(db_path: Path, events: list[dict[str, Any]]) -> dict[str, int]:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    inserted = 0
    skipped = 0

    conn = sqlite3.connect(str(db_path))
    conn.executescript(FEEDBACK_SCHEMA)
    for ev in events:
        qid = (ev.get("question_id") or ev.get("qid") or "").strip()
        vote = (ev.get("vote") or "").strip().lower()
        if not qid or vote not in ("up", "down", "skip"):
            skipped += 1
            continue
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO question_feedback
                (question_id, vote, reason, language, room_code, preset, boundary_tier, player_name, voted_at, imported_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                qid,
                vote,
                (ev.get("reason") or "").strip() or None,
                (ev.get("language") or ev.get("lang") or "").strip() or None,
                (ev.get("room_code") or ev.get("room") or "").strip() or None,
                (ev.get("preset") or "").strip() or None,
                (ev.get("boundary_tier") or ev.get("tier") or "").strip() or None,
                (ev.get("player_name") or ev.get("player") or "").strip() or None,
                (ev.get("voted_at") or ev.get("ts") or "").strip() or None,
                now,
            ),
        )
        if cur.rowcount > 0:
            inserted += 1
        else:
            skipped += 1

    conn.commit()
    summary_rows = conn.execute(
        """
        SELECT vote, COUNT(*) FROM question_feedback GROUP BY vote
        """
    ).fetchall()
    top_flagged = conn.execute(
        """
        SELECT f.question_id, COUNT(*) AS downs, q.text_en
        FROM question_feedback f
        LEFT JOIN questions q ON q.id = f.question_id
        WHERE f.vote = 'down'
        GROUP BY f.question_id
        ORDER BY downs DESC
        LIMIT 10
        """
    ).fetchall()
    conn.close()

    print(f"Imported {inserted} new feedback events ({skipped} skipped/duplicate).")
    print("DB total votes by type:", dict(summary_rows))
    if top_flagged:
        print("\nTop Disliked Questions:")
        for qid, downs, txt in top_flagged:
            print(f"  [{downs} down] {qid}: {(txt or '')[:90]}")
    return {"inserted": inserted, "skipped": skipped}


def main() -> None:
    parser = argparse.ArgumentParser(description="Import Majlis web feedback JSON into engine.sqlite")
    parser.add_argument("file", type=Path, help="Path to exported feedback JSON or GitHub Issue markdown/text")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH, help="SQLite database path")
    args = parser.parse_args()

    raw = args.file.read_text(encoding="utf-8-sig")
    events = _extract_events(raw)
    import_events(args.db, events)


if __name__ == "__main__":
    main()
