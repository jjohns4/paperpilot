import { ErrorAlert } from "@/components/ErrorAlert";
import { formatTimestamp, truncatePreview } from "@/lib/format";
import type { PaperMapCitation, PaperMapResponse } from "@/lib/types";

type PaperMapPanelProps = {
  paperMap: PaperMapResponse | null;
  isGeneratingPaperMap: boolean;
  isPaperMapLoading: boolean;
  paperMapErrorMessage: string | null;
  paperMapDisabledReason: string | null;
  onGeneratePaperMap: () => void;
  onOpenPaperMapInCenter: () => void;
  onSelectCitation: (citation: PaperMapCitation) => void;
};

export function PaperMapPanel({
  paperMap,
  isGeneratingPaperMap,
  isPaperMapLoading,
  paperMapErrorMessage,
  paperMapDisabledReason,
  onGeneratePaperMap,
  onOpenPaperMapInCenter,
  onSelectCitation,
}: PaperMapPanelProps) {
  const firstCitation = paperMap?.citations[0] ?? null;

  return (
    <div className="assistant-tab-panel">
      <div className="assistant-intro">
        <h3>阅读路线</h3>
        <p>论文地图主体会显示在中间阅读区，这里只保留生成与查看入口。</p>
      </div>

      <ErrorAlert message={paperMapErrorMessage} />

      {paperMap?.status === "generated" ? (
        <section className="surface-card generate-map-card">
          <div className="preview-card-header">
            <div>
              <h3>已生成阅读路线</h3>
              <p className="panel-note">
                {paperMap.generated_at
                  ? `生成时间 ${formatTimestamp(paperMap.generated_at)}`
                  : "可在中间阅读区查看完整内容"}
              </p>
            </div>
          </div>

          <p className="paper-map-summary">
            {truncatePreview(paperMap.one_sentence_summary.summary, 180)}
          </p>

          <div className="assistant-actions-row">
            <button
              type="button"
              className="primary-action"
              onClick={onOpenPaperMapInCenter}
            >
              在中间查看
            </button>
            <button
              type="button"
              className="secondary-action compact"
              onClick={onGeneratePaperMap}
              disabled={Boolean(paperMapDisabledReason) || isGeneratingPaperMap}
            >
              {isGeneratingPaperMap ? "重新生成中..." : "重新生成论文地图"}
            </button>
          </div>

          {firstCitation ? (
            <div className="compact-map-note-row">
              <span className="panel-note">可直接核查一个来源：</span>
              <button
                type="button"
                className="secondary-action compact"
                onClick={() => onSelectCitation(firstCitation)}
              >
                查看 {firstCitation.citation_id}
              </button>
            </div>
          ) : null}
        </section>
      ) : paperMap?.status === "failed" ? (
        <section className="surface-card generate-map-card answer-card-warning">
          <h3>阅读路线生成失败，可以重试。</h3>
          <div className="assistant-actions-row">
            <button
              type="button"
              className="primary-action"
              onClick={onGeneratePaperMap}
              disabled={Boolean(paperMapDisabledReason) || isGeneratingPaperMap}
            >
              {isGeneratingPaperMap ? "重新生成中..." : "重新生成论文地图"}
            </button>
          </div>
          {paperMapDisabledReason ? (
            <p className="form-hint secondary-note">{paperMapDisabledReason}</p>
          ) : null}
        </section>
      ) : isGeneratingPaperMap ? (
        <section className="surface-card generate-map-card">
          <h3>正在生成阅读路线...</h3>
          <p>完成后，中间阅读区会显示完整论文地图。</p>
        </section>
      ) : isPaperMapLoading ? (
        <section className="surface-card generate-map-card">
          <h3>正在加载阅读路线...</h3>
        </section>
      ) : paperMapNotGenerated || !paperMap ? (
        <section className="surface-card generate-map-card">
          <h3>生成阅读路线</h3>
          <p>生成面向阅读的中文提纲，帮助你先抓住研究问题、贡献与方法。</p>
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
