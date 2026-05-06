export type PaperStatus = "uploaded" | "parsing" | "ready" | "failed";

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
  created_at: string;
  updated_at: string;
};

export type PaperListResponse = {
  papers: Paper[];
};

export type PaperUploadResponse = {
  paper: Paper;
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
