import { ErrorAlert } from "@/components/ErrorAlert";
import { formatPageRange } from "@/lib/format";
import type { Citation, PaperMapCitation } from "@/lib/types";

type ActiveCitation = {
  source: "qa" | "paper-map";
  citation: Citation | PaperMapCitation;
};

type PaperPdfViewerProps = {
  pdfUrl: string | null;
  isLoading: boolean;
  errorMessage: string | null;
  activeCitation: ActiveCitation | null;
  onRetryLoad: () => void;
};

function buildViewerUrl(pdfUrl: string, activeCitation: ActiveCitation | null): string {
  const pageStart = activeCitation?.citation.page_start;
  if (!activeCitation || typeof pageStart !== "number" || pageStart <= 0) {
    return pdfUrl;
  }

  return `${pdfUrl}#page=${pageStart}`;
}

export function PaperPdfViewer({
  pdfUrl,
  isLoading,
  errorMessage,
  activeCitation,
  onRetryLoad,
}: PaperPdfViewerProps) {
  const activeCitationItem = activeCitation?.citation ?? null;
  const activePageLabel = activeCitationItem
    ? activeCitationItem.page_label?.trim() ||
      (activeCitationItem.page_start && activeCitationItem.page_end
        ? formatPageRange(activeCitationItem.page_start, activeCitationItem.page_end)
        : null)
    : null;
  const hasLocatablePage =
    typeof activeCitationItem?.page_start === "number" && activeCitationItem.page_start > 0;
  const showLegacyPaperMapHint =
    activeCitation?.source === "paper-map" && !activeCitationItem?.quote_preview?.trim();
  const viewerKey =
    pdfUrl && hasLocatablePage && activeCitationItem
      ? `${pdfUrl}-${activeCitationItem.citation_id}-${activeCitationItem.page_start}-${activeCitationItem.page_end ?? "none"}`
      : pdfUrl ?? "paper";

  return (
    <section className="surface-card paper-pdf-card">
      <div className="paper-pdf-header">
        <div>
          <p className="eyebrow subtle-kicker">原文 PDF</p>
          <h3>论文原文</h3>
        </div>
        {activeCitationItem ? (
          <div className="paper-pdf-focus-meta">
            <span className="chip muted">{`来源 ${activeCitationItem.citation_id}`}</span>
            <span className="chip muted">
              {hasLocatablePage ? `相关页 ${activePageLabel}` : "来源页缺失"}
            </span>
          </div>
        ) : null}
      </div>

      <ErrorAlert message={errorMessage} />

      {activeCitationItem ? (
        <p className="paper-pdf-context-line">
          {hasLocatablePage
            ? `查看原文 · ${activeCitationItem.citation_id} · 相关页 ${activePageLabel}`
            : `查看原文 · ${activeCitationItem.citation_id} · 该引用缺少来源页信息`}
          {showLegacyPaperMapHint ? "。该论文地图的来源页定位可能不完整。" : ""}
        </p>
      ) : null}

      {isLoading ? (
        <div className="pdf-loading-state">
          <p>正在加载原文 PDF...</p>
        </div>
      ) : pdfUrl ? (
        <iframe
          key={viewerKey}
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
