"""Phase 2 preparation: build tight, non-chaining semantic duplicate micro-groups across ALL live production cards.

Strategy:
  - Tier 5: inspect ALL pairs with cosine >= 0.74 (aggressive anti-repetition for T5!)
  - Tiers 1-4: inspect ALL pairs with cosine >= 0.78, plus same-tier pairs >= 0.76
  - Uses tight star/clique greedy micro-grouping (max 6 cards per group, minimum pairwise edge >= threshold to anchor)
    so unrelated cards NEVER chain together into giant blobs!
  - Excludes cards already marked QUARANTINE in Phase 1 (downvoted_verdicts).
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from question_engine.config import DEFAULT_DB_PATH
from question_engine.db import Database
from question_engine.embeddings import EmbeddingEngine

BASE = PROJECT_ROOT / "data" / "human_overhaul"


def main() -> None:
    up_ids = set(json.loads((BASE / "upvoted_anchors.json").read_text(encoding="utf-8")).get("ids", []))
    quar_ids: set[str] = set()
    for f in sorted((BASE / "downvoted_verdicts").glob("chunk_*.json")):
        for d in json.loads(f.read_text(encoding="utf-8")).get("decisions", []):
            if d.get("verdict") == "QUARANTINE":
                quar_ids.add(d["id"])

    db = Database(DEFAULT_DB_PATH)
    with db.connect() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT id, boundary_tier, primary_category, wave_id, quality_score,
                       text_en, text_ar, dynamic_mode, choice_prompt_en
                FROM questions
                WHERE status = 'production'
                """
            ).fetchall()
            if r["id"] not in quar_ids
        ]

    by_id = {r["id"]: r for r in rows}
    ids = [r["id"] for r in rows]
    emb = EmbeddingEngine(db)
    loaded_ids, mat = emb.load_embeddings("question", ids)
    n = len(loaded_ids)
    tiers = [by_id[qid]["boundary_tier"] for qid in loaded_ids]

    # Collect high-similarity edges cleanly in chunks
    neighbors: dict[int, list[tuple[int, float]]] = defaultdict(list)
    bs = 1024
    for s in range(0, n, bs):
        e = min(n, s + bs)
        blk = mat[s:e] @ mat.T
        rs, cs = np.where(blk >= 0.74)
        for ri, cj in zip(rs, cs):
            gi = s + int(ri)
            gj = int(cj)
            if gj <= gi:
                continue
            sim = float(blk[ri, cj])
            same_tier = tiers[gi] == tiers[gj]
            both_t5 = tiers[gi] == "tier_5_no_limits" and tiers[gj] == "tier_5_no_limits"
            keep_edge = (
                (both_t5 and sim >= 0.74)
                or (same_tier and sim >= 0.765)
                or (sim >= 0.785)
            )
            if keep_edge:
                neighbors[gi].append((gj, sim))
                neighbors[gj].append((gi, sim))

    # Build tight non-chaining micro-groups (max 6 cards per group, sorted by highest pair similarity)
    # Priority: nodes with highest max similarity first
    node_order = sorted(
        neighbors.keys(),
        key=lambda u: (-max(sim for _, sim in neighbors[u]), -len(neighbors[u])),
    )
    assigned: set[int] = set()
    groups: list[dict] = []

    for anchor in node_order:
        if anchor in assigned:
            continue
        cands = sorted(
            [(v, sim) for v, sim in neighbors[anchor] if v not in assigned],
            key=lambda x: -x[1],
        )
        if not cands:
            continue
        members = [anchor]
        max_sim = cands[0][1]
        for v, sim in cands[:5]:
            members.append(v)
        for m in members:
            assigned.add(m)

        cards_info = []
        for m in members:
            r = by_id[loaded_ids[m]]
            cards_info.append(
                {
                    "id": r["id"],
                    "tier": r["boundary_tier"],
                    "cat": r["primary_category"],
                    "wave": r["wave_id"] or "",
                    "q": r["quality_score"],
                    "w_ar": len((r["text_ar"] or "").split()),
                    "upvoted": r["id"] in up_ids,
                    "has_choice": bool(r.get("choice_prompt_en")),
                    "has_dyn": bool(r.get("dynamic_mode")),
                    "ar": r["text_ar"],
                    "en": r["text_en"],
                }
            )
        groups.append(
            {
                "group_id": len(groups) + 1,
                "max_cos": round(max_sim, 3),
                "has_t5": any(c["tier"] == "tier_5_no_limits" for c in cards_info),
                "cards": cards_info,
            }
        )

    out_path = BASE / "dup_groups.json"
    out_path.write_text(json.dumps({"group_count": len(groups), "total_cards_in_groups": sum(len(g["cards"]) for g in groups), "groups": groups}, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        json.dumps(
            {
                "live_scanned": n,
                "excluded_phase1_quar": len(quar_ids),
                "dup_groups": len(groups),
                "t5_groups": sum(1 for g in groups if g["has_t5"]),
                "total_cards_in_groups": sum(len(g["cards"]) for g in groups),
                "avg_group_size": round(sum(len(g["cards"]) for g in groups) / max(1, len(groups)), 2),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
