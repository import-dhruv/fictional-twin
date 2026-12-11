# Fictional Twin API Contract (v1)

Base URL: `http://localhost:8000` (env `NEXT_PUBLIC_API_URL` on the frontend).

All responses are JSON unless noted. CORS is enabled for the frontend origin.

## Endpoints

### `GET /api/health`
```json
{ "status": "ok", "version": "1.0.0", "embedding_backend": "appearance-v1", "characters": 1200 }
```

### `GET /api/stats`
```json
{
  "characters": 1200,
  "universes": 180,
  "categories": [{"key": "anime", "label": "Anime", "count": 210}],
  "embedding_backend": "appearance-v1",
  "index_ready": true
}
```

### `GET /api/categories`
```json
{ "categories": [{"key": "anime", "label": "Anime", "count": 210}] }
```

### `GET /api/characters?limit=8`
```json
{ "characters": [{"id": "...", "name": "...", "universe": "...",
  "category_label": "Anime", "image_url": "/api/characters/<id>/image"}] }
```
A small, visually varied sample for decorative UI strips (max `limit` 24).

### `GET /api/characters/{id}/image`
Returns `image/png` — a **synthetic, procedurally generated stylized portrait** derived from that
character's metadata. These are original generated illustrations, not copyrighted stills.
Cacheable (`Cache-Control: public, max-age=86400`). 404 if unknown id.

### `GET /api/characters/{id}`
```json
{ "id": "...", "name": "...", "universe": "...", "category": "anime",
  "category_label": "Anime", "franchise": "...", "tags": ["..."],
  "image_url": "/api/characters/<id>/image" }
```

### `POST /api/analyze`
`multipart/form-data` with one field: `file` (JPEG/PNG/WEBP, max 10 MB).
```json
{ "job_id": "ft_01H...", "status": "queued", "poll_url": "/api/analyze/ft_01H..." }
```
Errors: 400 invalid type/size/no face, 429 rate limited, 503 index not ready.

### `GET /api/analyze/{job_id}`
```json
{
  "job_id": "ft_01H...",
  "status": "queued" | "processing" | "complete" | "failed",
  "progress": 0..100,
  "stage": "Detecting face" | "Extracting appearance features" | "Searching the multiverse" | "Writing your destiny" | "Done",
  "result": { ... } | null,
  "error": null | "No face detected. Try a clearer, well-lit selfie."
}
```
Frontend MUST poll until `status === "complete"`, then render `result`.
On `failed`, show a friendly retry state. Never fabricate results client-side.

## Result shape

```json
{
  "id": "res_01H...",
  "created_at": "2026-12-11T10:00:00Z",
  "match": {
    "id": "char_id",
    "name": "Harry Potter",
    "universe": "Harry Potter",
    "category": "book",
    "category_label": "Book",
    "franchise": "Wizarding World",
    "image_url": "/api/characters/char_id/image",
    "image_kind": "photo",
    "match_basis": "face",
    "similarity": 94,
    "explanation": "Bro, your face just submitted an application to Hogwarts...",
    "label": "The Main Character.",
    "badges": ["Main Character Energy", "Rare Discovery"],
    "main_character_energy": 91,
    "comparison": ["Glasses + dark hair: suspiciously Hogwarts-approved", "..."]
  },
  "alternatives": [
    { "id": "...", "name": "...", "universe": "...", "category_label": "Anime",
      "image_url": "...", "image_kind": "photo", "match_basis": "face", "similarity": 88 }
  ],
  "observed_traits": ["dark hair", "light skin", "short hair", "glasses"],
  "disclaimer": "Similarity is an entertainment score based on visible appearance — not a scientific measurement or an assessment of identity."
}
```

## Privacy
Uploaded bytes are held in memory only for the duration of a job, never written to a public
path, never persisted, and discarded immediately after processing. Jobs are deleted after
10 minutes. No accounts, no training on uploads, no sensitive-attribute inference.
