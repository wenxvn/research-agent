export type ResearchDepth = "quick" | "standard" | "deep";
export type ResearchStatus = "running" | "completed" | "failed";
export type ReadStatus = "success" | "failed";

export interface ResearchPlan {
  research_question: string;
  objectives: string[];
  sub_questions: string[];
  search_queries: string[];
  expected_output_structure: string[];
}

export interface SearchResult {
  id: string;
  title: string;
  url: string;
  snippet: string;
  source_type: string;
  score: number;
  query?: string | null;
}

export interface SourceDocument {
  source_id: string;
  title: string;
  url: string;
  author?: string | null;
  published_at?: string | null;
  content_text: string;
  retrieved_at: string;
  read_status: ReadStatus;
  error?: string | null;
}

export interface SourceNote {
  source_id: string;
  summary: string;
  key_points: string[];
  claims: string[];
  evidence_snippets: string[];
  limitations: string[];
  relevance_score: number;
}

export interface ResearchRunListItem {
  id: string;
  question: string;
  depth: ResearchDepth;
  status: ResearchStatus;
  created_at: string;
  updated_at: string;
}

export interface ResearchRunDetail extends ResearchRunListItem {
  plan: ResearchPlan;
  search_results: SearchResult[];
  sources: SourceDocument[];
  notes: SourceNote[];
  final_report_markdown: string;
  errors: string[];
}

export interface CreateResearchRunResponse {
  run_id: string;
  status: ResearchStatus;
  report_markdown: string;
}
