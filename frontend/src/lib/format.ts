import type { EmbeddingStatus, Paper } from "@/lib/types";

export function formatFileSize(fileSizeBytes: number): string {
  if (fileSizeBytes < 1024) {
    return `${fileSizeBytes} B`;
  }
  if (fileSizeBytes < 1024 * 1024) {
    return `${(fileSizeBytes / 1024).toFixed(1)} KB`;
  }
  return `${(fileSizeBytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function formatTimestamp(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleString("zh-CN", {
    month: "numeric",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function truncatePreview(text: string, maxLength: number): string {
  const normalized = text.replace(/\s+/g, " ").trim();
  if (normalized.length <= maxLength) {
    return normalized;
  }
  return `${normalized.slice(0, maxLength).trimEnd()}...`;
}

export function formatScore(value: number | null): string {
  if (value === null || Number.isNaN(value)) {
    return "无";
  }
  return value.toFixed(3);
}

export function formatPageRange(pageStart: number, pageEnd: number): string {
  if (pageStart === pageEnd) {
    return `第 ${pageStart} 页`;
  }
  return `第 ${pageStart}-${pageEnd} 页`;
}

export function formatEvidenceSearchMode(mode: "hybrid" | "vector" | "lexical"): string {
  if (mode === "hybrid") {
    return "平衡";
  }
  if (mode === "vector") {
    return "语义";
  }
  return "关键词";
}

export function getPaperDisplayTitle(paper: Pick<Paper, "title" | "original_filename">): string {
  return paper.title?.trim() || paper.original_filename;
}

export function formatEmbeddingStatusLabel(status: EmbeddingStatus): string {
  if (status === "embedding") {
    return "正在准备 AI 检索";
  }
  if (status === "ready") {
    return "AI 就绪";
  }
  if (status === "failed") {
    return "AI 检索失败";
  }
  return "未准备 AI 检索";
}
