export type PanelId =
  | "upload"
  | "papers"
  | "search"
  | "qa"
  | "summary"
  | "review";

export type SummaryType = "full" | "abstract";

export interface HealthResponse {
  status: string;
  environment: string;
}

export interface PaperMetadata {
  paper_id: string;
  filename?: string;
  title?: string;
  status?: string;
  [key: string]: unknown;
}

export interface SearchRequest {
  query: string;
  paper_ids: string[] | null;
  top_k: number;
}

export interface SearchResult {
  paper_id: string;
  chunk_text: string;
  section?: string | null;
  page_num?: number | null;
  relevance_score?: number;
}

export interface SearchResponse {
  query: string;
  results: SearchResult[];
  total_results: number;
}

export interface QaRequest {
  question: string;
  paper_ids: string[] | null;
}

export interface QaResponse {
  question: string;
  answer: string;
  sources: SearchResult[];
}

export interface SummaryResponse {
  paper_id: string;
  summary_type: SummaryType;
  summary: string;
}

export interface ReviewResponse {
  paper_id: string;
  review: string;
  sections: Record<string, string>;
}

export interface UploadResponse {
  paper_id: string;
  filename: string;
  status: string;
  message: string;
}

export interface ApiErrorShape {
  detail?: string;
  message?: string;
}
