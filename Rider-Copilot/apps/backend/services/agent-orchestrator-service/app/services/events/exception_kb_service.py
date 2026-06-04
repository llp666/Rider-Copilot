from __future__ import annotations

import hashlib
import json
import math
import os
import re
from threading import Lock
from pathlib import Path

import httpx
import psycopg


def _normalize_text(text: str) -> str:
    lowered = text.lower()
    lowered = re.sub(r"\s+", "", lowered)
    lowered = re.sub(r"[^\w\u4e00-\u9fff]", "", lowered)
    return lowered


def _tokenize(text: str) -> set[str]:
    clean = _normalize_text(text)
    if not clean:
        return set()
    chunks = {clean[i : i + 2] for i in range(max(1, len(clean) - 1))}
    chunks.add(clean)
    return chunks


class ExceptionKnowledgeBaseService:
    """Persistent vector knowledge base for repeated-event recall."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._entries: list[dict] = []
        self._backend = os.getenv("NOWGO_EXCEPTION_KB_BACKEND", "file").strip().lower()
        self._db_path = Path(__file__).resolve().parents[7] / "data" / "exception_vector_db.jsonl"
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._pg_dsn = (
            os.getenv("NOWGO_PG_DSN", "").strip()
            or os.getenv("NOWGO_POSTGRES_DSN", "").strip()
            or os.getenv("DATABASE_URL", "").strip()
        )
        self._embedding_model = os.getenv("NOWGO_EMBEDDING_MODEL", "text-embedding-3-small").strip()
        self._min_similarity = float(os.getenv("NOWGO_EXCEPTION_KB_MIN_SIMILARITY", "0.4"))
        if self._backend == "pgvector":
            if not self._init_pgvector():
                self._backend = "file"
                self._load()
        else:
            self._load()

    def _init_pgvector(self) -> bool:
        if not self._pg_dsn:
            return False
        try:
            with psycopg.connect(self._pg_dsn, connect_timeout=2) as conn:
                with conn.cursor() as cur:
                    cur.execute("CREATE EXTENSION IF NOT EXISTS vector")
                    cur.execute(
                        """
                        CREATE TABLE IF NOT EXISTS exception_event_vectors (
                            id BIGSERIAL PRIMARY KEY,
                            rider_id TEXT NOT NULL,
                            event_type TEXT NOT NULL,
                            message TEXT NOT NULL,
                            normalized TEXT NOT NULL,
                            embedding VECTOR(96) NOT NULL,
                            count INTEGER NOT NULL DEFAULT 1,
                            last_strategy TEXT NOT NULL,
                            last_severity TEXT NOT NULL,
                            last_delay_minutes INTEGER NULL,
                            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                            UNIQUE (rider_id, event_type, normalized)
                        )
                        """
                    )
                    cur.execute(
                        """
                        CREATE INDEX IF NOT EXISTS idx_exception_event_vectors_lookup
                        ON exception_event_vectors (rider_id, event_type)
                        """
                    )
                conn.commit()
            return True
        except Exception:
            return False

    def _load(self) -> None:
        if not self._db_path.is_file():
            return
        rows: list[dict] = []
        for line in self._db_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
                if isinstance(row, dict) and isinstance(row.get("embedding"), list):
                    rows.append(row)
            except Exception:
                continue
        self._entries = rows[-2000:]

    def _persist(self) -> None:
        rows: list[dict] = []
        for e in self._entries[-2000:]:
            row = dict(e)
            tokens = row.get("tokens")
            if isinstance(tokens, set):
                row["tokens"] = sorted(tokens)
            rows.append(row)
        content = "\n".join(json.dumps(e, ensure_ascii=False) for e in rows)
        self._db_path.write_text(content + ("\n" if content else ""), encoding="utf-8")

    @staticmethod
    def _cosine(a: list[float], b: list[float]) -> float:
        if not a or not b or len(a) != len(b):
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(y * y for y in b))
        if na == 0 or nb == 0:
            return 0.0
        return dot / (na * nb)

    @staticmethod
    def _hash_embedding(text: str, dim: int = 96) -> list[float]:
        clean = _normalize_text(text)
        vec = [0.0] * dim
        if not clean:
            return vec
        for i in range(max(1, len(clean) - 1)):
            gram = clean[i : i + 2]
            digest = hashlib.sha256(gram.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:2], "big") % dim
            sign = 1.0 if digest[2] % 2 == 0 else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(x * x for x in vec))
        if norm == 0:
            return vec
        return [x / norm for x in vec]

    def _remote_embedding(self, text: str) -> list[float] | None:
        api_key = os.getenv("NOWGO_OPENAI_API_KEY", "").strip()
        if not api_key:
            return None
        base = os.getenv("NOWGO_OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        url = f"{base}/embeddings"
        try:
            with httpx.Client(timeout=6.0) as client:
                resp = client.post(
                    url,
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                    json={"model": self._embedding_model, "input": text},
                )
            if resp.status_code != 200:
                return None
            body = resp.json()
            data = body.get("data") or []
            if not data:
                return None
            emb = data[0].get("embedding")
            if isinstance(emb, list) and emb and all(isinstance(x, (int, float)) for x in emb):
                return [float(x) for x in emb]
        except Exception:
            return None
        return None

    def _embedding(self, text: str) -> list[float]:
        emb = self._remote_embedding(text)
        if emb:
            return emb
        return self._hash_embedding(text)

    def ingest(
        self,
        *,
        rider_id: str,
        event_type: str,
        message: str,
        severity: str,
        recommended_strategy: str,
        delay_minutes: int | None,
    ) -> None:
        normalized = _normalize_text(message)
        embedding = self._embedding(message)
        if self._backend == "pgvector":
            self._ingest_pgvector(
                rider_id=rider_id,
                event_type=event_type,
                message=message,
                normalized=normalized,
                embedding=embedding,
                severity=severity,
                recommended_strategy=recommended_strategy,
                delay_minutes=delay_minutes,
            )
            return
        with self._lock:
            for e in reversed(self._entries):
                if e["rider_id"] == rider_id and e["event_type"] == event_type and e["normalized"] == normalized:
                    e["count"] = int(e.get("count", 1)) + 1
                    e["last_strategy"] = recommended_strategy
                    e["last_severity"] = severity
                    e["last_delay_minutes"] = delay_minutes
                    e["embedding"] = embedding
                    self._persist()
                    return
            self._entries.append(
                {
                    "rider_id": rider_id,
                    "event_type": event_type,
                    "message": message,
                    "normalized": normalized,
                    "tokens": sorted(_tokenize(message)),
                    "embedding": embedding,
                    "count": 1,
                    "last_strategy": recommended_strategy,
                    "last_severity": severity,
                    "last_delay_minutes": delay_minutes,
                }
            )
            if len(self._entries) > 2000:
                self._entries = self._entries[-2000:]
            self._persist()

    def recall(self, *, rider_id: str, event_type: str, message: str) -> dict | None:
        if self._backend == "pgvector":
            hit = self._recall_pgvector(rider_id=rider_id, event_type=event_type, message=message)
            if hit is not None:
                return hit
            return None
        target_vec = self._embedding(message)
        best: tuple[float, dict] | None = None
        with self._lock:
            for e in self._entries:
                if e["rider_id"] != rider_id or e["event_type"] != event_type:
                    continue
                score = self._cosine(target_vec, list(e.get("embedding") or []))
                if best is None or score > best[0]:
                    best = (score, e)
        if not best:
            return None
        score, entry = best
        if score < self._min_similarity:
            return None
        return {
            "hit_count": int(entry.get("count", 1)),
            "similarity": round(score, 3),
            "last_strategy": entry.get("last_strategy", ""),
            "last_severity": entry.get("last_severity", ""),
            "last_delay_minutes": entry.get("last_delay_minutes"),
            "source_message": entry.get("message", ""),
        }

    @staticmethod
    def _as_pgvector_literal(embedding: list[float]) -> str:
        # pgvector accepts textual literal like: [0.1,0.2,...]
        return "[" + ",".join(f"{x:.8f}" for x in embedding) + "]"

    def _ingest_pgvector(
        self,
        *,
        rider_id: str,
        event_type: str,
        message: str,
        normalized: str,
        embedding: list[float],
        severity: str,
        recommended_strategy: str,
        delay_minutes: int | None,
    ) -> None:
        if not self._pg_dsn:
            return
        emb = self._as_pgvector_literal(embedding)
        try:
            with psycopg.connect(self._pg_dsn, connect_timeout=2) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO exception_event_vectors (
                            rider_id, event_type, message, normalized, embedding, count,
                            last_strategy, last_severity, last_delay_minutes, updated_at
                        )
                        VALUES (%s, %s, %s, %s, %s::vector, 1, %s, %s, %s, NOW())
                        ON CONFLICT (rider_id, event_type, normalized)
                        DO UPDATE SET
                            message = EXCLUDED.message,
                            embedding = EXCLUDED.embedding,
                            count = exception_event_vectors.count + 1,
                            last_strategy = EXCLUDED.last_strategy,
                            last_severity = EXCLUDED.last_severity,
                            last_delay_minutes = EXCLUDED.last_delay_minutes,
                            updated_at = NOW()
                        """,
                        (
                            rider_id,
                            event_type,
                            message,
                            normalized,
                            emb,
                            recommended_strategy,
                            severity,
                            delay_minutes,
                        ),
                    )
                conn.commit()
        except Exception:
            # pgvector failed at runtime, degrade gracefully
            self._backend = "file"
            self._load()
            self.ingest(
                rider_id=rider_id,
                event_type=event_type,
                message=message,
                severity=severity,
                recommended_strategy=recommended_strategy,
                delay_minutes=delay_minutes,
            )

    def _recall_pgvector(self, *, rider_id: str, event_type: str, message: str) -> dict | None:
        if not self._pg_dsn:
            return None
        emb = self._as_pgvector_literal(self._embedding(message))
        try:
            with psycopg.connect(self._pg_dsn, connect_timeout=2) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT
                            message,
                            count,
                            last_strategy,
                            last_severity,
                            last_delay_minutes,
                            1 - (embedding <=> %s::vector) AS similarity
                        FROM exception_event_vectors
                        WHERE rider_id = %s AND event_type = %s
                        ORDER BY embedding <=> %s::vector ASC
                        LIMIT 1
                        """,
                        (emb, rider_id, event_type, emb),
                    )
                    row = cur.fetchone()
            if not row:
                return None
            source_message, hit_count, last_strategy, last_severity, last_delay_minutes, similarity = row
            score = float(similarity or 0.0)
            if score < self._min_similarity:
                return None
            return {
                "hit_count": int(hit_count or 1),
                "similarity": round(score, 3),
                "last_strategy": str(last_strategy or ""),
                "last_severity": str(last_severity or ""),
                "last_delay_minutes": last_delay_minutes,
                "source_message": str(source_message or ""),
            }
        except Exception:
            return None
