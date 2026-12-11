# Fictional Twin 🎭

**Live site:** https://fictional-twin-web.vercel.app · **API:** https://fictional-twin-api.vercel.app · [Deployment notes](docs/DEPLOYMENT.md)

**Your face. Their character. One questionable destiny.**

Upload a selfie → real face analysis → discover your closest fictional lookalike from a large,
expandable catalog spanning movies, Bollywood, anime, manga, games, comics, books, mythology,
cartoons, web series and more.

---

## What this actually does (no hand-waving)

1. **Face detection** — OpenCV YuNet (CNN) finds the exact face; Haar cascades are the fallback.
   If no face is found, you get an honest error, never a made-up result.
2. **Face recognition** — SFace produces a 128-dimensional identity embedding of your face.
   This is compared directly against SFace embeddings of **actual character images**, so the
   result is a real face-to-face match, and the character photo is shown next to your selfie.
3. **Appearance embedding** — for animated/illustrated characters without a usable face photo,
   a deterministic feature extractor measures visible characteristics (hair/skin colour, hair
   coverage, brow/eye/mouth statistics, face proportions) and compares them against original
   stylized reference portraits generated from character metadata.
4. **Similarity search** — normalized cosine similarity over two indexes (real faces and
   appearance vectors). Face matches are preferred; appearance matches fill remaining slots.
   A pgvector-backed store is available for managed deployments.
5. **Character images** — real stills are fetched from Wikipedia article lead images and cached
   locally; source pages are recorded in `photo_index.json` for attribution. Many are non-free
   but publicly accessible editorial images used here for a non-commercial demo — review
   licences before commercial use. Characters without a real image use generated illustrations.
5. **Result generation** — the top match plus three alternatives, an entertainment score, a
   grounded funny explanation, visible-similarity comparisons, badges and a result card.

**Similarity scores are entertainment scores, not scientific measurements.** No personality,
identity, ethnicity, gender or other sensitive attribute is inferred from a photograph. Nothing
is randomly selected: rankings always come from the visual embedding search. Explanations are
template-based copy seeded by the actual analysis, so they vary per upload while staying
grounded in the measured traits.

---

## Quick start

### Backend (FastAPI)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Health: `GET http://localhost:8000/api/health`. Docs: `http://localhost:8000/docs`.

A precomputed reference matrix ships with the repo, so startup is instant. If it is missing or
stale (after editing the catalog), the engine rebuilds it from the character portraits in a
background thread; until then `/api/analyze` returns `503` and the UI shows a "warming up" retry
state. To refresh the cache manually:

```bash
cd backend && PYTHONPATH=. python scripts/precompute_index.py
```

### Frontend (Next.js)

```bash
cd frontend
npm install
cp .env.example .env.local   # NEXT_PUBLIC_API_URL=http://localhost:8000
npm run dev                  # http://localhost:3000
```

### Tests

```bash
cd backend
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=. python -m pytest -q
cd ../frontend && npm run build
```

---

## Repository layout

```
fictional-twin/
├── backend/
│   ├── app/
│   │   ├── api/routes.py            # HTTP API (upload, polling, catalog, images)
│   │   ├── core/config.py           # env-driven settings
│   │   ├── data/
│   │   │   ├── characters_seed.psv  # expandable catalog (thousands of entries)
│   │   │   ├── characters_fallback.psv
│   │   │   └── loader.py            # validation + model construction
│   │   ├── engines/
│   │   │   ├── appearance.py        # face detection + appearance feature embedding
│   │   │   ├── embeddings.py        # pluggable embedder (appearance / OpenCLIP)
│   │   │   ├── portrait.py          # original stylized reference portraits
│   │   │   ├── vectorstore.py       # in-memory cosine index + pgvector adapter
│   │   │   ├── matching.py          # index build, search, result assembly
│   │   │   └── narrative.py         # scores, explanations, badges, comparisons
│   │   ├── models/character.py      # Character model + category vocabulary
│   │   ├── services/jobs.py         # async jobs, privacy lifecycle, rate limiting
│   │   └── main.py                  # app + CORS + lifespan
│   └── tests/test_pipeline.py
├── frontend/                        # Next.js app (see frontend/README.md)
├── docs/
│   ├── API_CONTRACT.md              # exact frontend/backend contract
│   ├── ARCHITECTURE.md              # scaling & extension notes
│   └── PRIVACY.md
└── README.md
```

---

## Adding characters

Edit `backend/app/data/characters_seed.psv` only — no code changes:

```
Name|Universe|Category|Franchise|tag1,tag2,tag3
```

Categories are lowercase keys such as `movie`, `bollywood`, `anime`, `manga`, `disney`,
`dreamworks`, `cartoon`, `nickelodeon`, `tv`, `netflix`, `marvel`, `dc`, `game`, `nintendo`,
`fantasy`, `scifi`, `horror`, `mystery`, `literature`, `mythology`, `folklore`, `fairytale`,
`children`, `webseries`, `webtoon`, `comics`, `indie`. Tags drive the generated portrait and
the explanation flavour. Allowed tags and palette are in `app/models/character.py`.

Restart the backend to rebuild the index. Invalid rows are skipped with a logged reason.

---

## Scaling & optional upgrades

- **Neural embeddings**: set `EMBEDDING_BACKEND=clip-ViT-B-32` and install `torch` +
  `open_clip_torch`. The factory falls back to `appearance-v1` if weights/deps are unavailable.
- **Managed vector search**: set `DATABASE_URL` and install `asyncpg` to use the pgvector store
  (HNSW cosine index). See `docs/ARCHITECTURE.md`.
- **Queue-based processing**: `services/jobs.py` is deliberately isolated; replace the in-memory
  job dict with Celery/RQ + ephemeral object storage without touching the matching engine.

---

## Privacy

No accounts. Uploaded bytes stay in process memory, are never written to a public path or URL,
are discarded immediately after processing, and jobs expire after 10 minutes. No training on
uploads, no sensitive-attribute inference. See `docs/PRIVACY.md`.

---

## Deployment notes

- Frontend: Vercel (`NEXT_PUBLIC_API_URL` pointing at the backend).
- Backend: any Python host with 1–2 GB RAM (Render/Fly/Railway/Cloud Run). CPU is sufficient.
- If the catalog grows to tens of thousands, precompute reference embeddings offline and load
  the matrix directly, and move the index to pgvector/Qdrant.

Built to be honest: if the backend fails, the UI shows a retry message — never a fake result.
