# Fictional Twin — Frontend

Your face. Their character. One questionable destiny.

A single-page Next.js (App Router) + TypeScript + Tailwind CSS v4 + Framer Motion experience that uploads a selfie, polls the Fictional Twin backend, and renders the fictional-character result with a client-side generated share card.

## Setup

```bash
cd fictional-twin/frontend
npm install
cp .env.example .env.local   # optional; defaults to http://localhost:8000
npm run dev                  # http://localhost:3000
```

The API base URL comes from `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`). The backend must be running for analysis to work; the home page degrades gracefully when it is offline.

## Scripts

- `npm run dev` — start the dev server
- `npm run build` — production build
- `npm run start` — serve the production build
- `npm run lint` — TypeScript type check (`tsc --noEmit`)

## How it works

1. **Home** — drag & drop, click-to-browse, or use the mobile camera input. JPG/JPEG/PNG/WEBP, max 10 MB. Preview, replace, and remove are supported; object URLs are revoked on change/reset/unmount.
2. **Analyzing** — `POST {base}/api/analyze` with `multipart/form-data` field `file`, then `GET {base}/api/analyze/{job_id}` every 700 ms with an `AbortController`. The progress bar uses the backend's real `progress`; status lines rotate per backend `stage`. Results are only rendered when `status === "complete"`; failures and network errors show retry UI.
3. **Result** — renders the contract's `match`, `alternatives`, `observed_traits`, and `disclaimer`, plus animated score, badges, energy meter, and comparison notes. **Download** draws a genuine 1080×1080 PNG on a `<canvas>` (portrait loaded with `crossOrigin="anonymous"` and a graceful placeholder). **Share** uses `navigator.share` with a `File` where supported, then clipboard, then falls back to downloading the card.

Only `<img>` is used for API portraits (`GET {base}/api/characters/{id}/image`, `image/png`), so no `next/image` host configuration is required.

## Structure

```text
src/app/          layout, page (state machine), globals.css
src/components/   Hero, UploadZone, AnalyzingView, ResultView,
                  CharacterCard, CharacterPortrait, Backdrop, Toast
src/lib/          api.ts (typed fetch helpers), resultCardCanvas.ts (canvas PNG + share)
src/types/        API contract types
```

Fonts are loaded via a CSS `@import` from Google Fonts with robust local fallback stacks, so builds work offline. Motion is reduced automatically under `prefers-reduced-motion`.
