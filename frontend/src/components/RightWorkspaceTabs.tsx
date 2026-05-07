import { useState } from "react";

import { ErrorAlert } from "@/components/ErrorAlert";
import { formatScore, truncatePreview } from "@/lib/format";
import type {
  Paper,
  QAAnswer,
  RetrievalMode,
} from "@/lib/types";

type WorkspaceState = {
  name: string;
  active: boolean;
};

type RightWorkspaceTabsProps = {
  currentStates: WorkspaceState[];
  selectedPaper: Paper | null;
  qaQuestion: string;
  qaRetrievalMode: RetrievalMode;
  qaTopK: number;
  isAsking: boolean;
  qaAnswer: QAAnswer | null;
  qaErrorMessage: string | null;
  askDisabledReason: string | null;
  onQuestionChange: (value: string) => void;
  onRetrievalModeChange: (value: RetrievalMode) => void;
  onTopKChange: (value: number) => void;
  onSubmitQuestion: () => void;
};

type TabKey = "Paper Map" | "Ask" | "Read" | "Notes";

export function RightWorkspaceTabs({
  currentStates,
  selectedPaper,
  qaQuestion,
  qaRetrievalMode,
  qaTopK,
  isAsking,
  qaAnswer,
  qaErrorMessage,
  askDisabledReason,
  onQuestionChange,
  onRetrievalModeChange,
  onTopKChange,
  onSubmitQuestion,
}: RightWorkspaceTabsProps) {
  const [activeTab, setActiveTab] = useState<TabKey>("Ask");

  return (
    <aside className="workspace-panel right-rail">
      <div className="panel-heading">
        <div>
          <p className="section-kicker">Right panel</p>
          <h2>Workspace tabs</h2>
        </div>
        <span className="chip muted">citation-grounded ask workflow</span>
      </div>

      <div className="tabs">
        {(["Paper Map", "Ask", "Read", "Notes"] as TabKey[]).map((tab) => (
          <button
            key={tab}
            type="button"
            className={activeTab === tab ? "tab active" : "tab"}
            onClick={() => setActiveTab(tab)}
          >
            {tab}
          </button>
        ))}
      </div>

      <div className="tab-stack">
        {activeTab === "Paper Map" ? (
          <div className="tab-card">
            <p className="section-kicker">Paper Map</p>
            <h3>Coming after grounded QA foundation</h3>
            <p>
              Parsing, embeddings, retrieval, and grounded QA are now the
              active backend path. Paper Map generation still comes after this
              evidence-first reading foundation.
            </p>
          </div>
        ) : null}

        {activeTab === "Ask" ? (
          <div className="tab-card ask-tab-card">
            <p className="section-kicker">Ask</p>
            <h3>Citation-grounded QA</h3>
            <p>
              This is not generic chat. Ask runs against the real backend QA
              endpoint and returns answer text, citations, and retrieved
              evidence only from the selected paper.
            </p>

            <div className="ask-signals">
              <span className="chip accent">Private beta</span>
              <span className="chip muted">Do not upload sensitive documents</span>
              <span className="chip">Parsed + embedded paper required</span>
            </div>

            <div className="ask-form">
              <label className="field">
                <span>Question</span>
                <textarea
                  value={qaQuestion}
                  onChange={(event) => onQuestionChange(event.target.value)}
                  placeholder="Ask about the selected paper using citation-grounded QA."
                  rows={4}
                />
              </label>

              <div className="ask-controls">
                <label className="field">
                  <span>Retrieval mode</span>
                  <select
                    value={qaRetrievalMode}
                    onChange={(event) =>
                      onRetrievalModeChange(event.target.value as RetrievalMode)
                    }
                  >
                    <option value="hybrid">hybrid</option>
                    <option value="vector">vector</option>
                    <option value="lexical">lexical</option>
                  </select>
                </label>

                <label className="field">
                  <span>Top K</span>
                  <input
                    type="number"
                    min={1}
                    max={10}
                    value={qaTopK}
                    onChange={(event) =>
                      onTopKChange(Number(event.target.value) || 1)
                    }
                  />
                </label>
              </div>

              <button
                type="button"
                className="primary-action"
                onClick={onSubmitQuestion}
                disabled={Boolean(askDisabledReason) || isAsking}
              >
                {isAsking ? "Asking..." : "Ask paper"}
              </button>

              {askDisabledReason ? (
                <div className="status-card status-parsing-card compact-status">
                  <strong>Ask unavailable</strong>
                  <p>{askDisabledReason}</p>
                </div>
              ) : null}
            </div>

            <ErrorAlert message={qaErrorMessage} />

            {qaAnswer ? (
              <div className="ask-results">
                <div
                  className={
                    qaAnswer.unsupported
                      ? "status-card status-failed-card compact-status"
                      : "status-card status-ready-card compact-status"
                  }
                >
                  <strong>
                    {qaAnswer.unsupported
                      ? "Evidence insufficient"
                      : "Grounded answer"}
                  </strong>
                  <p>{qaAnswer.answer}</p>
                  <div className="answer-meta">
                    <span>Mode: {qaAnswer.retrieval_mode}</span>
                    <span>Top K: {qaAnswer.top_k}</span>
                    <span>Paper: {selectedPaper?.original_filename ?? "Selected paper"}</span>
                  </div>
                </div>

                <div className="preview-card">
                  <div className="preview-card-header">
                    <div>
                      <p className="section-kicker">Citations</p>
                      <h3>{qaAnswer.citations.length} backend citations</h3>
                    </div>
                    <span className="chip muted">from /qa/ask only</span>
                  </div>

                  {qaAnswer.citations.length > 0 ? (
                    <div className="preview-list citation-list">
                      {qaAnswer.citations.map((citation) => (
                        <article key={citation.citation_id} className="preview-entry">
                          <div className="preview-meta-line">
                            <strong>{citation.citation_id}</strong>
                            <span>
                              pages {citation.page_start}-{citation.page_end}
                            </span>
                          </div>
                          <div className="chunk-submeta">
                            <span>chunk #{citation.chunk_index}</span>
                            {citation.section ? (
                              <span>section: {citation.section}</span>
                            ) : null}
                          </div>
                          <p>{truncatePreview(citation.quote_preview, 220)}</p>
                        </article>
                      ))}
                    </div>
                  ) : (
                    <div className="preview-empty">
                      No citations were returned. Unsupported answers remain
                      clearly marked instead of inventing sources.
                    </div>
                  )}
                </div>

                <div className="preview-card">
                  <div className="preview-card-header">
                    <div>
                      <p className="section-kicker">Evidence chunks</p>
                      <h3>{qaAnswer.evidence_chunks.length} retrieved chunks</h3>
                    </div>
                    <span className="chip muted">secondary retrieval detail</span>
                  </div>

                  {qaAnswer.evidence_chunks.length > 0 ? (
                    <div className="preview-list evidence-list">
                      {qaAnswer.evidence_chunks.map((chunk) => (
                        <article key={chunk.chunk_id} className="preview-entry">
                          <div className="preview-meta-line">
                            <strong>Rank {chunk.rank}</strong>
                            <span>
                              pages {chunk.page_start}-{chunk.page_end}
                            </span>
                          </div>
                          <div className="chunk-submeta">
                            <span>chunk #{chunk.chunk_index}</span>
                            {chunk.section ? (
                              <span>section: {chunk.section}</span>
                            ) : null}
                            <span>final: {formatScore(chunk.final_score)}</span>
                            {chunk.vector_score !== null ? (
                              <span>vector: {formatScore(chunk.vector_score)}</span>
                            ) : null}
                            {chunk.lexical_score !== null ? (
                              <span>lexical: {formatScore(chunk.lexical_score)}</span>
                            ) : null}
                          </div>
                          <p>{truncatePreview(chunk.text, 260)}</p>
                        </article>
                      ))}
                    </div>
                  ) : (
                    <div className="preview-empty">
                      No evidence chunks were returned for this answer.
                    </div>
                  )}
                </div>
              </div>
            ) : (
              <div className="empty-card ask-empty-card">
                <strong>No QA answer yet</strong>
                <p>
                  Ask opens after parsing and embeddings are ready. Current
                  stage supports protected upload, parsing, pages/chunks
                  preview, and citation-grounded QA only.
                </p>
              </div>
            )}
          </div>
        ) : null}

        {activeTab === "Read" ? (
          <div className="tab-card">
            <p className="section-kicker">Read</p>
            <h3>Pages and chunks remain the reading substrate</h3>
            <p>
              The center panel still shows parsed pages and page-aware chunks.
              Ask now depends on this evidence foundation, and richer guided
              reading modes still come later.
            </p>
          </div>
        ) : null}

        {activeTab === "Notes" ? (
          <div className="tab-card">
            <p className="section-kicker">Notes</p>
            <h3>Still part of the fixed product loop</h3>
            <p>
              Persistent notes and Markdown export remain in scope for Complete
              Beta. They are intentionally deferred, not removed.
            </p>
          </div>
        ) : null}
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
