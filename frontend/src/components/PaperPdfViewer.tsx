import { ErrorAlert } from "@/components/ErrorAlert";
import { formatPageRange } from "@/lib/format";
import type { Citation, PaperMapCitation } from "@/lib/types";

type ActiveCitation = Citation | PaperMapCitation;

type PaperPdfViewerProps = {
  pdfUrl: string | null;
  isLoading: boolean;
  errorMessage: string | null;
  activeCitation: ActiveCitation | null;
  onRetryLoad: () => void;
};

function buildViewerUrl(pdfUrl: string, activeCitation: ActiveCitation | null): string {
  if (!activeCitation) {
    return pdfUrl;
  }

  return `${pdfUrl}#page=${activeCitation.page_start}`;
}

export function PaperPdfViewer({
  pdfUrl,
  isLoading,
  errorMessage,
  activeCitation,
  onRetryLoad,
}: PaperPdfViewerProps) {
  return (
    <section className="surface-card paper-pdf-card">
      <div className="paper-pdf-header">
        <div>
          <p className="eyebrow subtle-kicker">原文 PDF</p>
          <h3>论文原文</h3>
        </div>
        {activeCitation ? (
          <div className="paper-pdf-focus-meta">
            <span className="chip muted">{`来源 ${activeCitation.citation_id}`}</span>
            <span className="chip muted">
              {activeCitation.page_label ?? formatPageRange(activeCitation.page_start, activeCitation.page_end)}
            </span>
            {activeCitation.section ? (
              <span className="chip muted">{activeCitation.section}</span>
            ) : null}
          </div>
        ) : null}
      </div>

      <ErrorAlert message={errorMessage} />

      {isLoading ? (
        <div className="pdf-loading-state">
          <p>正在加载原文 PDF...</p>
        </div>
      ) : pdfUrl ? (
        <iframe
          key={`${pdfUrl}-${activeCitation?.citation_id ?? "paper"}`}
          className="paper-pdf-frame"
          src={buildViewerUrl(pdfUrl, activeCitation)}
          title="原文 PDF"
        />
      ) : (
        <div className="pdf-loading-state pdf-error-state">
          <p>原文 PDF 暂不可用。</p>
          <button type="button" className="secondary-action compact" onClick={onRetryLoad}>
            重新加载
          </button>
        </div>
      )}
    </section>
  );
}
