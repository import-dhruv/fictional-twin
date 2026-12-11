# Live deployment

- **Website:** https://fictional-twin-web.vercel.app
- **API:** https://fictional-twin-api.vercel.app (`/docs` for OpenAPI)
- **Source:** https://github.com/import-dhruv/fictional-twin

## Vercel setup used

Two projects from the same GitHub repo:

1. **fictional-twin-api** (root directory = repo root)
   - `api/index.py` is the Python serverless entry point; it imports the FastAPI app,
     initializes the reference index on cold start, and exposes `app`.
   - `vercel.json` routes every request to that function and includes `backend/**`.
   - `requirements.txt` lists numpy / Pillow / OpenCV / FastAPI.
   - Uploads use `POST /api/analyze?sync=1`: the whole visual pipeline runs inside one
     serverless invocation and returns the finished result. This avoids relying on
     in-memory job state across different serverless instances.
   - CORS allows `https://*.vercel.app` origins plus the configured localhost origins.

2. **fictional-twin-web** (root directory = `frontend`)
   - Next.js app, framework preset in `frontend/vercel.json`.
   - Build-time env vars:
     - `NEXT_PUBLIC_API_URL=https://fictional-twin-api.vercel.app`
     - `NEXT_PUBLIC_API_MODE=sync`
   - `NEXT_PUBLIC_API_MODE=sync` makes the client use the synchronous endpoint and render
     the result as soon as the POST returns, while still showing the real scanning
     animation during the in-flight request. No result is ever fabricated locally.

## Redeploying manually

```bash
# API
vercel deploy --prod --project fictional-twin-api --yes

# Frontend (env vars are stored on the project, but can be passed explicitly)
vercel deploy --prod --project fictional-twin-web --yes \
  --build-env NEXT_PUBLIC_API_URL=https://fictional-twin-api.vercel.app \
  --build-env NEXT_PUBLIC_API_MODE=sync
```

Both Vercel projects are connected to GitHub, so pushes to `main` create new deployments.
Character catalog changes require refreshing the precomputed matrix locally
(`python scripts/precompute_index.py`) and committing the updated `.npy`/json files.

Git pushes to main trigger automatic deployments on both Vercel projects.
