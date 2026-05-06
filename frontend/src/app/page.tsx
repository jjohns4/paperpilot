const workflow = [
  "Upload PDF",
  "Paper Map",
  "Grounded QA",
  "Notes",
  "Markdown Export",
];

const tabs = ["Paper Map", "Ask", "Read", "Notes"];

const states = [
  {
    name: "empty",
    detail: "No paper selected yet. Upload entry and library stay visible.",
  },
  {
    name: "uploading",
    detail: "The file is entering the workspace with progress and validation.",
  },
  {
    name: "parsing",
    detail: "The system is extracting structure, pages, and section signals.",
  },
  {
    name: "ready",
    detail: "Paper map, reading modes, and source-aware questioning are available.",
  },
  {
    name: "asking",
    detail: "An evidence-grounded answer is being prepared with citation slots.",
  },
  {
    name: "error",
    detail: "Failures must be visible to the user, not hidden in the console.",
  },
];

const libraryItems = [
  {
    title: "Attention Is All You Need",
    meta: "Placeholder paper card",
    status: "Ready shell",
  },
  {
    title: "Retrieval-Augmented Generation Survey",
    meta: "Placeholder paper card",
    status: "Parsing shell",
  },
  {
    title: "Vision Transformer Notes",
    meta: "Placeholder paper card",
    status: "Empty shell",
  },
];

export default function HomePage() {
  return (
    <main className="shell">
      <section className="hero">
        <div className="hero-copy">
          <p className="eyebrow">PaperPilot foundation shell</p>
          <h1>AI Reading Workspace for Academic PDFs</h1>
          <p className="lede">
            PaperPilot is a structured paper-reading workspace, not a generic
            chat product. The interface is shaped around evidence-grounded
            answers, visible citations, reusable notes, and Markdown export.
          </p>
        </div>
        <div className="hero-note">
          <p className="note-label">Reading promise</p>
          <ul>
            <li>Understand the paper before asking scattered questions.</li>
            <li>Keep source pages and citations visible in the workflow.</li>
            <li>Save notes that survive beyond a temporary chat thread.</li>
          </ul>
        </div>
      </section>

      <section className="flow-strip" aria-label="Product flow">
        <p className="section-kicker">Fixed product flow</p>
        <div className="flow-line">
          {workflow.map((step, index) => (
            <span key={step} className="flow-step">
              {step}
              {index < workflow.length - 1 ? <em>→</em> : null}
            </span>
          ))}
        </div>
      </section>

      <section className="overview-grid">
        <article className="panel upload-panel">
          <div className="panel-heading">
            <p className="section-kicker">Upload entry placeholder</p>
            <span className="status-chip">non-functional</span>
          </div>
          <h2>Drop a paper into the workspace</h2>
          <p>
            Future behavior lives here: file validation, upload progress,
            parsing status, and entry into the reading workspace.
          </p>
          <div className="upload-dropzone">
            <div>
              <strong>PDF input</strong>
              <p>Single-paper reading flow only.</p>
            </div>
            <button type="button">Choose PDF</button>
          </div>
        </article>

        <article className="panel library-panel">
          <div className="panel-heading">
            <p className="section-kicker">Paper library placeholder</p>
            <span className="status-chip muted">future persistence</span>
          </div>
          <h2>Library view should feel like a reading queue</h2>
          <div className="library-list">
            {libraryItems.map((item) => (
              <div key={item.title} className="library-card">
                <div>
                  <strong>{item.title}</strong>
                  <p>{item.meta}</p>
                </div>
                <span>{item.status}</span>
              </div>
            ))}
          </div>
        </article>
      </section>

      <section className="workspace-shell">
        <div className="workspace-header">
          <div>
            <p className="section-kicker">Reading workspace preview</p>
            <h2>Future complete product shape</h2>
          </div>
          <div className="workspace-badges">
            <span>Evidence-grounded</span>
            <span>Citation-aware</span>
            <span>Notes-first</span>
            <span>Export-ready</span>
          </div>
        </div>

        <div className="workspace-grid">
          <article className="panel viewer-panel">
            <div className="panel-heading">
              <p className="section-kicker">Left panel</p>
              <span className="status-chip">PDF viewer placeholder</span>
            </div>
            <div className="viewer-surface">
              <div className="viewer-toolbar">
                <span>Page 4 of 12</span>
                <span>Citation target area later</span>
              </div>
              <div className="viewer-page">
                <div className="page-ruler" />
                <div className="page-lines">
                  <span />
                  <span />
                  <span />
                  <span />
                  <span />
                  <span />
                </div>
              </div>
              <div className="viewer-footer">
                <strong>Purpose</strong>
                <p>
                  This area is for paper reading, page navigation, and citation
                  grounding, not for a standalone chatbot canvas.
                </p>
              </div>
            </div>
          </article>

          <article className="panel side-panel">
            <div className="panel-heading">
              <p className="section-kicker">Right panel</p>
              <span className="status-chip">workspace tabs placeholder</span>
            </div>

            <div className="tabs">
              {tabs.map((tab, index) => (
                <button
                  key={tab}
                  type="button"
                  className={index === 0 ? "tab active" : "tab"}
                >
                  {tab}
                </button>
              ))}
            </div>

            <div className="tab-surface">
              <div className="map-card">
                <p className="card-label">Paper Map</p>
                <h3>Structured understanding before free-form questioning</h3>
                <ul>
                  <li>Problem, method, experiment, and limitation anchors</li>
                  <li>Section-aware navigation hooks</li>
                  <li>Reading-mode entry points for skim and deep read</li>
                </ul>
              </div>

              <div className="ask-card">
                <p className="card-label">Ask</p>
                <blockquote>
                  “How does the method differ from prior attention models?”
                </blockquote>
                <div className="answer-shell">
                  <p>
                    Answer placeholder with visible citation chips and evidence
                    boundaries.
                  </p>
                  <div className="citation-row">
                    <span>[p.4 chunk-12]</span>
                    <span>[p.5 chunk-16]</span>
                  </div>
                </div>
              </div>

              <div className="read-notes-grid">
                <div className="mini-card">
                  <p className="card-label">Read</p>
                  <p>
                    Reading modes preview: quick skim, method deep read,
                    experiment analysis, interview explanation.
                  </p>
                </div>
                <div className="mini-card">
                  <p className="card-label">Notes</p>
                  <p>
                    Persistent note slots belong here, followed by Markdown
                    export, not buried inside chat transcripts.
                  </p>
                </div>
              </div>
            </div>
          </article>
        </div>
      </section>

      <section className="state-section">
        <div className="state-header">
          <div>
            <p className="section-kicker">Visible UI states</p>
            <h2>Operational states must be obvious</h2>
          </div>
          <p>
            These placeholders exist now so the frontend does not collapse into
            a generic box-and-chat demo later.
          </p>
        </div>
        <div className="state-grid">
          {states.map((state) => (
            <article key={state.name} className="state-card">
              <p className="state-name">{state.name}</p>
              <p>{state.detail}</p>
            </article>
          ))}
        </div>
      </section>
    </main>
  );
}
