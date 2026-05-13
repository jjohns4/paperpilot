import { ErrorAlert } from "@/components/ErrorAlert";
import { PaperPdfViewer } from "@/components/PaperPdfViewer";
import { PaperReadingGuide } from "@/components/PaperReadingGuide";
import { formatFileSize, getPaperDisplayTitle } from "@/lib/format";
import type {
  Citation,
  Paper,
  PaperChunk,
  PaperMapCitation,
  PaperMapResponse,
  PaperMapSection,
  PaperPage,
} from "@/lib/types";

type FocusedCitation = {
  source: "qa" | "paper-map";
  citation: Citation | PaperMapCitation;
};

type CenterView = "paper-map" | "pdf";

type PaperWorkspaceProps = {
  selectedPaper: Paper | null;
  isLoadingPaper: boolean;
  isLoadingContent: boolean;
  isPaperMapLoading: boolean;
  contentErrorMessage: string | null;
  paperPages: PaperPage[];
  paperChunks: PaperChunk[];
  hasLibraryPapers: boolean;
  paperMap: PaperMapResponse | null;
  isGeneratingPaperMap: boolean;
  paperMapNotGenerated: boolean;
  paperMapErrorMessage: string | null;
  centerView: CenterView;
  activeCitation: FocusedCitation | null;
  paperPdfUrl: string | null;
  isLoadingPaperPdf: boolean;
  paperPdfErrorMessage: string | null;
  onUploadClick: () => void;
  onGenerateEmbeddings: () => void;
  onGeneratePaperMap: () => void;
  onRegeneratePaperMap: () => void;
  onSelectCenterView: (view: CenterView) => void;
  onSelectCitation: (citation: Citation | PaperMapCitation) => void;
  onRetryLoadPaperPdf: () => void;
  onAddMapSectionToNote: (section: PaperMapSection) => void;
};

function StatusChip({ label }: { label: string }) {
  return <span className="chip">{label}</span>;
}

function getPaperMapTabDisabledReason(
  selectedPaper: Paper | null,
  hasGeneratedPaperMap: boolean,
  isGeneratingPaperMap: boolean,
  isPaperMapLoading: boolean,
): boolean {
  if (hasGeneratedPaperMap || isGeneratingPaperMap || isPaperMapLoading) {
    return false;
  }
  if (!selectedPaper) {
    return true;
  }
  return !(
    selectedPaper.status === "ready" &&
    selectedPaper.embedding_status === "ready"
  );
}

