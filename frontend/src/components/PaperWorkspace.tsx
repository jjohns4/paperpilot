import { ChunksPreview } from "@/components/ChunksPreview";
import { PagesPreview } from "@/components/PagesPreview";
import { PaperStatusBadge } from "@/components/PaperStatusBadge";
import { formatFileSize, formatTimestamp } from "@/lib/format";
import type { Paper, PaperChunk, PaperPage } from "@/lib/types";

type PaperWorkspaceProps = {
  selectedPaper: Paper | null;
  isLoadingPaper: boolean;
  isLoadingContent: boolean;
  contentErrorMessage: string | null;
  paperPages: PaperPage[];
  paperChunks: PaperChunk[];
};

export function PaperWorkspace({
  selectedPaper,
  isLoadingPaper,
  isLoadingContent,
  contentErrorMessage,
  paperPages,
  paperChunks,
}: PaperWorkspaceProps) {
  return (
    <section className="workspace-panel viewer-panel">
      <div className="panel-heading">
        <div>
          <p className="section-kicker">Center panel</p>
          <h2>Parsing and content preview</h2>
        </div>
        <span className="chip">
          {isLoadingPaper
            ? "loading paper"
            : selectedPaper
              ? selectedPaper.status
              : "no paper"}
        </span>
      </div>

      {selectedPaper ? (
        <div className="paper-detail-grid">
          <div className="paper-summary-card">
            <div className="paper-summary-header">
              <div>
                <p className="section-kicker">Selected paper</p>
                <h3>{selectedPaper.original_filename}</h3>
              </div>
              <PaperStatusBadge status={selectedPaper.status} />
            </div>
            <div className="paper-summary-grid">
              <div>
                <span>File size</span>
                <strong>{formatFileSize(selectedPaper.file_size_bytes)}</strong>
              </div>
              <div>
                <span>Uploaded</span>
                <strong>{formatTimestamp(selectedPaper.created_at)}</strong>
              </div>
              <div>
                <span>Pages parsed</span>
                <strong>
                  {selectedPaper.status === "ready" ? paperPages.length : "Pending"}
                </strong>
              </div>
              <div>
                <span>Chunks available</span>
                <strong>
                  {selectedPaper.status === "ready" ? paperChunks.length : "Pending"}
                </strong>
              </div>
            </div>
          </div>

          {selectedPaper.status === "parsing" ? (
            <div className="status-card status-parsing-card">
              <strong>Parsing in progress</strong>
              <p>
                PaperPilot is polling the backend every 2 seconds for this paper.
                Pages and chunks will appear here as soon as the worker finishes
                parsing.
              </p>
            </div>
          ) : null}

          {selectedPaper.status === "failed" ? (
            <div className="status-card status-failed-card">
              <strong>Parsing failed</strong>
              <p>{selectedPaper.error_message || "The backend reported a parsing failure."}</p>
            </div>
          ) : null}

          {contentErrorMessage ? (
            <div className="status-card status-failed-card">
              <strong>Content preview unavailable</strong>
              <p>{contentErrorMessage}</p>
            </div>
          ) : null}

          <div className="metadata-card">
            <p className="section-kicker">Paper metadata</p>
            <dl className="metadata-list">
              <div>
                <dt>Status</dt>
                <dd>{selectedPaper.status}</dd>
              </div>
              <div>
                <dt>Content type</dt>
                <dd>{selectedPaper.content_type}</dd>
              </div>
              <div>
                <dt>Current stage</dt>
                <dd>Protected upload, parsing, pages, and chunks preview only.</dd>
              </div>
            </dl>
            <details className="debug-card">
              <summary>Developer details</summary>
              <div className="debug-content">
                <div>
                  <p className="section-kicker">Paper ID</p>
                  <code>{selectedPaper.id}</code>
                </div>
                <div>
                  <p className="section-kicker">Storage path</p>
                  <code>{selectedPaper.storage_path}</code>
                </div>
              </div>
            </details>
          </div>

          <div className="viewer-placeholder">
            <div className="viewer-page">
              <p className="section-kicker">PDF area placeholder</p>
              <h3>{selectedPaper.original_filename}</h3>
              <p>
                Real PDF rendering is still deferred. This reserved area will later
                show the PDF, page navigation, and citation targets.
              </p>
              <div className="page-lines">
                <span />
                <span />
                <span />
                <span />
                <span />
              </div>
            </div>
          </div>

          {selectedPaper.status === "ready" ? (
            <div className="content-preview-grid">
              <PagesPreview
                pages={paperPages}
                isLoadingContent={isLoadingContent}
              />
              <ChunksPreview
                chunks={paperChunks}
                isLoadingContent={isLoadingContent}
              />
            </div>
          ) : null}
        </div>
      ) : (
        <div className="empty-card tall">
          <strong>No paper selected</strong>
          <p>
            Choose a paper from the library after upload. This center panel shows
            real parsing status now, and it will later host the PDF reader, page
            navigation, and citation targets.
          </p>
        </div>
      )}
    </section>
  );
}
