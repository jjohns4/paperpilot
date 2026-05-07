import type { ReactNode } from "react";

import { ErrorAlert } from "@/components/ErrorAlert";

type AppShellProps = {
  onChangeToken: () => void;
  errorMessage: string | null;
  successMessage: string | null;
  leftSidebar: ReactNode;
  centerPanel: ReactNode;
  rightSidebar: ReactNode;
};

export function AppShell({
  onChangeToken,
  errorMessage,
  successMessage,
  leftSidebar,
  centerPanel,
  rightSidebar,
}: AppShellProps) {
  return (
    <main className="workspace-page">
      <header className="topbar">
        <div>
          <p className="eyebrow">PaperPilot Stage 4B</p>
          <h1>AI Reading Workspace for Academic PDFs</h1>
        </div>
        <div className="topbar-actions">
          <span className="chip accent">Private beta token saved locally</span>
          <button type="button" className="token-action" onClick={onChangeToken}>
            Change token
          </button>
        </div>
      </header>

      <section className="beta-notice">
        <div>
          <strong>Private beta notice</strong>
          <p>
            This stage supports protected upload, parsing, UI-triggered AI
            search preparation, pages and chunks preview, citation-grounded
            QA in the Ask tab, and a real Paper Map tab backed by the backend
            bounded reading workflow. It is still a private beta access gate,
            not full authentication.
          </p>
        </div>
        <div>
          <strong>Document caution</strong>
          <p>
            Do not upload sensitive documents. Private beta storage and access
            remain intentionally simple, and notes plus export still come later.
          </p>
        </div>
      </section>

      <ErrorAlert message={errorMessage} />
      <ErrorAlert message={successMessage} variant="success" />

      <section className="flow-strip" aria-label="Product flow">
        <p className="section-kicker">Fixed product flow</p>
        <div className="flow-line">
          <span className="flow-step">Upload PDF</span>
          <span className="flow-step">Paper Map</span>
          <span className="flow-step">Grounded QA</span>
          <span className="flow-step">Notes</span>
          <span className="flow-step">Markdown Export</span>
        </div>
      </section>

      <section className="workspace-grid">
        {leftSidebar}
        {centerPanel}
        {rightSidebar}
      </section>
    </main>
  );
}
