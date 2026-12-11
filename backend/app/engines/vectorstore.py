"""Vector similarity stores.

The default store is an in-memory normalized cosine index (numpy matrix
multiplication) — fast enough for thousands of references and requiring no
infrastructure. A pgvector-backed store is provided for managed deployments;
it is selected automatically when DATABASE_URL is configured and asyncpg is
installed. Both implement the same tiny `search` contract.
"""

from __future__ import annotations

import logging
from typing import Protocol

import numpy as np

logger = logging.getLogger("fictional_twin.vectorstore")


class SearchHit:
    __slots__ = ("id", "score")

    def __init__(self, id: str, score: float) -> None:
        self.id = id
        self.score = float(score)

    def __repr__(self) -> str:  # pragma: no cover
        return f"SearchHit({self.id!r}, {self.score:.4f})"


class VectorIndex(Protocol):
    name: str

    def search(self, vector: np.ndarray, k: int) -> list[SearchHit]: ...


class InMemoryIndex:
    name = "in-memory-cosine"

    def __init__(self, ids: list[str], vectors: np.ndarray) -> None:
        self.ids = ids
        self.matrix = np.asarray(vectors, dtype=np.float32)
        norms = np.linalg.norm(self.matrix, axis=1, keepdims=True)
        self.matrix = self.matrix / np.maximum(norms, 1e-8)

    def search(self, vector: np.ndarray, k: int) -> list[SearchHit]:
        query = np.asarray(vector, dtype=np.float32)
        query = query / max(float(np.linalg.norm(query)), 1e-8)
        scores = self.matrix @ query
        k = min(int(k), len(self.ids))
        if k <= 0:
            return []
        idx = np.argpartition(-scores, k - 1)[:k]
        idx = idx[np.argsort(-scores[idx])]
        return [SearchHit(self.ids[int(i)], float(scores[int(i)])) for i in idx]


class PgVectorIndex:
    """Managed pgvector store (optional): `SELECT id, 1 - (embedding <=> q)`."""

    name = "pgvector"

    def __init__(self, database_url: str) -> None:
        import asyncio

        import asyncpg  # type: ignore[import-not-found]

        self._asyncpg = asyncpg
        self._url = database_url
        self._pool = asyncio.get_event_loop().run_until_complete(asyncpg.create_pool(database_url))

    async def setup(self, ids: list[str], vectors: np.ndarray) -> None:
        async with self._pool.acquire() as conn:
            await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
            await conn.execute(
                """CREATE TABLE IF NOT EXISTS character_embeddings (
                       id TEXT PRIMARY KEY, embedding vector NOT NULL)"""
            )
            await conn.execute("TRUNCATE character_embeddings")
            dim = vectors.shape[1]
            await conn.execute(
                f"ALTER TABLE character_embeddings ALTER COLUMN embedding TYPE vector({dim})"
            )
            await conn.executemany(
                "INSERT INTO character_embeddings (id, embedding) VALUES ($1, $2)",
                [(id, "[" + ",".join(str(float(v)) for v in vec) + "]") for id, vec in zip(ids, vectors)],
            )
            await conn.execute(
                "CREATE INDEX IF NOT EXISTS character_embeddings_idx ON character_embeddings USING hnsw (embedding vector_cosine_ops)"
            )

    def search(self, vector: np.ndarray, k: int) -> list[SearchHit]:
        import asyncio

        async def _run() -> list[SearchHit]:
            literal = "[" + ",".join(str(float(v)) for v in vector) + "]"
            async with self._pool.acquire() as conn:
                rows = await conn.fetch(
                    "SELECT id, 1 - (embedding <=> $1::vector) AS score "
                    "FROM character_embeddings ORDER BY embedding <=> $1::vector LIMIT $2",
                    literal,
                    int(k),
                )
            return [SearchHit(row["id"], float(row["score"])) for row in rows]

        return asyncio.get_event_loop().run_until_complete(_run())


def build_index(ids: list[str], vectors: np.ndarray, database_url: str | None = None) -> VectorIndex:
    if database_url:
        try:
            store = PgVectorIndex(database_url)
            import asyncio

            loop = asyncio.get_event_loop()
            if loop.is_running():
                logger.warning("pgvector setup skipped (event loop already running); using in-memory index")
            else:
                loop.run_until_complete(store.setup(ids, vectors))
                return store
        except Exception as exc:  # noqa: BLE001 - optional dependency / DB
            logger.warning("pgvector unavailable (%s); using in-memory index", exc)
    return InMemoryIndex(ids, vectors)
