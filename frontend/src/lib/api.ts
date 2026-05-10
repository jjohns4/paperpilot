import type {
  PaperDeleteResponse,
  Paper,
  PaperChunksResponse,
  PaperListResponse,
  PaperMapResponse,
  PaperPagesResponse,
  PaperUploadResponse,
  QAAnswer,
  QARequestPayload,
} from "@/lib/types";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.trim() || "http://127.0.0.1:8000";

type ApiErrorPayload = {
  detail?: {
    error?: {
      code?: string;
      message?: string;
    };
  };
};

export class ApiClientError extends Error {
  code: string;
  status: number;

  constructor(message: string, options: { code: string; status: number }) {
    super(message);
    this.name = "ApiClientError";
    this.code = options.code;
    this.status = options.status;
  }
}

function buildProtectedHeaders(token: string, extraHeaders?: HeadersInit): Headers {
  const headers = new Headers(extraHeaders);
  headers.set("X-PaperPilot-Access-Token", token);
  return headers;
}

async function parseResponse<T>(response: Response): Promise<T> {
  if (response.ok) {
    return (await response.json()) as T;
  }

  let payload: ApiErrorPayload | null = null;
  try {
    payload = (await response.json()) as ApiErrorPayload;
  } catch {
    payload = null;
  }

  const code = payload?.detail?.error?.code || "request_failed";
  const message =
    payload?.detail?.error?.message ||
    `Request failed with status ${response.status}.`;

  throw new ApiClientError(message, {
    code,
    status: response.status,
  });
}

export async function listPapers(token: string): Promise<PaperListResponse> {
  const response = await fetch(`${API_BASE_URL}/api/papers`, {
    headers: buildProtectedHeaders(token),
    cache: "no-store",
  });
  return parseResponse<PaperListResponse>(response);
}

export async function uploadPaper(
  token: string,
  file: File,
): Promise<PaperUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/api/papers/upload`, {
    method: "POST",
    headers: buildProtectedHeaders(token),
    body: formData,
  });
  return parseResponse<PaperUploadResponse>(response);
}

export async function getPaper(token: string, paperId: string): Promise<Paper> {
  const response = await fetch(`${API_BASE_URL}/api/papers/${paperId}`, {
    headers: buildProtectedHeaders(token),
    cache: "no-store",
  });
  return parseResponse<Paper>(response);
}

export async function deletePaper(
  token: string,
  paperId: string,
): Promise<PaperDeleteResponse> {
  const response = await fetch(`${API_BASE_URL}/api/papers/${paperId}`, {
    method: "DELETE",
    headers: buildProtectedHeaders(token),
  });
  return parseResponse<PaperDeleteResponse>(response);
}

export async function listPaperPages(
  token: string,
  paperId: string,
): Promise<PaperPagesResponse> {
  const response = await fetch(`${API_BASE_URL}/api/papers/${paperId}/pages`, {
    headers: buildProtectedHeaders(token),
    cache: "no-store",
  });
  return parseResponse<PaperPagesResponse>(response);
}

export async function listPaperChunks(
  token: string,
  paperId: string,
): Promise<PaperChunksResponse> {
  const response = await fetch(`${API_BASE_URL}/api/papers/${paperId}/chunks`, {
    headers: buildProtectedHeaders(token),
    cache: "no-store",
  });
  return parseResponse<PaperChunksResponse>(response);
}

export async function enqueuePaperEmbeddings(
  token: string,
  paperId: string,
): Promise<Paper> {
  const response = await fetch(`${API_BASE_URL}/api/papers/${paperId}/embeddings`, {
    method: "POST",
    headers: buildProtectedHeaders(token),
  });
  return parseResponse<Paper>(response);
}

export async function askPaperQuestion(
  token: string,
  paperId: string,
  payload: QARequestPayload,
): Promise<QAAnswer> {
  const response = await fetch(`${API_BASE_URL}/api/papers/${paperId}/qa/ask`, {
    method: "POST",
    headers: buildProtectedHeaders(token, {
      "Content-Type": "application/json",
    }),
    body: JSON.stringify(payload),
  });
  return parseResponse<QAAnswer>(response);
}

export async function getPaperMap(
  token: string,
  paperId: string,
): Promise<PaperMapResponse> {
  const response = await fetch(`${API_BASE_URL}/api/papers/${paperId}/paper-map`, {
    headers: buildProtectedHeaders(token),
    cache: "no-store",
  });
  return parseResponse<PaperMapResponse>(response);
}

export async function generatePaperMap(
  token: string,
  paperId: string,
): Promise<PaperMapResponse> {
  const response = await fetch(
    `${API_BASE_URL}/api/papers/${paperId}/paper-map/generate`,
    {
      method: "POST",
      headers: buildProtectedHeaders(token),
    },
  );
  return parseResponse<PaperMapResponse>(response);
}
