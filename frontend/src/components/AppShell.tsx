import type { ReactNode } from "react";

import { ErrorAlert } from "@/components/ErrorAlert";

type AppShellProps = {
  onChangeToken: () => void;
  selectedPaperTitle: string | null;
  workspaceStatus: string;
  showRightSidebar?: boolean;
  errorMessage: string | null;
  successMessage: string | null;
  leftSidebar: ReactNode;
  centerPanel: ReactNode;
  rightSidebar: ReactNode;
};

export function AppShell({
  onChangeToken,
  selectedPaperTitle,
  workspaceStatus,
  showRightSidebar = true,
  errorMessage,
  successMessage,
  leftSidebar,
  centerPanel,
  rightSidebar,
}: AppShellProps) {
  return (
    <main className="workspace-page">
      <header className="topbar">
        <div className="topbar-brand">
          <h1>PaperPilot</h1>
          <p className="topbar-subtitle">论文阅读工作台</p>
        </div>

        <div className="topbar-context">
          <p className="topbar-context-label">当前论文</p>
          <p className="topbar-paper-title">{selectedPaperTitle ?? "未选择论文"}</p>
        </div>

        <div className="topbar-actions">
          {workspaceStatus ? (
            <span className="workspace-status-indicator">
              <span className="status-dot" aria-hidden="true" />
              {workspaceStatus}
            </span>
          ) : null}
          <button type="button" className="token-action" onClick={onChangeToken}>
            切换访问令牌
          </button>
        </div>
      </header>

      <ErrorAlert message={errorMessage} />
      <ErrorAlert message={successMessage} variant="success" />

      <section className={showRightSidebar ? "workspace-grid" : "workspace-grid no-right-rail"}>
        {leftSidebar}
        {centerPanel}
        {showRightSidebar ? rightSidebar : null}
      </section>
    </main>
  );
}
