# Architecture & extension notes

## Request flow

```
Browser
  | POST /api/analyze (multipart, <=10MB)         GET /api/analyze/{job_id} (poll ~700ms)
  v
FastAPI route  --> RateLimiter --> in-memory Job --> asyncio task
                                      |
                                      v
                   decode -> detect face -> align crop -> appearance embedding
                                      |
                                      v
                   standardized query vector --> VectorIndex.search (cosine)
                                      |
                                      v
                   top 4 Characters --> narrative (score, explanation, badges)
                                      |
                                      v
                   result JSON (job.status=complete) --> frontend result view
```

Uploaded bytes are dereferenced in the job's `finally` block. The job itself is removed after
`JOB_TTL_SECONDS`. There is no object storage of selfies by default.

## Index build

At startup `MultiverseEngine.initialize()`:

1. loads the PSV catalog (skipping malformed/duplicate rows),
2. renders one deterministic 512×512 stylized portrait per character,
3. embeds each portrait with the selected embedder,
4. standardizes features using corpus mean/std,
5. builds the vector index (in-memory normalized numpy matrix by default).

The build runs in a worker thread so health checks stay responsive; analyzing returns `503`
until it completes. For fast startup, `scripts/precompute_index.py` writes
`app/data/reference_embeddings.npy` + `reference_ids.json` + `reference_meta.json`. The engine
validates the cached count, ids and embedder name against the current catalog and loads it
directly; any mismatch triggers a rebuild. Ship these files with the app image.

## Swapping the embedder

`app/engines/embeddings.py` defines the `Embedder` protocol (`embed_face`, `embed_reference`).
Add a class and register it in `build_embedder()`. Any backend must embed **both** uploaded face
crops and generated reference portraits into the same space.

The optional OpenCLIP backend uses `encode_image` on the face crop (selfie) and full portrait
(reference), L2-normalized. It is selected with `EMBEDDING_BACKEND=clip-*` and falls back to
`appearance-v1` when dependencies or weights are missing.

## Vector stores

`VectorIndex.search(vector, k) -> list[SearchHit]` is the only contract.

- `InMemoryIndex`: matrix–vector product; O(n·d) per query, no infra. Good to ~50k references.
- `PgVectorIndex`: optional `asyncpg` adapter, `1 - (embedding <=> query)` cosine distance with
  an HNSW index. Enabled by setting `DATABASE_URL`. For Qdrant, implement the same tiny protocol
  using the Qdrant client.

Feature standardization is applied by the engine to both the stored vectors and each query, so
the store itself stays stateless with respect to normalization.

## Catalog design

The catalog is data-only. `characters_seed.psv` is pipe-delimited:
`Name|Universe|Category|Franchise|tags`. `build_character()` maps controlled-vocabulary tags to
portrait attributes (hair/skin colour, hair style, glasses, beard, headwear, age hints) and to
explanation archetypes. Unknown or missing tags get a deterministic fallback derived from a hash
of name+universe, so the catalog remains robust as it grows.

## Explanation safety

Explanations are template strings chosen by a seeded RNG from `(result_id, character.id)` and
augmented with *measured* visible traits. They never infer identity or sensitive attributes, and
the similarity number is always labelled an entertainment score.

## Production checklist

- Run multiple backend workers behind a load balancer; each builds its own index (or load a
  precomputed matrix).
- Replace the in-memory rate limiter with Redis for multi-worker fairness.
- Put the frontend on a CDN; cache character portraits (`Cache-Control: max-age=86400`).
- Add structured logging/metrics around job stages and search latency.
- Keep `CORS_ORIGINS` limited to your frontend domain.
