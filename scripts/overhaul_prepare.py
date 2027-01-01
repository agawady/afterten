"""Phase 1 preparation for the Human Voice & Clarity Overhaul:
1. Safely backs up data/engine.sqlite -> data/engine_backup_pre_human_overhaul.sqlite
2. Fetches ALL Firestore feedback documents (up/down/skip) and syncs into SQLite question_feedback
3. Exports upvoted_anchors.json (protected & boosted) and downvoted_targets.json (172 cards for Neon XHigh triage)
"""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
import sys
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from question_engine.config import DEFAULT_DB_PATH
from question_engine.db import Database

OUT_DIR = PROJECT_ROOT / "data" / "human_overhaul"
BACKUP_PATH = PROJECT_ROOT / "data" / "engine_backup_pre_human_overhaul.sqlite"


def fs_val(v: dict):
    if "stringValue" in v:
        return v["stringValue"]
    if "integerValue" in v:
        return int(v["integerValue"])
    if "doubleValue" in v:
        return float(v["doubleValue"])
    if "booleanValue" in v:
        return v["booleanValue"]
    if "timestampValue" in v:
        return v["timestampValue"]
    if "nullValue" in v:
        return None
    if "arrayValue" in v:
        return [fs_val(x) for x in v["arrayValue"].get("values", [])]
    if "mapValue" in v:
        return {k: fs_val(x) for k, x in v["mapValue"].get("fields", {}).items()}
    return str(v)


