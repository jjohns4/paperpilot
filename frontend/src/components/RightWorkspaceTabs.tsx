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

type AskReadiness = {
  title: string;
  message: string;
  tone: "default" | "progress" | "ready" | "error";
  canGenerateEmbeddings: boolean;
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
  askReadiness: AskReadiness;
  isStartingEmbeddings: boolean;
  onQuestionChange: (value: string) => void;
  onRetrievalModeChange: (value: RetrievalMode) => void;
  onTopKChange: (value: number) => void;
  onGenerateEmbeddings: () => void;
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
  askReadiness,
  isStartingEmbeddings,
  onQuestionChange,
  onRetrievalModeChange,
  onTopKChange,
  onGenerateEmbeddings,
  onSubmitQuestion,
}: RightWorkspaceTabsProps) {
  const [activeTab, setActiveTab] = useState<TabKey>("Ask");
  const askReadinessClassName =
    askReadiness.tone === "ready"
      ? "status-card status-ready-card ask-readiness-card"
      : askReadiness.tone === "progress"
        ? "status-card status-parsing-card ask-readiness-card"
        : askReadiness.tone === "error"
          ? "status-card status-failed-card ask-readiness-card"
          : "status-card ask-readiness-card";
  const askStatusChip =
    !selectedPaper || selectedPaper.status !== "ready"
      ? null
      : selectedPaper.embedding_status === "ready"
        ? "AI ready"
        : selectedPaper.embedding_status === "embedding" || isStartingEmbeddings
          ? "Preparing AI"
          : selectedPaper.embedding_status === "failed"
            ? "Embedding failed"
            : "Parsed";
  const showAskDisabledHint = Boolean(
    askDisabledReason &&
      (askReadiness.tone === "ready" ||
        (selectedPaper?.status === "ready" &&
          selectedPaper.embedding_status === "ready")),
  );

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
              <span className="chip">Protected upload, parsing, embeddings, Ask</span>
            </div>

            <div className={askReadinessClassName}>
              <div className="ask-readiness-header">
                <div>
                  <strong>{askReadiness.title}</strong>
                  <p>{askReadiness.message}</p>
                </div>
                {askStatusChip ? <span className="chip">{askStatusChip}</span> : null}
              </div>

              {askReadiness.canGenerateEmbeddings ? (
                <div className="ask-readiness-actions">
                  <button
                    type="button"
                    className="secondary-action"
                    onClick={onGenerateEmbeddings}
                    disabled={isStartingEmbeddings}
                  >
                    {selectedPaper?.embedding_status === "failed"
                      ? "Retry embeddings"
                      : "Generate embeddings"}
                  </button>
                </div>
              ) : null}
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

              {showAskDisabledHint ? (
                <p className="form-hint">{askDisabledReason}</p>
              ) : null}
            </div>

            <ErrorAlert message={qaErrorMessage} />

            {qaAnswer ? (
              <div className="ask-results">
                <div
                  className={
                    qaAnswer.unsupported
                      ? "status-card status-failed-card compact-status answer-card"
                      : "status-card status-ready-card compact-status answer-card"
                  }
                >
                  <div className="answer-card-header">
                    <div>
                      <p className="section-kicker">Answer</p>
                      <strong>
                        {qaAnswer.unsupported
                          ? "Evidence insufficient"
                          : "Grounded answer"}
                      </strong>
                    </div>
                    <span className="chip muted">
                      {qaAnswer.unsupported ? "unsupported" : "citation-grounded"}
                    </span>
                  </div>
                  <div className="answer-query">
                    <span>Submitted query</span>
                    <strong>{qaAnswer.query}</strong>
                  </div>
                  <p className="answer-body">{qaAnswer.answer}</p>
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

                <details className="preview-card evidence-details">
                  <summary className="evidence-summary">
                    <div>
                      <p className="section-kicker">Evidence chunks</p>
                      <h3>{qaAnswer.evidence_chunks.length} retrieved chunks</h3>
                    </div>
                    <span className="chip muted">secondary retrieval detail</span>
                  </summary>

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
                </details>
              </div>
            ) : (
              <div className="empty-card ask-empty-card">
                <strong>No QA answer yet</strong>
                <p>
                  Ask becomes usable after parsing and AI search preparation are
                  ready. Current stage supports protected upload, parsing,
                  embeddings, pages/chunks preview, and citation-grounded QA only.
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