export function PaperWorkspace({
  selectedPaper,
  isLoadingPaper,
  isLoadingContent,
  isPaperMapLoading,
  contentErrorMessage,
  paperPages,
  paperChunks,
  hasLibraryPapers,
  paperMap,
  isGeneratingPaperMap,
  paperMapNotGenerated,
  paperMapErrorMessage,
  centerView,
  activeCitation,
  paperPdfUrl,
  isLoadingPaperPdf,
  paperPdfErrorMessage,
  onUploadClick,
  onGenerateEmbeddings,
  onGeneratePaperMap,
  onRegeneratePaperMap,
  onSelectCenterView,
  onSelectCitation,
  onRetryLoadPaperPdf,
  onAddMapSectionToNote,
}: PaperWorkspaceProps) {
  const pageCount = paperPages.length;
  const chunkCount = paperChunks.length;
  const hasGeneratedPaperMap = paperMap?.status === "generated";
  const recoverablePaperMapFailureReason =
    paperMap?.status === "failed" &&
    (paperMap.failure_reason_code === "citation_validation_failed" ||
      paperMap.failure_reason_code === "retrieval_no_evidence")
      ? paperMap.failure_reason_code
      : null;
  const paperMapTabDisabled = getPaperMapTabDisabledReason(
    selectedPaper,
    hasGeneratedPaperMap,
    isGeneratingPaperMap,
    isPaperMapLoading,
  );

  const metaLine = selectedPaper
    ? `${isLoadingContent ? "原文加载中 · " : ""}${pageCount} 页 · ${chunkCount} 段 · ${formatFileSize(
        selectedPaper.file_size_bytes,
      )}`
    : "";

  const headerStatusLabel = selectedPaper
    ? isLoadingPaper
      ? "加载中"
      : selectedPaper.status === "ready"
        ? selectedPaper.embedding_status === "ready"
          ? hasGeneratedPaperMap
            ? "论文地图已生成"
            : isPaperMapLoading
              ? "正在加载论文地图"
              : "AI 就绪"
          : selectedPaper.embedding_status === "embedding"
            ? "正在准备 AI 检索"
            : "AI 检索失败"
        : selectedPaper.status === "parsing"
          ? "正在解析"
          : selectedPaper.status === "failed"
            ? "解析失败"
            : "已上传"
    : "未选择";

  const headerActions =
    selectedPaper?.status === "ready" &&
    selectedPaper.embedding_status === "ready" &&
    hasGeneratedPaperMap ? (
      <div className="reading-workspace-actions">
        <button
          type="button"
          className="secondary-action compact"
          onClick={onRegeneratePaperMap}
          disabled={isGeneratingPaperMap}
        >
          {isGeneratingPaperMap ? "重新生成中..." : "重新生成"}
        </button>
      </div>
    ) : null;

  const renderPaperMapView = () => {
    if (hasGeneratedPaperMap && paperMap) {
      return (
        <PaperReadingGuide
          paperMap={paperMap}
          onSelectCitation={onSelectCitation}
          onAddSectionToNote={onAddMapSectionToNote}
        />
      );
    }

    if (isGeneratingPaperMap || isPaperMapLoading) {
      return (
        <section className="surface-card reading-start-card">
          <div className="preview-card-header">
            <div>
              <h3>正在生成论文地图...</h3>
              <p className="paper-subtitle">完成后会在这里显示阅读路线。</p>
            </div>
          </div>
        </section>
      );
    }

    if (paperMap?.status === "failed") {
      return (
        <section
          className={
            hasLegacyRecoverablePaperMapFailure
              ? "surface-card reading-start-card"
              : "surface-card reading-start-card answer-card-warning"
          }
        >
          <div className="preview-card-header">
            <div>
              <h3>
                {recoverablePaperMapFailureReason
                  ? "这篇论文地图需要重新生成"
                  : "论文地图生成失败"}
              </h3>
              <p className="paper-subtitle">
                {recoverablePaperMapFailureReason === "citation_validation_failed"
                  ? "该记录来自旧版引用校验失败结果。重新生成后会按当前更稳健的引用策略产出论文地图。"
                  : recoverablePaperMapFailureReason === "retrieval_no_evidence"
                    ? "当前没有足够可靠证据生成完整论文地图。可稍后重试，或在提问区直接查看原文。"
                    : paperMap.error_message || paperMapErrorMessage || "当前生成未成功，请重试。"}
              </p>
            </div>
          </div>

          <div className="reading-primary-actions">
            <button
              type="button"
              className="primary-action"
              onClick={onGeneratePaperMap}
              disabled={paperMapTabDisabled || isGeneratingPaperMap}
            >
              {isGeneratingPaperMap ? "重试生成中..." : "重试生成论文地图"}
            </button>
          </div>
        </section>
      );
    }

    if (paperMapNotGenerated) {
      return (
        <section className="surface-card reading-start-card">
          <div className="preview-card-header">
            <div>
              <h3>未找到已生成的论文地图</h3>
              <p className="paper-subtitle">可以重新生成一次，或先回到原文 PDF。</p>
            </div>
          </div>

          <div className="reading-primary-actions">
            <button
              type="button"
              className="primary-action"
              onClick={onGeneratePaperMap}
              disabled={paperMapTabDisabled || isGeneratingPaperMap}
            >
              生成论文地图
            </button>
          </div>
        </section>
      );
    }

    return (
      <section className="surface-card reading-start-card">
        <div className="preview-card-header">
          <div>
            <h3>还没有生成论文地图</h3>
            <p className="paper-subtitle">
              生成后会得到研究问题、核心贡献、方法流程、实验结论、局限性与阅读建议。
            </p>
          </div>
        </div>

        <div className="reading-primary-actions">
          <button
            type="button"
            className="primary-action"
            onClick={onGeneratePaperMap}
            disabled={paperMapTabDisabled || isGeneratingPaperMap}
          >
            {isGeneratingPaperMap ? "生成论文地图中..." : "生成论文地图"}
          </button>
        </div>
      </section>
    );
  };

  return (
    <section className="workspace-panel center-panel reading-workspace-panel">
      <div className="workspace-section-heading sticky-section-heading reading-workspace-header">
        <div className="reading-workspace-title-block">
          <div className="reading-workspace-title-row">
            <h2>{selectedPaper ? getPaperDisplayTitle(selectedPaper) : "论文阅读工作台"}</h2>
            <StatusChip label={headerStatusLabel} />
          </div>
          {metaLine ? <p className="reading-workspace-meta">{metaLine}</p> : null}
        </div>

        {headerActions}
      </div>

      {!selectedPaper ? (
        <div className="empty-state-card roomy-card onboarding-empty-state reading-empty-state">
          <h3>上传或选择论文</h3>
          <div className="empty-state-actions">
            <button type="button" className="primary-action" onClick={onUploadClick}>
              上传 PDF
            </button>
            <p className="empty-state-support">
              {hasLibraryPapers ? "或从左侧论文库打开一篇论文。" : "从这里开始建立你的论文阅读工作台。"}
            </p>
          </div>
        </div>
      ) : (
        <>
          <div className="reading-workspace-tabs">
            <button
              type="button"
              className={centerView === "paper-map" ? "tab active" : "tab"}
              onClick={() => onSelectCenterView("paper-map")}
              disabled={paperMapTabDisabled}
            >
              论文地图
            </button>
            <button
              type="button"
              className={centerView === "pdf" ? "tab active" : "tab"}
              onClick={() => onSelectCenterView("pdf")}
            >
              原文 PDF
            </button>
          </div>

          <ErrorAlert message={paperMapErrorMessage} />
          <ErrorAlert message={contentErrorMessage} />

          {centerView === "paper-map" ? (
            <div className="workspace-stack reading-workspace-stack">{renderPaperMapView()}</div>
          ) : (
            <PaperPdfViewer
              pdfUrl={paperPdfUrl}
              isLoading={isLoadingPaperPdf}
              errorMessage={paperPdfErrorMessage}
              activeCitation={activeCitation}
              onRetryLoad={onRetryLoadPaperPdf}
            />
          )}
        </>
      )}

      {selectedPaper?.status === "ready" &&
      selectedPaper.embedding_status !== "ready" ? (
        <div className="reading-workspace-inline-action">
          <span className="panel-note">
            {selectedPaper.embedding_status === "failed"
              ? selectedPaper.embedding_error_message || "AI 检索准备失败。"
              : "AI 检索尚未准备完成。"}
          </span>
          <button
            type="button"
            className="secondary-action compact"
            onClick={onGenerateEmbeddings}
            disabled={selectedPaper.embedding_status === "embedding"}
          >
            {selectedPaper.embedding_status === "failed"
              ? "重新准备 AI 检索"
              : selectedPaper.embedding_status === "embedding"
                ? "正在准备 AI 检索..."
                : "准备 AI 检索"}
          </button>
        </div>
      ) : null}
    </section>
  );
}
