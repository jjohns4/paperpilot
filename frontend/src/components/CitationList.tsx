import { formatPageRange } from "@/lib/format";

type CitationItem = {
  citation_id: string;
  page_start: number | null;
  page_end: number | null;
  page_label?: string | null;
  section: string | null;
  quote_preview: string | null;
};

type CitationListProps = {
  title: string;
  citations: CitationItem[];
  emptyMessage: string;
  onCitationClick?: (citation: CitationItem) => void;
  onSelectCitation?: (citation: CitationItem) => void;
};

export function CitationList({
  title,
  citations,
  emptyMessage,
  onCitationClick,
  onSelectCitation,
}: CitationListProps) {
  const handleCitationClick = onCitationClick ?? onSelectCitation;

  function getPageText(citation: CitationItem): string {
    if (citation.page_label?.trim()) {
      return citation.page_label;
    }
    if (citation.page_start && citation.page_end) {
      return formatPageRange(citation.page_start, citation.page_end);
    }
    return "页码缺失";
  }

  return (
    <section className="surface-card source-list-card">
      <div className="preview-card-header">
        <h3>{title}</h3>
      </div>

      {citations.length > 0 ? (
        <div className="preview-list citation-list">
          {citations.map((citation) => (
            <article key={citation.citation_id} className="preview-entry source-card">
              <div className="preview-meta-line">
                <strong>{`来源 ${citation.citation_id}`}</strong>
                <span>{getPageText(citation)}</span>
              </div>
              {citation.section ? (
                <div className="source-label-row">
                  <span className="chip muted">{citation.section}</span>
                </div>
              ) : null}
              <p>{citation.quote_preview?.trim() || "当前来源暂缺少可复查摘录。"}</p>
              {handleCitationClick ? (
                <div className="source-action-row">
                  <button
                    type="button"
                    className="secondary-action compact"
                    onClick={() => handleCitationClick(citation)}
                  >
                    查看原文
                  </button>
                </div>
              ) : null}
            </article>
          ))}
        </div>
      ) : (
        <div className="preview-empty">{emptyMessage}</div>
      )}
    </section>
  );
}
