import { PaperStatusBadge } from "@/components/PaperStatusBadge";
import { formatFileSize, formatTimestamp } from "@/lib/format";
import type { Paper } from "@/lib/types";

type PaperListProps = {
  papers: Paper[];
  selectedPaperId: string | null;
  onSelectPaper: (paperId: string) => void;
};

function getLibrarySignal(status: Paper["status"]): string {
  if (status === "ready") {
    return "pages/chunks ready";
  }
  if (status === "parsing") {
    return "parsing in background";
  }
  if (status === "failed") {
    return "parse failed";
  }
  return "upload stored";
}

export function PaperList({
  papers,
  selectedPaperId,
  onSelectPaper,
}: PaperListProps) {
  return (
    <div className="library-list">
      {papers.map((paper) => (
        <button
          key={paper.id}
          type="button"
          className={
            paper.id === selectedPaperId ? "library-card active" : "library-card"
          }
          onClick={() => onSelectPaper(paper.id)}
        >
          <div className="library-card-header">
            <strong>{paper.original_filename}</strong>
            <PaperStatusBadge status={paper.status} compact />
          </div>
          <div className="library-meta">
            <span>{formatTimestamp(paper.created_at)}</span>
            <span>{formatFileSize(paper.file_size_bytes)}</span>
            <span className="library-preview-signal">
              {getLibrarySignal(paper.status)}
            </span>
          </div>
        </button>
      ))}
    </div>
  );
}
