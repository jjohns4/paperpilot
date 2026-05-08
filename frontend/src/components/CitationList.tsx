import { formatPageRange, truncatePreview } from "@/lib/format";

type CitationItem = {
  citation_id: string;
  page_start: number;
  page_end: number;
  section: string | null;
  quote_preview: string;
};

type CitationListProps = {
  eyebrow: string;
  title: string;
  subtitle: string;
  citations: CitationItem[];
  emptyMessage: string;
};

export function CitationList({
  eyebrow,
  title,
  subtitle,
  citations,
  emptyMessage,
}: CitationListProps) {
  return (
    <section className="surface-card source-list-card">
      <div className="preview-card-header">
        <div>
          <p className="section-kicker subtle-kicker">{eyebrow}</p>
          <h3>{title}</h3>
        </div>
        <span className="panel-note">{subtitle}</span>
      </div>

      {citations.length > 0 ? (
        <div className="preview-list citation-list">
          {citations.map((citation) => (
            <article key={citation.citation_id} className="preview-entry source-card">
              <div className="preview-meta-line">
                <strong>{citation.citation_id}</strong>
                <span>{formatPageRange(citation.page_start, citation.page_end)}</span>
              </div>
              {citation.section ? (
                <div className="source-label-row">
                  <span className="chip muted">{citation.section}</span>
                </div>
              ) : null}
              <p>{truncatePreview(citation.quote_preview, 220)}</p>
            </article>
          ))}
        </div>
      ) : (
        <div className="preview-empty">{emptyMessage}</div>
      )}
    </section>
  );
}
