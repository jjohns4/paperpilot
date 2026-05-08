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
    <section className="surface-card content-section-card">
      <div className="preview-card-header">
        <h3>页面预览</h3>
        <span className="chip muted">{`${pages.length} 页`}</span>
      </div>
      {isLoadingContent ? (
        <p className="preview-empty">正在加载页面内容...</p>
      ) : previewPages.length > 0 ? (
        <div className="preview-list">
          {previewPages.map((page) => (
            <article key={page.id} className="preview-entry">
              <div className="preview-meta-line">
                <strong>第 {page.page_number} 页</strong>
                <span>{page.char_count} 字</span>
              </div>
              <p>{truncatePreview(page.text, 320) || "暂无可提取文本。"}</p>
            </article>
          ))}
        </div>
      ) : (
        <p className="preview-empty">暂无页面内容。</p>
      )}
    </section>
  );
}
