import type { PaperStatus } from "@/lib/types";

type PaperStatusBadgeProps = {
  status: PaperStatus;
  compact?: boolean;
};

export function formatPaperStatusLabel(status: PaperStatus): string {
  if (status === "parsing") {
    return "正在解析";
  }
  if (status === "failed") {
    return "解析失败";
  }
  if (status === "uploaded") {
    return "已上传";
  }
  return "已就绪";
}

export function PaperStatusBadge({
  status,
  compact = false,
}: PaperStatusBadgeProps) {
  return (
    <span
      className={`status-pill status-${status}${compact ? " compact-pill" : ""}`}
    >
      {formatPaperStatusLabel(status)}
    </span>
  );
}
