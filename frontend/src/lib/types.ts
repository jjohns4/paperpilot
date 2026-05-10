export type PaperStatus = "uploaded" | "parsing" | "ready" | "failed";
export type EmbeddingStatus = "not_started" | "embedding" | "ready" | "failed";
export type RetrievalMode = "hybrid" | "vector" | "lexical";

export type Paper = {
  id: string;
  title: string | null;
  original_filename: string;
  stored_filename: string;
  storage_path: string;
  content_type: string;
  file_size_bytes: number;
  status: PaperStatus;
  error_message: string | null;
  embedding_status: EmbeddingStatus;
  embedding_error_message: string | null;
  embedded_at: string | null;
  created_at: string;
  updated_at: string;
};

export type PaperListResponse = {
  papers: Paper[];
};

export type PaperUploadResponse = {
  paper: Paper;
};

export type PaperDeleteResponse = {
  deleted: boolean;
  paper_id: string;
};

export type PaperPage = {
  id: string;
  paper_id: string;
  page_number: number;
  text: string;
  char_count: number;
  created_at: string;
};

export type PaperPagesResponse = {
  pages: PaperPage[];
};

export type PaperChunk = {
  id: string;
  paper_id: string;
  page_start: number;
  page_end: number;
  chunk_index: number;
  section: string | null;
  text: string;
  char_count: number;
  token_estimate: number | null;
  embedding_model: string | null;
  parser_version: string;
  created_at: string;
};

export type PaperChunksResponse = {
  chunks: PaperChunk[];
};

export type Citation = {
  citation_id: string;
  chunk_id: string;
  chunk_index: number;
  page_start: number;
  page_end: number;
  section: string | null;
  quote_preview: string;
};

export type RetrievedChunk = {
  chunk_id: string;
  paper_id: string;
  chunk_index: number;
  page_start: number;
  page_end: number;
  section: string | null;
  text: string;
  char_count: number;
  vector_score: number | null;
  lexical_score: number | null;
  final_score: number;
  rank: number;
};

export type QARequestPayload = {
  query: string;
  top_k: number;
  retrieval_mode: RetrievalMode;
};

export type QAAnswer = {
  paper_id: string;
  query: string;
  answer: string;
  unsupported: boolean;
  citations: Citation[];
  evidence_chunks: RetrievedChunk[];
  retrieval_mode: RetrievalMode;
  top_k: number;
};

export type PaperMapCitation = {
  citation_id: string;
  chunk_id: string;
  chunk_index: number;
  page_start: number;
  page_end: number;
  section: string | null;
  quote_preview: string;
};

export type PaperMapSectionItem = {
  text: string;
  citation_ids: string[];
};

export type PaperMapSection = {
  title: string;
  summary: string;
  items: PaperMapSectionItem[];
  citation_ids: string[];
};

export type PaperMapRetrievalTraceItem = {
  task_name: string;
  query: string;
  chunk_id: string;
  chunk_index: number;
  page_start: number;
  page_end: number;
  section: string | null;
  rank: number;
  selected_for_map: boolean;
  citation_id: string | null;
  final_score: number;
  vector_score: number | null;
  lexical_score: number | null;
};

export type PaperMapResponse = {
  paper_id: string;
  status: "generated" | "failed";
  one_sentence_summary: PaperMapSection;
  research_problem: PaperMapSection;
  contributions: PaperMapSection;
  method_pipeline: PaperMapSection;
  experiments: PaperMapSection;
  limitations: PaperMapSection;
  suggested_reading_path: PaperMapSection;
  key_terms: PaperMapSectionItem[];
  citations: PaperMapCitation[];
  retrieval_trace: PaperMapRetrievalTraceItem[];
  generated_at: string | null;
};
