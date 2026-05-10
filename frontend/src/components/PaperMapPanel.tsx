import { CitationList } from "@/components/CitationList";
import { ErrorAlert } from "@/components/ErrorAlert";
import { EvidenceDetails } from "@/components/EvidenceDetails";
import { PaperMapSectionCard } from "@/components/PaperMapSectionCard";
import { formatPageRange, formatTimestamp } from "@/lib/format";
import type { PaperMapResponse } from "@/lib/types";

type PaperMapPanelProps = {
  paperMap: PaperMapResponse | null;
  isGeneratingPaperMap: boolean;
  paperMapErrorMessage: string | null;
  paperMapNotGenerated: boolean;
  paperMapDisabledReason: string | null;
  onGeneratePaperMap: () => void;
};

function formatTraceTaskLabel(taskName: string): string {
  if (taskName === "overview") {
    return "总体概览";
  }
  if (taskName === "research_problem") {
    return "研究问题";
  }
  if (taskName === "contributions") {
    return "核心贡献";
  }
  if (taskName === "method_pipeline") {
    return "方法流程";
  }
  if (taskName === "experiments") {
    return "实验与结论";
  }
  if (taskName === "limitations") {
    return "局限性";
  }
  if (taskName === "reading_path") {
    return "阅读建议";
  }
  return taskName.replaceAll("_", " ");
}

export function PaperMapPanel({
  paperMap,
  isGeneratingPaperMap,
  paperMapErrorMessage,
  paperMapNotGenerated,
  paperMapDisabledReason,
  onGeneratePaperMap,
}: PaperMapPanelProps) {
  return (
    <div className="assistant-tab-panel">
      <div className="assistant-intro">
        <h3>论文地图</h3>
      </div>

      <ErrorAlert message={paperMapErrorMessage} />

      {paperMap?.status === "generated" ? (
        <div className="assistant-results-stack">
          <p className="panel-note">
            {paperMap.generated_at
              ? `生成时间 ${formatTimestamp(paperMap.generated_at)}`
              : "已生成论文地图"}
          </p>

          <div className="paper-map-section-grid">
            <PaperMapSectionCard section={paperMap.one_sentence_summary} hero />
            <PaperMapSectionCard section={paperMap.research_problem} />
            <PaperMapSectionCard section={paperMap.contributions} />
            <PaperMapSectionCard section={paperMap.method_pipeline} />
            <PaperMapSectionCard section={paperMap.experiments} />
            <PaperMapSectionCard section={paperMap.limitations} />
            <PaperMapSectionCard section={paperMap.suggested_reading_path} />

            <section className="surface-card paper-map-section-card">
              <div className="preview-card-header">
                <h3>关键术语</h3>
                <span className="panel-note">{paperMap.key_terms.length} 项</span>
              </div>

              {paperMap.key_terms.length > 0 ? (
                <div className="preview-list paper-map-items-list">
                  {paperMap.key_terms.map((term, index) => (
                    <article
                      key={`${term.text}-${index}`}
                      className="preview-entry paper-map-item"
                    >
                      <div className="paper-map-item-header">
                        <strong>{term.text}</strong>
                        {term.citation_ids.length > 0 ? (
                          <div className="citation-chip-row">
                            {term.citation_ids.map((citationId) => (
                              <span key={citationId} className="chip muted">
                                {citationId}
                              </span>
                            ))}
                          </div>
                        ) : null}
                      </div>
                    </article>
                  ))}
                </div>
              ) : (
                <div className="preview-empty">暂无关键术语。</div>
              )}
            </section>
          </div>

          <CitationList
            title="引用来源"
            citations={paperMap.citations}
            emptyMessage="当前论文地图暂无引用来源。"
          />

          <EvidenceDetails
            title="生成依据"
            subtitle="技术详情"
          >
            {paperMap.retrieval_trace.length > 0 ? (
              <div className="preview-list evidence-list">
                {paperMap.retrieval_trace.map((traceItem) => (
                  <article
                    key={`${traceItem.task_name}-${traceItem.rank}-${traceItem.page_start}`}
                    className="preview-entry"
                  >
                    <div className="preview-meta-line">
                      <strong>{formatTraceTaskLabel(traceItem.task_name)}</strong>
                      <span>{formatPageRange(traceItem.page_start, traceItem.page_end)}</span>
                    </div>
                    <div className="chunk-submeta technical-submeta">
                      <span>{traceItem.query}</span>
                      {traceItem.citation_id ? <span>{traceItem.citation_id}</span> : null}
                      {traceItem.section ? <span>{traceItem.section}</span> : null}
                    </div>
                  </article>
                ))}
              </div>
            ) : (
              <div className="preview-empty">暂无生成依据。</div>
            )}
          </EvidenceDetails>
        </div>
      ) : paperMap?.status === "failed" ? (
        <section className="surface-card generate-map-card answer-card-warning">
          <h3>论文地图生成失败，可以重试。</h3>
          <div className="assistant-actions-row">
            <button
              type="button"
              className="primary-action"
              onClick={onGeneratePaperMap}
              disabled={Boolean(paperMapDisabledReason) || isGeneratingPaperMap}
            >
              重新生成论文地图
            </button>
          </div>
        </section>
      ) : isGeneratingPaperMap ? (
        <section className="surface-card generate-map-card">
          <h3>正在生成论文地图...</h3>
        </section>
      ) : paperMapNotGenerated || !paperMap ? (
        <section className="surface-card generate-map-card">
          <h3>生成论文地图</h3>
          <p>生成基于论文证据的阅读指引。</p>
          <div className="assistant-actions-row">
            <button
              type="button"
              className="primary-action"
              onClick={onGeneratePaperMap}
              disabled={Boolean(paperMapDisabledReason) || isGeneratingPaperMap}
            >
              生成论文地图
            </button>
          </div>
          {paperMapDisabledReason ? (
            <p className="form-hint secondary-note">{paperMapDisabledReason}</p>
          ) : null}
        </section>
      ) : null}
    </div>
  );
}
