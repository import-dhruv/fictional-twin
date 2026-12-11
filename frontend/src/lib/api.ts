import type {
  AnalyzeStartResponse,
  ApiErrorPayload,
  CategoryInfo,
  HealthInfo,
  JobStatusResponse,
  StatsInfo,
} from "@/types";

const rawBase = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
export const API_BASE_URL = rawBase.replace(/\/+$/, "");

export class ApiError extends Error {
  readonly status: number | undefined;

  constructor(message: string, status?: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function messageFromPayload(payload: unknown, fallback: string): string {
  if (payload && typeof payload === "object") {
    const body = payload as ApiErrorPayload & Record<string, unknown>;
    for (const key of ["detail", "error", "message"] as const) {
      const value = body[key];
      if (typeof value === "string" && value.trim()) return value;
      if (Array.isArray(value)) {
        const first = value.find((item) => typeof item === "string");
        if (typeof first === "string" && first.trim()) return first;
      }
    }
  }
  return fallback;
}

async function readPayload(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch {
    return null;
  }
}

/** Normalize the relative image paths returned by the API to absolute URLs. */
export function characterImageUrl(path: string | undefined | null): string {
  if (!path) return "";
  if (/^https?:\/\//i.test(path)) return path;
  if (path.startsWith("/")) return `${API_BASE_URL}${path}`;
  return `${API_BASE_URL}/${path}`;
}

export async function startAnalysis(file: File, signal?: AbortSignal): Promise<AnalyzeStartResponse> {
  const form = new FormData();
  form.append("file", file);

  let response: Response;
  try {
    const sync = process.env.NEXT_PUBLIC_API_MODE === "sync" ? "?sync=1" : "";
    response = await fetch(`${API_BASE_URL}/api/analyze${sync}`, {
      method: "POST",
      body: form,
      signal,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError("Couldn't reach the multiverse server. Check your connection and try again.");
  }

  const payload = await readPayload(response);
  if (!response.ok) {
    const fallback =
      response.status === 429
        ? "Whoa, too many selfies at once. Give it a second and try again."
        : response.status === 503
          ? "The multiverse database is warming up. Try again in a moment."
          : "That selfie didn't make it through. Try a clear, well-lit photo.";
    throw new ApiError(messageFromPayload(payload, fallback), response.status);
  }

  const data = payload as AnalyzeStartResponse | null;
  if (!data?.job_id) throw new ApiError("The server didn't return a job ID. Please try again.");
  return data;
}

export async function getJobStatus(jobId: string, signal?: AbortSignal): Promise<JobStatusResponse> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/api/analyze/${encodeURIComponent(jobId)}`, {
      method: "GET",
      headers: { Accept: "application/json" },
      cache: "no-store",
      signal,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError("Connection lost while scanning. Let's try that again.");
  }

  const payload = await readPayload(response);
  if (!response.ok) {
    throw new ApiError(messageFromPayload(payload, "Your scan got interrupted. Please try again."), response.status);
  }

  const data = payload as JobStatusResponse | null;
  if (!data || typeof data.status !== "string") {
    throw new ApiError("The server sent an unexpected response. Please try again.");
  }
  if (data.status === "complete" && !data.result) {
    throw new ApiError("Your result went missing in the multiverse. Please try again.");
  }
  return data;
}

export async function getStats(signal?: AbortSignal): Promise<StatsInfo> {
  const response = await fetch(`${API_BASE_URL}/api/stats`, { signal, cache: "no-store" });
  if (!response.ok) throw new ApiError("Stats unavailable");
  return (await response.json()) as StatsInfo;
}

export async function getCategories(signal?: AbortSignal): Promise<CategoryInfo[]> {
  const response = await fetch(`${API_BASE_URL}/api/categories`, { signal, cache: "no-store" });
  if (!response.ok) throw new ApiError("Categories unavailable");
  const data = (await response.json()) as { categories?: CategoryInfo[] };
  return data.categories ?? [];
}

export async function getHealth(signal?: AbortSignal): Promise<HealthInfo> {
  const response = await fetch(`${API_BASE_URL}/api/health`, { signal, cache: "no-store" });
  if (!response.ok) throw new ApiError("Health unavailable");
  return (await response.json()) as HealthInfo;
}

/**
 * Real sample portraits from the catalog endpoint. The Hero falls back to
 * emoji stickers if the backend is unavailable, so this never blocks the UI.
 */
export async function loadSamplePortraits(limit = 4, signal?: AbortSignal): Promise<string[]> {
  const response = await fetch(`${API_BASE_URL}/api/characters?limit=${limit}`, {
    signal,
    cache: "no-store",
  });
  if (!response.ok) throw new ApiError("Character samples unavailable", response.status);
  const data = (await response.json()) as { characters?: Array<{ image_url?: string }> };
  return (data.characters ?? [])
    .map((character) => characterImageUrl(character.image_url))
    .filter((url) => url.length > 0);
}
