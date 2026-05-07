import type { PaperStatus } from "@/lib/types";

type PaperStatusBadgeProps = {
  status: PaperStatus;
  compact?: boolean;
};

function formatStatusLabel(status: PaperStatus): string {
  return `${status.charAt(0).toUpperCase()}${status.slice(1)}`;
}

export function PaperStatusBadge({
  status,
  compact = false,
}: PaperStatusBadgeProps) {
  return (
    <span
      className={`status-pill status-${status}${compact ? " compact-pill" : ""}`}
    >
      {formatStatusLabel(status)}
    </span>
  );
}
