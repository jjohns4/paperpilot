import { ChunksPreview } from "@/components/ChunksPreview";
import { PagesPreview } from "@/components/PagesPreview";
import type { PaperChunk, PaperPage } from "@/lib/types";

type ParsedTextDisclosureProps = {
  pages: PaperPage[];
  chunks: PaperChunk[];
  isLoadingContent: boolean;
  contentErrorMessage: string | null;
};

export function ParsedTextDisclosure({
  pages,
  chunks,
  isLoadingContent,
  contentErrorMessage,
}: ParsedTextDisclosureProps) {
  return (
    <details className="surface-card parsed-text-disclosure">
      <summary className="evidence-summary">
        <h3>原文解析</h3>
        <span className="panel-note">{`${pages.length} 页 / ${chunks.length} 段`}</span>
      </summary>

      {contentErrorMessage ? (
        <div className="status-banner status-banner-error parsed-text-error">
          <div>
            <h3>解析文本暂不可用</h3>
            <p>{contentErrorMessage}</p>
          </div>
        </div>
      ) : (
        <div className="parsed-text-content">
          <PagesPreview
            pages={pages}
            isLoadingContent={isLoadingContent}
          />
          <ChunksPreview
            chunks={chunks}
            isLoadingContent={isLoadingContent}
          />
        </div>
      )}
    </details>
  );
}
