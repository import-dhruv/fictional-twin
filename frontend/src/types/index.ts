/** Types mirrored from docs/API_CONTRACT.md (Fictional Twin API v1). */

export type JobStatus = "queued" | "processing" | "complete" | "failed";

export interface AnalyzeStartResponse {
  job_id: string;
  status: JobStatus;
  poll_url?: string;
  /** Present when the serverless/sync mode is enabled. */
  result?: AnalysisResult | null;
}

export interface JobStatusResponse {
  job_id: string;
  status: JobStatus;
  progress: number;
  stage: string;
  result: AnalysisResult | null;
  error: string | null;
}

export interface Character {
  id: string;
  name: string;
  universe: string;
  category: string;
  category_label: string;
  franchise: string;
  tags: string[];
  image_url: string;
  image_kind?: ImageKind;
  source_page?: string | null;
}

export type ImageKind = "photo" | "illustration";

export interface Match {
  id: string;
  name: string;
  universe: string;
  category: string;
  category_label: string;
  franchise: string;
  image_url: string;
  image_kind?: ImageKind;
  match_basis?: "face" | "appearance";
  similarity: number;
  explanation: string;
  label: string;
  badges: string[];
  main_character_energy: number;
  comparison: string[];
}

export interface AlternativeCharacter {
  id: string;
  name: string;
  universe: string;
  category_label: string;
  image_url: string;
  image_kind?: ImageKind;
  match_basis?: "face" | "appearance";
  similarity: number;
}

export interface AnalysisResult {
  id: string;
  created_at: string;
  match: Match;
  alternatives: AlternativeCharacter[];
  observed_traits: string[];
  disclaimer: string;
}

export interface CategoryInfo {
  key: string;
  label: string;
  count?: number;
}

export interface HealthInfo {
  status: string;
  version: string;
  embedding_backend: string;
  characters: number;
}

export interface StatsInfo {
  characters: number;
  universes: number;
  categories: CategoryInfo[];
  embedding_backend: string;
  index_ready: boolean;
}

export interface ApiErrorPayload {
  detail?: string | string[] | Record<string, unknown>;
  error?: string;
  message?: string;
}
