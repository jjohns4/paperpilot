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