def fetch_firestore_feedback() -> list[dict]:
    cfg_txt = (PROJECT_ROOT / "docs" / "js" / "firebaseConfig.js").read_text(encoding="utf-8")
    api_key = re.search(r'apiKey:\s*"([^"]+)"', cfg_txt).group(1)
    project_id = re.search(r'projectId:\s*"([^"]+)"', cfg_txt).group(1)

    auth_req = urllib.request.Request(
        f"https://identitytoolkit.googleapis.com/v1/accounts:signUp?key={api_key}",
        data=b'{"returnSecureToken":true}',
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    id_token = json.loads(urllib.request.urlopen(auth_req, timeout=20).read().decode("utf-8"))["idToken"]

    docs: list[dict] = []
    pt = ""
    while True:
        qs = "pageSize=300" + (f"&pageToken={urllib.parse.quote(pt)}" if pt else "")
        url = f"https://firestore.googleapis.com/v1/projects/{project_id}/databases/(default)/documents/feedback?{qs}"
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {id_token}"})
        payload = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
        for d in payload.get("documents", []):
            fields = {k: fs_val(v) for k, v in d.get("fields", {}).items()}
            fields["_doc_id"] = d["name"].rsplit("/", 1)[-1]
            docs.append(fields)
        pt = payload.get("nextPageToken", "")
        if not pt:
            break
    return docs


def _safe_list(val) -> list[str]:
    if not val:
        return []
    if isinstance(val, list):
        return [str(x) for x in val]
    try:
        parsed = json.loads(str(val))
        return [str(x) for x in parsed] if isinstance(parsed, list) else []
    except Exception:
        return []


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "downvoted_verdicts").mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "dup_verdicts").mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "humanize_t5").mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "humanize_t14").mkdir(parents=True, exist_ok=True)

    if not BACKUP_PATH.exists():
        shutil.copy2(DEFAULT_DB_PATH, BACKUP_PATH)
        print(f"Backed up DB -> {BACKUP_PATH} ({BACKUP_PATH.stat().st_size:,} bytes)")
    else:
        print(f"Backup already exists -> {BACKUP_PATH} ({BACKUP_PATH.stat().st_size:,} bytes)")

    fb_docs = fetch_firestore_feedback()
    (OUT_DIR / "firestore_feedback.json").write_text(
        json.dumps({"count": len(fb_docs), "docs": fb_docs}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # Sync into SQLite question_feedback table (idempotent)
    db = Database(DEFAULT_DB_PATH)
    with db.connect() as conn:
        fb_cols = [r[1] for r in conn.execute("PRAGMA table_info(question_feedback)").fetchall()]
        existing_pairs = set()
        if "question_id" in fb_cols and "voted_at" in fb_cols:
            existing_pairs = {
                (r[0], r[1]) for r in conn.execute("SELECT question_id, voted_at FROM question_feedback").fetchall()
            }
            inserted_fb = 0
            for d in fb_docs:
                qid = d.get("question_id")
                v_at = d.get("voted_at") or ""
                if not qid or (qid, v_at) in existing_pairs:
                    continue
                row_data = {
                    "question_id": qid,
                    "vote": d.get("vote") or "",
                    "reason": d.get("reason") or "",
                    "language": d.get("language") or "ar",
                    "room_code": d.get("room_code") or "",
                    "preset": d.get("preset") or "",
                    "boundary_tier": d.get("boundary_tier") or "",
                    "voted_at": v_at,
                }
                use_cols = [c for c in row_data if c in fb_cols]
                col_sql = ", ".join(use_cols)
                ph = ", ".join("?" * len(use_cols))
                try:
                    conn.execute(f"INSERT INTO question_feedback ({col_sql}) VALUES ({ph})", [row_data[c] for c in use_cols])
                    inserted_fb += 1
                except Exception:
                    pass
            print(f"Synced {inserted_fb} new rows into SQLite question_feedback (cols={fb_cols})")

        # Aggregate per question_id
        up_ids: set[str] = set()
        down_map: dict[str, list[str]] = {}
        skip_ids: set[str] = set()
        for d in fb_docs:
            qid = d.get("question_id")
            if not qid:
                continue
            v = d.get("vote")
            if v == "up":
                up_ids.add(qid)
            elif v == "down":
                down_map.setdefault(qid, [])
                if d.get("reason"):
                    down_map[qid].append(d["reason"])
            elif v == "skip":
                skip_ids.add(qid)

        # If a card has BOTH up and down, keep it in upvoted (protected)
        pure_down_ids = [qid for qid in down_map if qid not in up_ids]

        all_cols = """
            id, status, boundary_tier, primary_category, answer_mechanic, wave_id,
            quality_score, playtest_engagement_score, originality_score,
            translation_quality_score, arabic_naturalness_score,
            text_en, text_ar, text_nl, text_nl_a2,
            follow_up_en, follow_up_ar, follow_up_nl, follow_up_nl_a2,
            twist_variant_en, twist_variant_ar, twist_variant_nl, twist_variant_nl_a2,
            dynamic_mode, dynamic_text_en, dynamic_text_ar, dynamic_text_nl, dynamic_text_nl_a2,
            choice_prompt_en, choice_prompt_ar, choice_prompt_nl, choice_prompt_nl_a2,
            choice_options_en, choice_options_ar, choice_options_nl, choice_options_nl_a2,
            vibe_tags
        """

        def fetch_cards(ids_list: list[str]) -> list[dict]:
            if not ids_list:
                return []
            ph = ",".join("?" * len(ids_list))
            out = []
            for r in conn.execute(f"SELECT {all_cols} FROM questions WHERE status='production' AND id IN ({ph})", ids_list):
                d = dict(r)
                for lc in ("vibe_tags", "choice_options_en", "choice_options_ar", "choice_options_nl", "choice_options_nl_a2"):
                    d[lc] = _safe_list(d.get(lc))
                out.append(d)
            return out

        up_cards = fetch_cards(sorted(up_ids))
        down_cards = fetch_cards(sorted(pure_down_ids))
        for dc in down_cards:
            dc["down_reasons"] = down_map.get(dc["id"], [])

    (OUT_DIR / "upvoted_anchors.json").write_text(
        json.dumps({"count": len(up_cards), "ids": [c["id"] for c in up_cards], "cards": up_cards}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (OUT_DIR / "downvoted_targets.json").write_text(
        json.dumps({"count": len(down_cards), "cards": down_cards}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    votes = Counter(d.get("vote") for d in fb_docs)
    print(json.dumps({
        "firestore_total": len(fb_docs),
        "votes": dict(votes),
        "upvoted_live_protected": len(up_cards),
        "downvoted_live_targets": len(down_cards),
        "skipped_unique": len(skip_ids),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
