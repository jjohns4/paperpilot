import type {
  AgentTask,
  AgentTaskListResponse,
  PaperDeleteResponse,
  Paper,
  PaperChunksResponse,
  PaperListResponse,
  PaperMapResponse,
  PaperNote,
  PaperPagesResponse,
  PaperUploadResponse,
  QAAnswer,
  QAClearHistoryResponse,
  QAHistoryResponse,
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

export async function createAgentTask(
  token: string,
  paperId: string,
  taskType: string,
  userInstruction: string | null,
): Promise<AgentTask> {
  const response = await fetch(
    `${API_BASE_URL}/api/papers/${paperId}/agent/tasks`,
    {
      method: "POST",
      headers: buildProtectedHeaders(token, {
        "Content-Type": "application/json",
      }),
      body: JSON.stringify({
        task_type: taskType,
        user_instruction: userInstruction || null,
      }),
    },
  );
  return parseResponse<AgentTask>(response);
}

export async function listAgentTasks(
  token: string,
  paperId: string,
): Promise<AgentTaskListResponse> {
  const response = await fetch(
    `${API_BASE_URL}/api/papers/${paperId}/agent/tasks`,
    {
      headers: buildProtectedHeaders(token),
      cache: "no-store",
    },
  );
  return parseResponse<AgentTaskListResponse>(response);
}

export async function getAgentTask(
  token: string,
  paperId: string,
  taskId: string,
): Promise<AgentTask> {
  const response = await fetch(
    `${API_BASE_URL}/api/papers/${paperId}/agent/tasks/${taskId}`,
    {
      headers: buildProtectedHeaders(token),
      cache: "no-store",
    },
  );
  return parseResponse<AgentTask>(response);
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

export async function getPaperFileBlob(
  token: string,
  paperId: string,
): Promise<Blob> {
  const response = await fetch(`${API_BASE_URL}/api/papers/${paperId}/file`, {
    headers: buildProtectedHeaders(token),
    cache: "no-store",
  });

  if (response.ok) {
    return await response.blob();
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

export async function getQaHistory(
  token: string,
  paperId: string,
): Promise<QAHistoryResponse> {
  const response = await fetch(`${API_BASE_URL}/api/papers/${paperId}/qa/history`, {
    headers: buildProtectedHeaders(token),
    cache: "no-store",
  });
  return parseResponse<QAHistoryResponse>(response);
}

export async function clearQaHistory(
  token: string,
  paperId: string,
): Promise<QAClearHistoryResponse> {
  const response = await fetch(`${API_BASE_URL}/api/papers/${paperId}/qa/history`, {
    method: "DELETE",
    headers: buildProtectedHeaders(token),
  });
  return parseResponse<QAClearHistoryResponse>(response);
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

export async function getPaperNote(
  token: string,
  paperId: string,
): Promise<PaperNote> {
  const response = await fetch(
    `${API_BASE_URL}/api/papers/${paperId}/note`,
    {
      headers: buildProtectedHeaders(token),
      cache: "no-store",
    },
  );
  return parseResponse<PaperNote>(response);
}

export async function updatePaperNote(
  token: string,
  paperId: string,
  contentMarkdown: string,
): Promise<PaperNote> {
  const response = await fetch(
    `${API_BASE_URL}/api/papers/${paperId}/note`,
    {
      method: "PUT",
      headers: buildProtectedHeaders(token, {
        "Content-Type": "application/json",
      }),
      body: JSON.stringify({ content_markdown: contentMarkdown }),
    },
  );
  return parseResponse<PaperNote>(response);
}

export async function appendPaperNote(
  token: string,
  paperId: string,
  title: string | null,
  contentMarkdown: string,
): Promise<PaperNote> {
  const response = await fetch(
    `${API_BASE_URL}/api/papers/${paperId}/note/append`,
    {
      method: "POST",
      headers: buildProtectedHeaders(token, {
        "Content-Type": "application/json",
      }),
      body: JSON.stringify({ title, content_markdown: contentMarkdown }),
    },
  );
  return parseResponse<PaperNote>(response);
}

export async function exportPaperMarkdown(
  token: string,
  paperId: string,
): Promise<{ blob: Blob; filename: string }> {
  const response = await fetch(
    `${API_BASE_URL}/api/papers/${paperId}/export/markdown`,
    {
      headers: buildProtectedHeaders(token),
      cache: "no-store",
    },
  );

  if (response.ok) {
    const blob = await response.blob();
    const disposition = response.headers.get("Content-Disposition") ?? "";
    const filenameMatch = disposition.match(/filename="([^"]+)"/);
    const filename = filenameMatch?.[1] ?? "paperpilot-notes.md";
    return { blob, filename };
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
