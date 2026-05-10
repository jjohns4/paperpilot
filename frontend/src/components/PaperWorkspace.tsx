import { ChunksPreview } from "@/components/ChunksPreview";
import { PagesPreview } from "@/components/PagesPreview";
import {
  PaperStatusBadge,
  formatPaperStatusLabel,
} from "@/components/PaperStatusBadge";
import {
  formatFileSize,
  formatTimestamp,
  getPaperDisplayTitle,
  truncatePreview,
} from "@/lib/format";
import type { Paper, PaperChunk, PaperPage } from "@/lib/types";

type PaperWorkspaceProps = {
  selectedPaper: Paper | null;
  isLoadingPaper: boolean;
  isLoadingContent: boolean;
  contentErrorMessage: string | null;
  paperPages: PaperPage[];
  paperChunks: PaperChunk[];
  hasLibraryPapers: boolean;
  onUploadClick: () => void;
};

function getWorkspaceStatusCopy(paper: Paper): {
  title: string;
  message: string;
  tone: "default" | "progress" | "error" | "ready";
} {
  if (paper.status === "parsing") {
    return {
      title: "正在解析论文",
      message: "正在提取页面与段落内容。",
      tone: "progress",
    };
  }

  if (paper.status === "failed") {
    return {
      title: "论文解析失败",
      message: paper.error_message || "当前论文暂时无法完成解析。",
      tone: "error",
    };
  }

  if (paper.embedding_status === "embedding") {
    return {
      title: "正在准备 AI 检索",
      message: "论文已解析，正在准备提问与论文地图所需的检索能力。",
      tone: "progress",
    };
  }

  if (paper.embedding_status === "failed") {
    return {
      title: "AI 检索准备失败",
      message:
        paper.embedding_error_message ||
        "请重新准备 AI 检索后再使用提问与论文地图。",
      tone: "error",
    };
  }

  if (paper.embedding_status === "ready") {
    return {
      title: "AI 就绪",
      message: "现在可以提问，也可以生成论文地图。",
      tone: "ready",
    };
  }

  return {
    title: "论文已解析",
    message: "可先查看解析内容，再准备 AI 检索。",
    tone: "default",
  };
}

export function PaperWorkspace({
  selectedPaper,
  isLoadingPaper,
  isLoadingContent,
  contentErrorMessage,
  paperPages,
  paperChunks,
  hasLibraryPapers,
  onUploadClick,
}: PaperWorkspaceProps) {
  const workspaceStatus = selectedPaper ? getWorkspaceStatusCopy(selectedPaper) : null;
  const showReadingContent = selectedPaper?.status === "ready";
  const abstractLikeChunk = paperChunks.find((chunk) => {
    const normalizedSection = chunk.section?.toLowerCase() || "";
    return normalizedSection.includes("abstract") || normalizedSection.includes("摘要");
  });
  const overviewPreview =
    abstractLikeChunk?.text || paperPages[0]?.text || paperChunks[0]?.text || null;
  const aiStatusLabel =
    selectedPaper?.embedding_status === "ready"
      ? "AI 就绪"
      : selectedPaper?.embedding_status === "embedding"
        ? "正在准备 AI 检索"
        : selectedPaper?.embedding_status === "failed"
          ? "AI 检索失败"
          : "AI 检索未准备";

  return (
    <section className="workspace-panel center-panel">
      <div className="workspace-section-heading sticky-section-heading">
        <div>
          <h2>{selectedPaper ? getPaperDisplayTitle(selectedPaper) : "未选择论文"}</h2>
        </div>
        <span className="chip">
          {isLoadingPaper
            ? "加载中"
            : selectedPaper
              ? formatPaperStatusLabel(selectedPaper.status)
              : "未选择"}
        </span>
      </div>

      {!selectedPaper ? (
        <div className="empty-state-card roomy-card onboarding-empty-state">
          <h3>上传或选择论文</h3>
          <p>上传 PDF 后，可查看论文概览、提问并生成论文地图。</p>
          <div className="empty-state-actions">
            <button type="button" className="primary-action" onClick={onUploadClick}>
              上传 PDF
            </button>
            <p className="empty-state-support">
              {hasLibraryPapers ? "或从左侧论文库选择一篇论文。" : "左侧论文库为空。"}
            </p>
          </div>
        </div>
      ) : (
        <div className="workspace-stack">
          <section className="surface-card paper-overview-card">
            <div className="paper-overview-header">
              <div>
                <h3>{getPaperDisplayTitle(selectedPaper)}</h3>
                <p className="paper-subtitle">{selectedPaper.original_filename}</p>
              </div>
              <PaperStatusBadge status={selectedPaper.status} />
            </div>

            <div className="paper-meta-grid">
              <div>
                <span>上传时间</span>
                <strong>{formatTimestamp(selectedPaper.created_at)}</strong>
              </div>
              <div>
                <span>文件大小</span>
                <strong>{formatFileSize(selectedPaper.file_size_bytes)}</strong>
              </div>
              <div>
                <span>当前状态</span>
                <strong>
                  {selectedPaper.status === "ready"
                    ? "解析完成"
                    : formatPaperStatusLabel(selectedPaper.status)}
                </strong>
              </div>
              <div>
                <span>AI 状态</span>
                <strong>{aiStatusLabel}</strong>
              </div>
              <div>
                <span>页面数</span>
                <strong>{selectedPaper.status === "ready" ? `${paperPages.length} 页` : "准备中"}</strong>
              </div>
              <div>
                <span>段落数</span>
                <strong>
                  {selectedPaper.status === "ready"
                    ? `${paperChunks.length} 段`
                    : "准备中"}
                </strong>
              </div>
            </div>

            {overviewPreview ? (
              <div className="paper-overview-preview">
                <h4>内容概览</h4>
                <p>{truncatePreview(overviewPreview, 560)}</p>
              </div>
            ) : null}
          </section>

          {workspaceStatus ? (
            <section className={`status-banner status-banner-${workspaceStatus.tone}`}>
              <div>
                <h3>{workspaceStatus.title}</h3>
                <p>{workspaceStatus.message}</p>
              </div>
            </section>
          ) : null}

          {contentErrorMessage ? (
            <section className="status-banner status-banner-error">
              <div>
                <h3>解析内容暂不可用</h3>
                <p>{contentErrorMessage}</p>
              </div>
            </section>
          ) : null}

          {showReadingContent ? (
            <div className="content-preview-stack">
              <PagesPreview
                pages={paperPages}
                isLoadingContent={isLoadingContent}
              />
              <ChunksPreview
                chunks={paperChunks}
                isLoadingContent={isLoadingContent}
              />
            </div>
          ) : null}
        </div>
      )}
    </section>
  );
}
