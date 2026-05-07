import type { RefObject } from "react";

import { PaperList } from "@/components/PaperList";
import { UploadPanel } from "@/components/UploadPanel";
import type { Paper, PaperStatus } from "@/lib/types";

type LibrarySidebarProps = {
  fileInputRef: RefObject<HTMLInputElement | null>;
  isUploading: boolean;
  selectedPaperStatus: PaperStatus | null;
  onFileChange: (event: React.ChangeEvent<HTMLInputElement>) => void;
  isLoadingLibrary: boolean;
  isRefreshingLibrary: boolean;
  papers: Paper[];
  selectedPaperId: string | null;
  onSelectPaper: (paperId: string) => void;
  onRefreshLibrary: () => void;
};

export function LibrarySidebar({
  fileInputRef,
  isUploading,
  selectedPaperStatus,
  onFileChange,
  isLoadingLibrary,
  isRefreshingLibrary,
  papers,
  selectedPaperId,
  onSelectPaper,
  onRefreshLibrary,
}: LibrarySidebarProps) {
  return (
    <aside className="workspace-panel left-rail">
      <UploadPanel
        fileInputRef={fileInputRef}
        isUploading={isUploading}
        selectedPaperStatus={selectedPaperStatus}
        onFileChange={onFileChange}
      />

      <div className="panel-heading library-heading">
        <div>
          <p className="section-kicker">Paper library</p>
          <h2>Protected papers from the backend</h2>
        </div>
        <div className="library-actions">
          <span className="chip muted">
            {isLoadingLibrary ? "loading" : `${papers.length} papers`}
          </span>
          <button
            type="button"
            className="secondary-action compact"
            onClick={onRefreshLibrary}
            disabled={isLoadingLibrary}
          >
            {isRefreshingLibrary ? "Refreshing..." : "Refresh library"}
          </button>
        </div>
      </div>

      {isLoadingLibrary ? (
        <div className="empty-card">
          <strong>Loading library</strong>
          <p>Protected paper records are being loaded from `/api/papers`.</p>
        </div>
      ) : null}

      {!isLoadingLibrary && papers.length === 0 ? (
        <div className="empty-card">
          <strong>Empty library</strong>
          <p>
            Upload the first academic PDF to create a real parsing candidate in
            the private beta library.
          </p>
        </div>
      ) : null}

      <PaperList
        papers={papers}
        selectedPaperId={selectedPaperId}
        onSelectPaper={onSelectPaper}
      />
    </aside>
  );
}
