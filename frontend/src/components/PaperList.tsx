import {
  PaperStatusBadge,
} from "@/components/PaperStatusBadge";
import {
  formatEmbeddingStatusLabel,
  formatFileSize,
  formatTimestamp,
  getPaperDisplayTitle,
} from "@/lib/format";
import type { Paper } from "@/lib/types";

type PaperListProps = {
  papers: Paper[];
  selectedPaperId: string | null;
  onSelectPaper: (paperId: string) => void;
};

function getLibrarySignal(paper: Paper): string {
  if (paper.status === "parsing") {
    return "正在解析";
  }
  if (paper.status === "failed") {
    return "需处理";
  }
  return formatEmbeddingStatusLabel(paper.embedding_status);
}

export function PaperList({
  papers,
  selectedPaperId,
  onSelectPaper,
}: PaperListProps) {
  return (
    <div className="library-list" role="list">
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
            <strong>{getPaperDisplayTitle(paper)}</strong>
            <PaperStatusBadge status={paper.status} compact />
          </div>
          <p className="library-filename">{paper.original_filename}</p>
          <div className="library-meta">
            <span>{formatFileSize(paper.file_size_bytes)}</span>
            <span>{formatTimestamp(paper.created_at)}</span>
          </div>
          <div className="library-footer">
            <span className="library-preview-signal">
              {getLibrarySignal(paper)}
            </span>
          </div>
        </button>
      ))}
    </div>
  );
}
