# Privacy & security statement

Fictional Twin is designed so that your selfie never becomes somebody else's data.

- **No accounts.** No sign-up, no login, no email, no cookies for identification.
- **No permanent storage by default.** Uploaded bytes live only in a process-memory job object.
  They are never written to a public or persistent path, never served via a URL, and are released
  immediately after analysis (in a `finally` block).
- **Short-lived results.** Analysis jobs (including their result JSON) expire after 10 minutes.
- **No training.** Photographs are never used to train or fine-tune any model, with or without
  consent — the product does not do this at all.
- **No sensitive inference.** The engine measures only directly visible appearance (colour
  distribution, hair shape/coverage, face proportions, accessory cues). It does not infer or
  record race, ethnicity, gender identity, sexuality, religion, health, or personality.
- **No third-party image upload.** Reference portraits are generated locally from metadata; the
  app does not send your photo to an external vision API in the default configuration.
- **Limits.** Uploads are capped at 10 MB and accept only JPG/PNG/WEBP (validated by magic bytes
  and image decoding). Per-client rate limiting prevents abuse.
- **Optional neural backend.** If you explicitly configure an OpenCLIP model, inference runs
  locally in the backend process; images are still not persisted or sent to third parties.

If you deploy this yourself, keep `CORS_ORIGINS` restricted to your own frontend and terminate
TLS in front of the API.
