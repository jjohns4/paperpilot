import type { RefObject } from "react";

import { PaperList } from "@/components/PaperList";
import { UploadPanel } from "@/components/UploadPanel";
import type { Paper, PaperStatus } from "@/lib/types";

type LibrarySidebarProps = {
  fileInputRef: RefObject<HTMLInputElement | null>;
  isUploading: boolean;
  selectedPaperStatus: PaperStatus | null;
  onFileChange: (event: React.ChangeEvent<HTMLInputElement>) => void;
  isLoadingLibrary: boolean;
  isRefreshingLibrary: boolean;
  papers: Paper[];
  selectedPaperId: string | null;
  deletingPaperId: string | null;
  onSelectPaper: (paperId: string) => void;
  onDeletePaper: (paperId: string) => void;
  onRefreshLibrary: () => void;
};

export function LibrarySidebar({
  fileInputRef,
  isUploading,
  selectedPaperStatus,
  onFileChange,
  isLoadingLibrary,
  isRefreshingLibrary,
  papers,
  selectedPaperId,
  deletingPaperId,
  onSelectPaper,
  onDeletePaper,
  onRefreshLibrary,
}: LibrarySidebarProps) {
  return (
    <aside className="workspace-panel left-rail">
      <div className="sidebar-header">
        <h2>我的论文</h2>
        <button
          type="button"
          className="secondary-action compact"
          onClick={onRefreshLibrary}
          disabled={isLoadingLibrary}
        >
          {isRefreshingLibrary ? "刷新中..." : "刷新"}
        </button>
      </div>

      <UploadPanel
        fileInputRef={fileInputRef}
        isUploading={isUploading}
        selectedPaperStatus={selectedPaperStatus}
        onFileChange={onFileChange}
      />

      <div className="panel-heading library-heading">
        <h2>论文库</h2>
        <span className="chip muted">
          {isLoadingLibrary ? "加载中" : `${papers.length} 篇`}
        </span>
      </div>

      {isLoadingLibrary ? (
        <p className="sidebar-empty-note">正在加载论文列表...</p>
      ) : null}

      {!isLoadingLibrary && papers.length === 0 ? (
        <p className="sidebar-empty-note">暂无论文，先上传一篇 PDF。</p>
      ) : null}

      <PaperList
        papers={papers}
        selectedPaperId={selectedPaperId}
        deletingPaperId={deletingPaperId}
        onSelectPaper={onSelectPaper}
        onDeletePaper={onDeletePaper}
      />
    </aside>
  );
}
