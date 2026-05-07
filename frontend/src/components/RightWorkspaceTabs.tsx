type WorkspaceState = {
  name: string;
  active: boolean;
};

type RightWorkspaceTabsProps = {
  currentStates: WorkspaceState[];
};

export function RightWorkspaceTabs({
  currentStates,
}: RightWorkspaceTabsProps) {
  return (
    <aside className="workspace-panel right-rail">
      <div className="panel-heading">
        <div>
          <p className="section-kicker">Right panel</p>
          <h2>Workspace tabs</h2>
        </div>
        <span className="chip muted">future reading workflow modules</span>
      </div>

      <div className="tabs">
        {["Paper Map", "Ask", "Read", "Notes"].map((tab, index) => (
          <button
            key={tab}
            type="button"
            className={index === 0 ? "tab active" : "tab"}
          >
            {tab}
          </button>
        ))}
      </div>

      <div className="tab-stack">
        <div className="tab-card">
          <p className="section-kicker">Paper Map</p>
          <h3>Coming after content foundation</h3>
          <p>
            Parsing, pages, and chunks are live now. Paper Map generation comes
            after this content foundation is in place.
          </p>
        </div>

        <div className="tab-card">
          <p className="section-kicker">Ask</p>
          <h3>Citation-grounded QA comes later</h3>
          <p>
            This is not generic chat. The Ask tab will open only after retrieval
            and citation-required answer generation are added.
          </p>
        </div>

        <div className="tab-card">
          <p className="section-kicker">Read</p>
          <h3>Pages and chunks are now visible</h3>
          <p>
            The Read flow can already inspect parsed pages and page-aware chunks.
            Guided reading modes come after the current content preview slice.
          </p>
        </div>

        <div className="tab-card">
          <p className="section-kicker">Notes</p>
          <h3>Still part of the fixed loop</h3>
          <p>
            Persistent notes and Markdown export are intentionally deferred, not
            removed from the product scope.
          </p>
        </div>
      </div>

      <div className="state-grid">
        {currentStates.map((state) => (
          <div
            key={state.name}
            className={state.active ? "state-card active" : "state-card"}
          >
            <span>{state.name}</span>
          </div>
        ))}
      </div>
    </aside>
  );
}
