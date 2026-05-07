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
          <p className="eyebrow">PaperPilot Stage 2C</p>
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
            This stage supports protected upload, background parsing, page
            preview, and chunk preview. It is not full authentication, and it
            does not implement citation-grounded QA yet.
          </p>
        </div>
        <div>
          <strong>Document caution</strong>
          <p>
            Do not upload sensitive documents. Private beta storage and access
            remain intentionally simple at this stage.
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
