import { useState } from "react";

import { ErrorAlert } from "@/components/ErrorAlert";
import { formatScore, formatTimestamp, truncatePreview } from "@/lib/format";
import type {
  Paper,
  PaperMapResponse,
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

type PaperMapReadiness = {
  title: string;
  message: string;
  tone: "default" | "progress" | "ready" | "error";
  canGenerateEmbeddings: boolean;
  canGeneratePaperMap: boolean;
};

type RightWorkspaceTabsProps = {
  currentStates: WorkspaceState[];
  selectedPaper: Paper | null;
  paperMap: PaperMapResponse | null;
  isGeneratingPaperMap: boolean;
  paperMapErrorMessage: string | null;
  paperMapNotGenerated: boolean;
  paperMapDisabledReason: string | null;
  paperMapReadiness: PaperMapReadiness;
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
  onGeneratePaperMap: () => void;
  onSubmitQuestion: () => void;
};

type TabKey = "Paper Map" | "Ask" | "Read" | "Notes";

export function RightWorkspaceTabs({
  currentStates,
  selectedPaper,
  paperMap,
  isGeneratingPaperMap,
  paperMapErrorMessage,
  paperMapNotGenerated,
  paperMapDisabledReason,
  paperMapReadiness,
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
  onGeneratePaperMap,
  onSubmitQuestion,
}: RightWorkspaceTabsProps) {
  const [activeTab, setActiveTab] = useState<TabKey>("Ask");
  const paperMapReadinessClassName =
    paperMapReadiness.tone === "ready"
      ? "status-card status-ready-card ask-readiness-card"
      : paperMapReadiness.tone === "progress"
        ? "status-card status-parsing-card ask-readiness-card"
        : paperMapReadiness.tone === "error"
          ? "status-card status-failed-card ask-readiness-card"
          : "status-card ask-readiness-card";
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
  const showPaperMapDisabledHint = Boolean(
    paperMapDisabledReason &&
      (paperMapReadiness.tone === "ready" ||
        (selectedPaper?.status === "ready" &&
          selectedPaper.embedding_status === "ready")),
  );
  const paperMapStatusChip =
    !selectedPaper || selectedPaper.status !== "ready"
      ? null
      : selectedPaper.embedding_status === "ready"
        ? paperMap?.status === "generated"
          ? "Map ready"
          : paperMap?.status === "failed"
            ? "Map failed"
            : "AI ready"
        : selectedPaper.embedding_status === "embedding" || isStartingEmbeddings
          ? "Preparing AI"
          : "Parsed";
  const paperMapSections = paperMap
    ? [
        paperMap.one_sentence_summary,
        paperMap.research_problem,
        paperMap.contributions,
        paperMap.method_pipeline,
        paperMap.experiments,
        paperMap.limitations,
        paperMap.suggested_reading_path,
      ]
    : [];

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
          <div className="tab-card ask-tab-card">
            <p className="section-kicker">Paper Map</p>
            <h3>Bounded reading map</h3>
            <p>
              Paper Map is a structured reading view, not generic chat. It uses
              fixed retrieval tasks over the selected paper and returns sections,
              citations, and a retrieval trace from the backend only.
            </p>

            <div className="ask-signals">
              <span className="chip accent">Private beta</span>
              <span className="chip muted">Do not upload sensitive documents</span>
              <span className="chip">Paper Map uses cited paper evidence</span>
            </div>

            <div className={paperMapReadinessClassName}>
              <div className="ask-readiness-header">
                <div>
                  <strong>{paperMapReadiness.title}</strong>
                  <p>{paperMapReadiness.message}</p>
                </div>
                {paperMapStatusChip ? (
                  <span className="chip">{paperMapStatusChip}</span>
                ) : null}
              </div>

              {paperMapReadiness.canGenerateEmbeddings ||
              paperMapReadiness.canGeneratePaperMap ? (
                <div className="ask-readiness-actions">
                  {paperMapReadiness.canGenerateEmbeddings ? (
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
                  ) : null}
                  {paperMapReadiness.canGeneratePaperMap ? (
                    <button
                      type="button"
                      className="primary-action"
                      onClick={onGeneratePaperMap}
                      disabled={Boolean(paperMapDisabledReason) || isGeneratingPaperMap}
                    >
                      {isGeneratingPaperMap
                        ? "Generating Paper Map..."
                        : paperMap?.status === "failed"
                          ? "Retry Paper Map"
                          : paperMap?.status === "generated"
                            ? "Regenerate Paper Map"
                            : "Generate Paper Map"}
                    </button>
                  ) : null}
                </div>
              ) : null}
            </div>

            <ErrorAlert message={paperMapErrorMessage} />

            {showPaperMapDisabledHint ? (
              <p className="form-hint">{paperMapDisabledReason}</p>
            ) : null}

            {paperMap ? (
              <div className="paper-map-results">
                <div
                  className={
                    paperMap.status === "generated"
                      ? "status-card status-ready-card compact-status answer-card"
                      : "status-card status-failed-card compact-status answer-card"
                  }
                >
                  <div className="answer-card-header">
                    <div>
                      <p className="section-kicker">Paper Map status</p>
                      <strong>
                        {paperMap.status === "generated"
                          ? "Structured Paper Map ready"
                          : "Paper Map generation failed"}
                      </strong>
                    </div>
                    <span className="chip muted">{paperMap.status}</span>
                  </div>
                  <p className="answer-body">
                    {paperMap.status === "generated"
                      ? "This stored Paper Map was generated from fixed retrieval tasks over the selected paper."
                      : "The stored Paper Map is marked failed. You can retry generation after reviewing readiness and citations."}
                  </p>
                  <div className="answer-meta">
                    <span>Paper: {selectedPaper?.original_filename ?? "Selected paper"}</span>
                    <span>
                      Generated:{" "}
                      {paperMap.generated_at
                        ? formatTimestamp(paperMap.generated_at)
                        : "not recorded"}
                    </span>
                    <span>{paperMap.citations.length} citations</span>
                  </div>
                </div>

                <div className="paper-map-section-grid">
                  {paperMapSections.map((section) => (
                    <article key={section.title} className="preview-card">
                      <div className="preview-card-header">
                        <div>
                          <p className="section-kicker">Section</p>
                          <h3>{section.title}</h3>
                        </div>
                        {section.citation_ids.length > 0 ? (
                          <div className="citation-chip-row">
                            {section.citation_ids.map((citationId) => (
                              <span key={citationId} className="chip muted">
                                {citationId}
                              </span>
                            ))}
                          </div>
                        ) : (
                          <span className="chip muted">evidence limited</span>
                        )}
                      </div>
                      <p className="paper-map-summary">{section.summary}</p>

                      {section.items.length > 0 ? (
                        <div className="preview-list paper-map-items-list">
                          {section.items.map((item, index) => (
                            <article
                              key={`${section.title}-${index}`}
                              className="preview-entry"
                            >
                              <div className="paper-map-item-header">
                                <strong>Evidence-backed point</strong>
                                {item.citation_ids.length > 0 ? (
                                  <div className="citation-chip-row">
                                    {item.citation_ids.map((citationId) => (
                                      <span key={citationId} className="chip muted">
                                        {citationId}
                                      </span>
                                    ))}
                                  </div>
                                ) : null}
                              </div>
                              <p>{item.text}</p>
                            </article>
                          ))}
                        </div>
                      ) : (
                        <div className="preview-empty">
                          No additional structured items were returned for this section.
                        </div>
                      )}
                    </article>
                  ))}
                </div>

                <div className="preview-card">
                  <div className="preview-card-header">
                    <div>
                      <p className="section-kicker">Key terms</p>
                      <h3>{paperMap.key_terms.length} extracted terms</h3>
                    </div>
                    <span className="chip muted">backend Paper Map output</span>
                  </div>

                  {paperMap.key_terms.length > 0 ? (
                    <div className="preview-list paper-map-items-list">
                      {paperMap.key_terms.map((term, index) => (
                        <article key={`${term.text}-${index}`} className="preview-entry">
                          <div className="paper-map-item-header">
                            <strong>{term.text}</strong>
                            {term.citation_ids.length > 0 ? (
                              <div className="citation-chip-row">
                                {term.citation_ids.map((citationId) => (
                                  <span key={citationId} className="chip muted">
                                    {citationId}
                                  </span>
                                ))}
                              </div>
                            ) : null}
                          </div>
                        </article>
                      ))}
                    </div>
                  ) : (
                    <div className="preview-empty">
                      No key terms were returned for this Paper Map.
                    </div>
                  )}
                </div>

                <div className="preview-card">
                  <div className="preview-card-header">
                    <div>
                      <p className="section-kicker">Citations</p>
                      <h3>{paperMap.citations.length} evidence citations</h3>
                    </div>
                    <span className="chip muted">selected evidence only</span>
                  </div>

                  {paperMap.citations.length > 0 ? (
                    <div className="preview-list citation-list">
                      {paperMap.citations.map((citation) => (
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
                      No citation metadata is available for this Paper Map result.
                    </div>
                  )}
                </div>

                <details className="preview-card evidence-details">
                  <summary className="evidence-summary">
                    <div>
                      <p className="section-kicker">Retrieval trace</p>
                      <h3>{paperMap.retrieval_trace.length} trace items</h3>
                    </div>
                    <span className="chip muted">secondary transparency detail</span>
                  </summary>

                  {paperMap.retrieval_trace.length > 0 ? (
                    <div className="preview-list evidence-list">
                      {paperMap.retrieval_trace.map((traceItem) => (
                        <article
                          key={`${traceItem.task_name}-${traceItem.chunk_id}-${traceItem.rank}`}
                          className="preview-entry"
                        >
                          <div className="preview-meta-line">
                            <strong>{traceItem.task_name}</strong>
                            <span>
                              pages {traceItem.page_start}-{traceItem.page_end}
                            </span>
                          </div>
                          <div className="chunk-submeta">
                            <span>chunk #{traceItem.chunk_index}</span>
                            <span>rank {traceItem.rank}</span>
                            {traceItem.citation_id ? (
                              <span>{traceItem.citation_id}</span>
                            ) : null}
                            {traceItem.section ? (
                              <span>section: {traceItem.section}</span>
                            ) : null}
                            <span>final: {formatScore(traceItem.final_score)}</span>
                            {traceItem.vector_score !== null ? (
                              <span>vector: {formatScore(traceItem.vector_score)}</span>
                            ) : null}
                            {traceItem.lexical_score !== null ? (
                              <span>lexical: {formatScore(traceItem.lexical_score)}</span>
                            ) : null}
                            <span>
                              {traceItem.selected_for_map
                                ? "selected for map"
                                : "not selected"}
                            </span>
                          </div>
                          <p>{traceItem.query}</p>
                        </article>
                      ))}
                    </div>
                  ) : (
                    <div className="preview-empty">
                      No retrieval trace is available for this Paper Map.
                    </div>
                  )}
                </details>
              </div>
            ) : paperMapNotGenerated ? (
              <div className="empty-card ask-empty-card">
                <strong>No Paper Map generated yet.</strong>
                <p>
                  AI search is ready. Generate Paper Map to build the bounded
                  reading view with structured sections, citations, and retrieval
                  trace.
                </p>
              </div>
            ) : (
              <div className="empty-card ask-empty-card">
                <strong>Paper Map appears here</strong>
                <p>
                  Current stage supports protected upload, parsing,
                  pages/chunks preview, grounding-aware Ask, and the real Paper
                  Map tab. Generate or load a map from the backend to read the
                  structured paper view.
                </p>
              </div>
            )}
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
