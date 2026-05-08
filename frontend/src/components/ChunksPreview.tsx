import { truncatePreview } from "@/lib/format";
import type { PaperChunk } from "@/lib/types";

const CHUNK_PREVIEW_LIMIT = 5;

type ChunksPreviewProps = {
  chunks: PaperChunk[];
  isLoadingContent: boolean;
};

export function ChunksPreview({
  chunks,
  isLoadingContent,
}: ChunksPreviewProps) {
  const previewChunks = chunks.slice(0, CHUNK_PREVIEW_LIMIT);

  return (
    <section className="surface-card content-section-card">
      <div className="preview-card-header">
        <h3>段落预览</h3>
        <span className="chip muted">{`${chunks.length} 段`}</span>
      </div>
      {isLoadingContent ? (
        <p className="preview-empty">正在加载段落内容...</p>
      ) : previewChunks.length > 0 ? (
        <div className="preview-list">
          {previewChunks.map((chunk) => (
            <article key={chunk.id} className="preview-entry">
              <div className="preview-meta-line chunk-meta-line">
                <strong>
                  {chunk.page_start === chunk.page_end
                    ? `第 ${chunk.page_start} 页`
                    : `第 ${chunk.page_start}-${chunk.page_end} 页`}
                </strong>
                <span>段落 {chunk.chunk_index + 1}</span>
              </div>
              <div className="chunk-submeta">
                <span>{chunk.section || "未识别章节"}</span>
                <span>{chunk.char_count} 字</span>
              </div>
              <p>{truncatePreview(chunk.text, 340) || "暂无段落内容。"}</p>
            </article>
          ))}
        </div>
      ) : (
        <p className="preview-empty">暂无段落内容。</p>
      )}
    </section>
  );
}
