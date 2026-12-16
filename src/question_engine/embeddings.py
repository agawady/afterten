"""Fast ONNX dense semantic embeddings, exact cosine deduplication, and concept clustering."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np

from .config import (
    COSINE_BORDERLINE_LOW,
    COSINE_HARD_DUPLICATE_THRESHOLD,
    EMBEDDING_DIM,
    EMBEDDING_MODEL_NAME,
)
from .db import Database

logger = logging.getLogger(__name__)


class EmbeddingEngine:
    """Lazy-loaded ONNX fastembed engine for 384-dim L2-normalized semantic embeddings."""

    def __init__(self, db: Database, model_name: str = EMBEDDING_MODEL_NAME) -> None:
        self.db = db
        self.model_name = model_name
        self._model = None

    def _load_model(self):
        if self._model is None:
            from fastembed import TextEmbedding

            self._model = TextEmbedding(model_name=self.model_name)
        return self._model

    def encode(self, texts: list[str], batch_size: int = 128) -> np.ndarray:
        if not texts:
            return np.zeros((0, EMBEDDING_DIM), dtype=np.float32)
        model = self._load_model()
        vecs = list(model.embed(texts, batch_size=batch_size))
        arr = np.asarray(vecs, dtype=np.float32)
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        return arr / norms

    def save_embeddings(self, entity_type: str, ids: list[str], vectors: np.ndarray) -> None:
        if not ids:
            return
        with self.db.connect() as conn:
            for eid, vec in zip(ids, vectors):
                blob = np.asarray(vec, dtype=np.float32).tobytes()
                conn.execute(
                    """
                    INSERT OR REPLACE INTO embeddings (entity_type, entity_id, model_name, dim, vector_blob)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (entity_type, eid, self.model_name, int(vec.shape[0]), blob),
                )

    def load_embeddings(self, entity_type: str, entity_ids: list[str] | None = None) -> tuple[list[str], np.ndarray]:
        with self.db.connect() as conn:
            if entity_ids is not None:
                if not entity_ids:
                    return [], np.zeros((0, EMBEDDING_DIM), dtype=np.float32)
                placeholders = ",".join("?" for _ in entity_ids)
                rows = conn.execute(
                    f"SELECT entity_id, vector_blob FROM embeddings WHERE entity_type = ? AND entity_id IN ({placeholders})",
                    [entity_type, *entity_ids],
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT entity_id, vector_blob FROM embeddings WHERE entity_type = ?",
                    (entity_type,),
                ).fetchall()
        if not rows:
            return [], np.zeros((0, EMBEDDING_DIM), dtype=np.float32)
        ids = [r["entity_id"] for r in rows]
        mat = np.vstack([np.frombuffer(r["vector_blob"], dtype=np.float32) for r in rows])
        return ids, mat

    def ensure_question_embeddings(self, statuses: tuple[str, ...] = ("production", "bilingual_verified", "localized", "tagged_and_calibrated", "tagged", "playtested", "refined", "deduped")) -> int:
        placeholders = ",".join("?" for _ in statuses)
        with self.db.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT q.id, COALESCE(NULLIF(q.text_en, ''), q.raw_text_original) AS txt
                FROM questions q
                LEFT JOIN embeddings e ON e.entity_type = 'question' AND e.entity_id = q.id
                WHERE q.status IN ({placeholders}) AND e.entity_id IS NULL
                """,
                statuses,
            ).fetchall()
        if not rows:
            return 0
        ids = [r["id"] for r in rows]
        texts = [r["txt"] for r in rows]
        vecs = self.encode(texts)
        self.save_embeddings("question", ids, vecs)
        return len(ids)

    def refresh_question_embeddings(self, question_ids: list[str]) -> int:
        if not question_ids:
            return 0
        placeholders = ",".join("?" for _ in question_ids)
        with self.db.connect() as conn:
            rows = conn.execute(
                f"SELECT id, COALESCE(NULLIF(text_en, ''), raw_text_original) AS txt FROM questions WHERE id IN ({placeholders})",
                question_ids,
            ).fetchall()
        if not rows:
            return 0
        ids = [r["id"] for r in rows]
        texts = [r["txt"] for r in rows]
        vecs = self.encode(texts)
        self.save_embeddings("question", ids, vecs)
        return len(ids)

    def dedupe_raw_candidates(
        self,
        wave_id: str,
        limit: int = 5000,
        threshold: float = COSINE_HARD_DUPLICATE_THRESHOLD,
        hunter_filter: str | None = None,
    ) -> dict[str, int]:
        """Semantically deduplicate raw_candidates against existing questions AND each other."""
        self.ensure_question_embeddings()
        with self.db.connect() as conn:
            active_ids = [
                r["id"]
                for r in conn.execute(
                    "SELECT id FROM questions WHERE status NOT IN ('rejected', 'archived_duplicate')"
                ).fetchall()
            ]
            where = "WHERE status = 'raw'"
            params: list[Any] = []
            if hunter_filter:
                where += " AND hunter_type = ?"
                params.append(hunter_filter)
            params.append(limit)
            raw_rows = conn.execute(
                f"SELECT * FROM raw_candidates {where} ORDER BY created_at ASC LIMIT ?",
                params,
            ).fetchall()

        if not raw_rows:
            return {"processed": 0, "promoted": 0, "duplicates": 0, "prefilter_rejected": 0}

        from .filters import check_cliche_banlist, check_internet_speak, check_trivia_impostor

        kept_rows: list[dict[str, Any]] = []
        prefilter_rejected = 0
        with self.db.connect() as conn:
            for r in raw_rows:
                d = dict(r)
                txt = d["raw_text"]
                reason = None
                if d["language"] == "en":
                    cliche = check_cliche_banlist(txt)
                    if cliche:
                        reason = cliche
                    elif check_trivia_impostor(txt):
                        reason = "trivia_impostor"
                if reason:
                    conn.execute(
                        "UPDATE raw_candidates SET status = 'rejected', rejection_reason = ? WHERE id = ?",
                        (reason, d["id"]),
                    )
                    prefilter_rejected += 1
                else:
                    kept_rows.append(d)

        if not kept_rows:
            return {"processed": len(raw_rows), "promoted": 0, "duplicates": 0, "prefilter_rejected": prefilter_rejected}

        _, existing_mat = self.load_embeddings("question", active_ids)
        cand_vecs = self.encode([r["raw_text"] for r in kept_rows])

        promoted = 0
        duplicates = 0
        accepted_vecs: list[np.ndarray] = []

        # Batch check against existing_mat first for speed
        max_existing_sim = np.zeros(len(kept_rows), dtype=np.float32)
        if existing_mat.shape[0] > 0:
            chunk = 1024
            for i in range(0, len(kept_rows), chunk):
                sims = cand_vecs[i : i + chunk] @ existing_mat.T
                max_existing_sim[i : i + chunk] = sims.max(axis=1)

        accepted_qids: list[str] = []
        accepted_vlist: list[np.ndarray] = []

        for idx, row in enumerate(kept_rows):
            if row["language"] == "ar":
                # BGE-small is English-only; avoid false [UNK] cosine collisions on Arabic text (exact text_hash already deduped).
                qid = self.db.promote_raw_to_question(
                    raw_id=row["id"],
                    raw_text=row["raw_text"],
                    language=row["language"],
                    source_url=row["source_url"],
                    domain=row["domain"],
                    hunter_type=row["hunter_type"],
                    wave_id=wave_id,
                    focus_hint=row.get("focus_hint", ""),
                )
                promoted += 1
                continue

            if float(max_existing_sim[idx]) >= threshold:
                with self.db.connect() as conn:
                    conn.execute(
                        "UPDATE raw_candidates SET status = 'duplicate', rejection_reason = ? WHERE id = ?",
                        (f"cosine_existing:{max_existing_sim[idx]:.3f}", row["id"]),
                    )
                duplicates += 1
                continue

            vec = cand_vecs[idx]
            if accepted_vecs:
                acc_mat = np.asarray(accepted_vecs, dtype=np.float32)
                sim_new = float((acc_mat @ vec).max())
                if sim_new >= threshold:
                    with self.db.connect() as conn:
                        conn.execute(
                            "UPDATE raw_candidates SET status = 'duplicate', rejection_reason = ? WHERE id = ?",
                            (f"cosine_batch:{sim_new:.3f}", row["id"]),
                        )
                    duplicates += 1
                    continue

            qid = self.db.promote_raw_to_question(
                raw_id=row["id"],
                raw_text=row["raw_text"],
                language=row["language"],
                source_url=row["source_url"],
                domain=row["domain"],
                hunter_type=row["hunter_type"],
                wave_id=wave_id,
                focus_hint=row.get("focus_hint", ""),
            )
            accepted_vecs.append(vec)
            accepted_qids.append(qid)
            accepted_vlist.append(vec)
            promoted += 1

        if accepted_qids:
            self.save_embeddings("question", accepted_qids, np.asarray(accepted_vlist, dtype=np.float32))

        return {
            "processed": len(raw_rows),
            "promoted": promoted,
            "duplicates": duplicates,
            "prefilter_rejected": prefilter_rejected,
        }

    def dedupe_stratified_balanced(
        self,
        wave_id: str,
        limit: int = 3000,
        threshold: float = COSINE_HARD_DUPLICATE_THRESHOLD,
        max_per_domain_first_pass: int = 12,
    ) -> dict[str, Any]:
        """Round-robin stratified deduplication across ALL unique domains, focus hints, and EN+AR languages."""
        self.ensure_question_embeddings()
        with self.db.connect() as conn:
            active_ids = [
                r["id"]
                for r in conn.execute(
                    "SELECT id FROM questions WHERE status NOT IN ('rejected', 'archived_duplicate')"
                ).fetchall()
            ]
            # Pull a wide domain-interleaved pool using SQL window ROW_NUMBER() per domain
            raw_rows = conn.execute(
                """
                WITH ranked AS (
                    SELECT *,
                           ROW_NUMBER() OVER (PARTITION BY domain ORDER BY RANDOM()) AS dom_rn,
                           ROW_NUMBER() OVER (PARTITION BY focus_hint ORDER BY RANDOM()) AS focus_rn
                    FROM raw_candidates
                    WHERE status = 'raw'
                )
                SELECT * FROM ranked
                ORDER BY
                    CASE WHEN dom_rn <= ? THEN 0 ELSE 1 END ASC,
                    dom_rn ASC,
                    focus_rn ASC
                LIMIT ?
                """,
                (max_per_domain_first_pass, limit),
            ).fetchall()

        if not raw_rows:
            return {"processed": 0, "promoted": 0, "duplicates": 0, "prefilter_rejected": 0, "unique_domains_promoted": 0}

        from .filters import check_cliche_banlist, check_trivia_impostor
        import re

        tech_faq_junk_re = re.compile(
            r"\b(?:api key|sql|python|javascript|linux|windows 11|wifi|router|ip address|troubleshoot|error code|refund|shipping|warranty|customer service|discount code|coupon|how do i install|how to fix|browser cache|github|docker|kubernetes|html|css|pricing plan|subscription fee|free trial|sign in|reset password|delivery time)\b",
            re.I,
        )

        kept_rows: list[dict[str, Any]] = []
        prefilter_rejected = 0
        with self.db.connect() as conn:
            for r in raw_rows:
                d = dict(r)
                txt = d["raw_text"]
                reason = None
                if d["language"] == "en":
                    cliche = check_cliche_banlist(txt)
                    if cliche:
                        reason = cliche
                    elif check_trivia_impostor(txt):
                        reason = "trivia_impostor"
                    elif tech_faq_junk_re.search(txt):
                        reason = "tech_or_faq_noise"
                if reason:
                    conn.execute(
                        "UPDATE raw_candidates SET status = 'rejected', rejection_reason = ? WHERE id = ?",
                        (reason, d["id"]),
                    )
                    prefilter_rejected += 1
                else:
                    kept_rows.append(d)

        if not kept_rows:
            return {"processed": len(raw_rows), "promoted": 0, "duplicates": 0, "prefilter_rejected": prefilter_rejected, "unique_domains_promoted": 0}

        _, existing_mat = self.load_embeddings("question", active_ids)
        cand_vecs = self.encode([r["raw_text"] for r in kept_rows])

        # Zero-shot ONNX hangout-signal relevance scoring (keeps social/personal/debate/spicy/themed prompts, drops dry FAQs)
        hangout_anchors = [
            "What harmless moment from years ago still makes you cringe at 2 AM?",
            "Who in this room would be the worst person to get trapped in an elevator with?",
            "What truth about yourself took you way too many years to finally admit?",
            "What is the pettiest, most shameless thing you have ever done that nobody knows?",
            "What unpopular opinion about movies, food, or travel will you defend forever?",
            "What small habit instantly makes you judge someone a little?",
            "Would you rather know how you die or when you die, and why?",
            "What childhood memory feels totally fake now even though it really happened?",
            "What is the wildest confession you have never told your closest friends?",
            "What movie, song, or book secretly shaped how you expect adult life to feel?",
            "What is the most chaotic group trip or dinner story you still laugh about?",
            "What is a weird money habit or guilty pleasure you refuse to give up?",
            "Who in this room is most likely to survive a zombie apocalypse or ruin a group trip?",
            "What is the boldest, most unfiltered bedroom or dating confession you have never told anyone?",
            "What ethical dilemma or philosophical question genuinely splits your brain in half?",
            "What funny workplace disaster or coworker story still makes you laugh out loud?",
            "What dark-humor hypothetical would you argue about at 2 AM with best friends?",
        ]
        anchor_mat = self.encode(hangout_anchors)
        rel_scores = (cand_vecs @ anchor_mat.T).max(axis=1)

        # Keep English candidates with hangout cosine >= 0.51; keep ALL Arabic candidates (BGE-small is English-centric)
        filtered_indices = []
        with self.db.connect() as conn:
            for idx, row in enumerate(kept_rows):
                if row["language"] == "en" and float(rel_scores[idx]) < 0.51:
                    conn.execute(
                        "UPDATE raw_candidates SET status = 'rejected', rejection_reason = ? WHERE id = ?",
                        (f"low_hangout_signal:{rel_scores[idx]:.3f}", row["id"]),
                    )
                    prefilter_rejected += 1
                else:
                    filtered_indices.append(idx)

        kept_rows = [kept_rows[i] for i in filtered_indices]
        cand_vecs = cand_vecs[filtered_indices] if filtered_indices else np.zeros((0, EMBEDDING_DIM), dtype=np.float32)
        if not kept_rows:
            return {"processed": len(raw_rows), "promoted": 0, "duplicates": 0, "prefilter_rejected": prefilter_rejected, "unique_domains_promoted": 0}

        max_existing_sim = np.zeros(len(kept_rows), dtype=np.float32)
        if existing_mat.shape[0] > 0:
            chunk = 1024
            for i in range(0, len(kept_rows), chunk):
                sims = cand_vecs[i : i + chunk] @ existing_mat.T
                max_existing_sim[i : i + chunk] = sims.max(axis=1)

        promoted = 0
        duplicates = 0
        accepted_vecs: list[np.ndarray] = []
        accepted_qids: list[str] = []
        accepted_vlist: list[np.ndarray] = []
        promoted_domains: set[str] = set()

        for idx, row in enumerate(kept_rows):
            if row["language"] == "ar":
                # BGE-small is English-only; avoid false [UNK] cosine collisions on Arabic text (exact text_hash already deduped).
                qid = self.db.promote_raw_to_question(
                    raw_id=row["id"],
                    raw_text=row["raw_text"],
                    language=row["language"],
                    source_url=row["source_url"],
                    domain=row["domain"],
                    hunter_type=row["hunter_type"],
                    wave_id=wave_id,
                    focus_hint=row.get("focus_hint", ""),
                )
                promoted_domains.add(row["domain"])
                promoted += 1
                continue

            if float(max_existing_sim[idx]) >= threshold:
                with self.db.connect() as conn:
                    conn.execute(
                        "UPDATE raw_candidates SET status = 'duplicate', rejection_reason = ? WHERE id = ?",
                        (f"cosine_existing:{max_existing_sim[idx]:.3f}", row["id"]),
                    )
                duplicates += 1
                continue

            vec = cand_vecs[idx]
            if accepted_vecs:
                acc_mat = np.asarray(accepted_vecs, dtype=np.float32)
                sim_new = float((acc_mat @ vec).max())
                if sim_new >= threshold:
                    with self.db.connect() as conn:
                        conn.execute(
                            "UPDATE raw_candidates SET status = 'duplicate', rejection_reason = ? WHERE id = ?",
                            (f"cosine_batch:{sim_new:.3f}", row["id"]),
                        )
                    duplicates += 1
                    continue

            qid = self.db.promote_raw_to_question(
                raw_id=row["id"],
                raw_text=row["raw_text"],
                language=row["language"],
                source_url=row["source_url"],
                domain=row["domain"],
                hunter_type=row["hunter_type"],
                wave_id=wave_id,
                focus_hint=row.get("focus_hint", ""),
            )
            accepted_vecs.append(vec)
            accepted_qids.append(qid)
            accepted_vlist.append(vec)
            promoted_domains.add(row["domain"])
            promoted += 1

        if accepted_qids:
            self.save_embeddings("question", accepted_qids, np.asarray(accepted_vlist, dtype=np.float32))

        return {
            "processed": len(raw_rows),
            "promoted": promoted,
            "duplicates": duplicates,
            "prefilter_rejected": prefilter_rejected,
            "unique_domains_promoted": len(promoted_domains),
        }

    def scan_production_similarity(
        self,
        hard_threshold: float = COSINE_HARD_DUPLICATE_THRESHOLD,
        borderline_low: float = COSINE_BORDERLINE_LOW,
        max_borderline_pairs: int = 2000,
    ) -> dict[str, Any]:
        """Exact all-pairs cosine scan over all production questions."""
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT id, text_en, quality_score, playtest_engagement_score FROM questions WHERE status = 'production'"
            ).fetchall()
        if not rows:
            return {"count": 0, "hard_duplicates": [], "borderline_pairs": []}

        q_map = {r["id"]: dict(r) for r in rows}
        ids = list(q_map.keys())
        self.refresh_question_embeddings(ids)
        loaded_ids, mat = self.load_embeddings("question", ids)
        n = len(loaded_ids)

        hard_dupes: list[dict[str, Any]] = []
        borderline: list[dict[str, Any]] = []
        chunk = 1024

        for i in range(0, n, chunk):
            end_i = min(i + chunk, n)
            sims = mat[i:end_i] @ mat.T
            for local_r in range(end_i - i):
                global_r = i + local_r
                row_sims = sims[local_r]
                # Only upper triangle (global_c > global_r)
                high_cols = np.where(row_sims[global_r + 1 :] >= borderline_low)[0] + (global_r + 1)
                for global_c in high_cols:
                    score = float(row_sims[global_c])
                    id_a = loaded_ids[global_r]
                    id_b = loaded_ids[global_c]
                    pair = {
                        "id_a": id_a,
                        "id_b": id_b,
                        "text_a": q_map[id_a]["text_en"],
                        "text_b": q_map[id_b]["text_en"],
                        "score_a": q_map[id_a]["quality_score"],
                        "score_b": q_map[id_b]["quality_score"],
                        "cosine": round(score, 4),
                    }
                    if score >= hard_threshold:
                        hard_dupes.append(pair)
                    elif len(borderline) < max_borderline_pairs:
                        borderline.append(pair)

        return {
            "count": n,
            "hard_duplicates": hard_dupes,
            "borderline_pairs": borderline,
        }

    def archive_hard_duplicates(self, hard_duplicates: list[dict[str, Any]]) -> int:
        """Keep the higher-quality question in each >=0.83 pair and archive the redundant one."""
        archived: set[str] = set()
        with self.db.connect() as conn:
            for pair in sorted(hard_duplicates, key=lambda p: -p["cosine"]):
                a, b = pair["id_a"], pair["id_b"]
                if a in archived or b in archived:
                    continue
                drop = b if pair["score_a"] >= pair["score_b"] else a
                keep = a if drop == b else b
                conn.execute(
                    "UPDATE questions SET status = 'archived_duplicate', rejection_reason = ? WHERE id = ?",
                    (f"hard_cosine_dup_of:{keep}:{pair['cosine']}", drop),
                )
                self.db.append_critique(
                    conn,
                    drop,
                    {"agent": "agent_deduper", "action": "archived_duplicate", "kept_id": keep, "cosine": pair["cosine"]},
                )
                archived.add(drop)
        return len(archived)
