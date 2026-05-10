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
  deletingPaperId: string | null;
  onSelectPaper: (paperId: string) => void;
  onDeletePaper: (paperId: string) => void;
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
  deletingPaperId,
  onSelectPaper,
  onDeletePaper,
}: PaperListProps) {
  return (
    <div className="library-list" role="list">
      {papers.map((paper) => (
        <article
          key={paper.id}
          className={
            paper.id === selectedPaperId ? "library-card active" : "library-card"
          }
          role="listitem"
        >
          <div className="library-card-header">
            <PaperStatusBadge status={paper.status} compact />
            <button
              type="button"
              className="library-delete-action"
              onClick={(event) => {
                event.stopPropagation();
                onDeletePaper(paper.id);
              }}
              disabled={deletingPaperId === paper.id}
            >
              {deletingPaperId === paper.id ? "删除中..." : "删除"}
            </button>
          </div>
          <button
            type="button"
            className="library-select-button"
            onClick={() => onSelectPaper(paper.id)}
          >
            <strong>{getPaperDisplayTitle(paper)}</strong>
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
        </article>
      ))}
    </div>
  );
}
