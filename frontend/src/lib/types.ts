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
  page_start: number | null;
  page_end: number | null;
  page_label?: string | null;
  section: string | null;
  quote_preview: string | null;
};

export type QAEvidence = {
  citation_id?: string | null;
  page_start: number | null;
  page_end: number | null;
  page_label?: string | null;
  section: string | null;
  text: string;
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
  reason_code: string | null;
  provider: string | null;
  model: string | null;
  interaction_id: string | null;
  created_at: string | null;
  citations: Citation[];
  evidence_chunks: QAEvidence[];
  retrieval_mode: RetrievalMode;
  top_k: number;
};

export type QAInteractionStatus = "answered" | "unsupported" | "failed";

export type QAInteraction = {
  id: string;
  paper_id: string;
  question: string;
  answer: string;
  status: QAInteractionStatus;
  error_code: string | null;
  error_message: string | null;
  citations: Citation[];
  evidence: QAEvidence[];
  created_at: string;
};

export type QAHistoryResponse = {
  interactions: QAInteraction[];
};

export type QAClearHistoryResponse = {
  deleted: boolean;
  paper_id: string;
  deleted_count: number;
  message: string;
};

export type PaperMapCitation = {
  citation_id: string;
  chunk_id: string;
  chunk_index: number;
  page_start: number | null;
  page_end: number | null;
  page_label?: string | null;
  section: string | null;
  quote_preview: string | null;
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

export type PaperNote = {
  paper_id: string;
  content_markdown: string;
  created_at: string | null;
  updated_at: string | null;
};

export type PaperMapResponse = {
  paper_id: string;
  status: "generated" | "failed";
  provider?: string | null;
  model?: string | null;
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
  failure_reason_code?: string | null;
  error_message?: string | null;
  generated_at: string | null;
};

export type AgentTaskStatus = "queued" | "running" | "completed" | "failed";

export type AgentTaskCitation = {
  citation_id: string;
  page_start: number;
  page_end: number;
  section_hint: string | null;
  quote_preview: string;
};

export type AgentTask = {
  id: string;
  paper_id: string;
  task_type: string;
  status: AgentTaskStatus;
  user_instruction: string | null;
  result_markdown: string | null;
  citations_json: AgentTaskCitation[] | null;
  error_message: string | null;
  created_at: string | null;
  updated_at: string | null;
  completed_at: string | null;
};

export type AgentTaskListResponse = {
  tasks: AgentTask[];
};
