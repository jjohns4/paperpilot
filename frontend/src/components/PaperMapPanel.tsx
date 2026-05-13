import { ErrorAlert } from "@/components/ErrorAlert";
import { formatTimestamp, truncatePreview } from "@/lib/format";
import type { PaperMapResponse } from "@/lib/types";

type PaperMapPanelProps = {
  paperMap: PaperMapResponse | null;
  isGeneratingPaperMap: boolean;
  isPaperMapLoading: boolean;
  paperMapNotGenerated: boolean;
  paperMapErrorMessage: string | null;
  paperMapDisabledReason: string | null;
  onGeneratePaperMap: () => void;
  onRegeneratePaperMap: () => void;
  onOpenPaperMapInCenter: () => void;
};

export function PaperMapPanel({
  paperMap,
  isGeneratingPaperMap,
  isPaperMapLoading,
  paperMapNotGenerated,
  paperMapErrorMessage,
  paperMapDisabledReason,
  onGeneratePaperMap,
  onRegeneratePaperMap,
  onOpenPaperMapInCenter,
}: PaperMapPanelProps) {
  const recoverablePaperMapFailureReason =
    paperMap?.status === "failed" &&
    (paperMap.failure_reason_code === "citation_validation_failed" ||
      paperMap.failure_reason_code === "retrieval_no_evidence")
      ? paperMap.failure_reason_code
      : null;

  return (
    <div className="assistant-tab-panel">
      <div className="assistant-intro">
        <h3>阅读路线</h3>
        <p>论文地图会显示在中间阅读区，这里只保留生成与查看入口。</p>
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
              onClick={onRegeneratePaperMap}
              disabled={Boolean(paperMapDisabledReason) || isGeneratingPaperMap}
            >
              {isGeneratingPaperMap ? "重新生成中..." : "重新生成论文地图"}
            </button>
          </div>
        </section>
      ) : paperMap?.status === "failed" ? (
        <section
          className={
            recoverablePaperMapFailureReason
              ? "surface-card generate-map-card"
              : "surface-card generate-map-card answer-card-warning"
          }
        >
          <h3>
            {recoverablePaperMapFailureReason
              ? "这篇论文地图需要重新生成。"
              : "阅读路线生成失败，可以重试。"}
          </h3>
          <p className="paper-subtitle">
            {recoverablePaperMapFailureReason === "citation_validation_failed"
              ? "旧版引用校验失败记录不会继续展示内部问题。重新生成后会按当前更稳健的引用策略处理。"
              : recoverablePaperMapFailureReason === "retrieval_no_evidence"
                ? "当前没有足够可靠证据生成完整阅读路线。可稍后重试。"
              : paperMap.error_message || paperMapErrorMessage || "当前生成未成功。"}
          </p>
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
          <p>生成当前论文的阅读路线。</p>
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
