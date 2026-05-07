import { truncatePreview } from "@/lib/format";
import type { PaperPage } from "@/lib/types";

const PAGE_PREVIEW_LIMIT = 4;

type PagesPreviewProps = {
  pages: PaperPage[];
  isLoadingContent: boolean;
};

export function PagesPreview({
  pages,
  isLoadingContent,
}: PagesPreviewProps) {
  const previewPages = pages.slice(0, PAGE_PREVIEW_LIMIT);

  return (
    <section className="preview-card">
      <div className="preview-card-header">
        <div>
          <p className="section-kicker">Pages preview</p>
          <h3>{pages.length} parsed pages</h3>
        </div>
        <span className="chip muted">
          {isLoadingContent ? "loading" : `${previewPages.length} shown`}
        </span>
      </div>
      {isLoadingContent ? (
        <p className="preview-empty">
          Loading page text previews from the protected parsing API.
        </p>
      ) : previewPages.length > 0 ? (
        <div className="preview-list">
          {previewPages.map((page) => (
            <article key={page.id} className="preview-entry">
              <div className="preview-meta-line">
                <strong>Page {page.page_number}</strong>
                <span>{page.char_count} chars</span>
              </div>
              <p>{truncatePreview(page.text, 320) || "No extractable text."}</p>
            </article>
          ))}
        </div>
      ) : (
        <p className="preview-empty">
          No parsed page text is available for preview yet.
        </p>
      )}
    </section>
  );
}
