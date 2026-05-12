import type { Citation, PaperMapCitation } from "@/lib/types";

type InspectableCitation = Citation | PaperMapCitation;

type SourceInspectorProps = {
  citation: InspectableCitation;
  backLabel: string;
  onBack: () => void;
};

export function SourceInspector({
  citation,
  backLabel,
  onBack,
}: SourceInspectorProps) {
  return (
    <div className="workspace-stack reading-workspace-stack">
      <section className="surface-card source-inspector-card">
        <div className="preview-card-header">
          <div>
            <h3>来源核查</h3>
            <p className="paper-subtitle">核查当前回答或论文地图所引用的论文原文。</p>
          </div>
          <button
            type="button"
            className="secondary-action compact"
            onClick={onBack}
          >
            {backLabel}
          </button>
        </div>

        <div className="source-inspector-meta">
          <span className="chip muted">{`来源 ${citation.citation_id}`}</span>
          <span className="chip muted">
            {citation.page_label ?? `第 ${citation.page_start}${citation.page_start === citation.page_end ? "" : `-${citation.page_end}`} 页`}
          </span>
          {citation.section ? <span className="chip muted">{citation.section}</span> : null}
        </div>

        <div className="source-inspector-quote">
          <p>{citation.quote_preview}</p>
        </div>
      </section>
    </div>
  );
}
