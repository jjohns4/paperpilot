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
    <section className="preview-card">
      <div className="preview-card-header">
        <div>
          <p className="section-kicker">Chunks preview</p>
          <h3>{chunks.length} stored chunks</h3>
        </div>
        <span className="chip muted">
          {isLoadingContent ? "loading" : `${previewChunks.length} shown`}
        </span>
      </div>
      {isLoadingContent ? (
        <p className="preview-empty">
          Loading page-aware chunk previews from the protected parsing API.
        </p>
      ) : previewChunks.length > 0 ? (
        <div className="preview-list">
          {previewChunks.map((chunk) => (
            <article key={chunk.id} className="preview-entry">
              <div className="preview-meta-line chunk-meta-line">
                <strong>Chunk {chunk.chunk_index}</strong>
                <span>
                  pages {chunk.page_start}-{chunk.page_end}
                </span>
              </div>
              <div className="chunk-submeta">
                <span>{chunk.section || "No section heuristic"}</span>
                <span>{chunk.char_count} chars</span>
              </div>
              <p>{truncatePreview(chunk.text, 340) || "No chunk text available."}</p>
            </article>
          ))}
        </div>
      ) : (
        <p className="preview-empty">
          No stored chunks are available for preview yet.
        </p>
      )}
    </section>
  );
}
