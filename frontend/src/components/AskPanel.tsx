import { CitationList } from "@/components/CitationList";
import { ErrorAlert } from "@/components/ErrorAlert";
import { EvidenceDetails } from "@/components/EvidenceDetails";
import {
  formatEvidenceSearchMode,
  formatPageRange,
  formatScore,
  truncatePreview,
} from "@/lib/format";
import type { QAAnswer, RetrievalMode } from "@/lib/types";

type AskPanelProps = {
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

export function AskPanel({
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
}: AskPanelProps) {
  return (
    <div className="assistant-tab-panel">
      <div className="assistant-intro">
        <h3>提问</h3>
      </div>

      <section className="surface-card ask-form-card">
        <label className="field">
          <span>问题</span>
          <textarea
            value={qaQuestion}
            onChange={(event) => onQuestionChange(event.target.value)}
            placeholder="输入你想问这篇论文的问题"
            rows={5}
          />
        </label>

        <div className="assistant-actions-row">
          <button
            type="button"
            className="primary-action"
            onClick={onSubmitQuestion}
            disabled={Boolean(askDisabledReason) || isAsking}
          >
            {isAsking ? "提问中..." : "提问"}
          </button>
          <p className="panel-note">仅基于当前论文回答。</p>
        </div>

        <details className="advanced-settings-card">
          <summary className="advanced-settings-summary">高级设置</summary>
          <div className="ask-controls">
            <label className="field">
              <span>检索方式</span>
              <select
                value={qaRetrievalMode}
                onChange={(event) =>
                  onRetrievalModeChange(event.target.value as RetrievalMode)
                }
              >
                <option value="hybrid">平衡</option>
                <option value="vector">语义</option>
                <option value="lexical">关键词</option>
              </select>
            </label>

            <label className="field field-compact">
              <span>检索段落数</span>
              <input
                type="number"
                min={1}
                max={10}
                value={qaTopK}
                onChange={(event) => onTopKChange(Number(event.target.value) || 1)}
              />
            </label>
          </div>
        </details>

        {askDisabledReason ? (
          <p className="form-hint secondary-note">{askDisabledReason}</p>
        ) : null}
      </section>

      <ErrorAlert message={qaErrorMessage} />

      {qaAnswer ? (
        <div className="assistant-results-stack">
          <section
            className={
              qaAnswer.unsupported
                ? "surface-card answer-card answer-card-warning"
                : "surface-card answer-card"
            }
          >
            <div className="answer-card-header">
              <div>
                <h3>
                  {qaAnswer.unsupported ? "证据不足" : "回答"}
                </h3>
              </div>
            </div>

            <div className="answer-query">
              <span>问题</span>
              <strong>{qaAnswer.query}</strong>
            </div>

            <p className="answer-body">{qaAnswer.answer}</p>

            <div className="answer-meta">
              <span>检索方式：{formatEvidenceSearchMode(qaAnswer.retrieval_mode)}</span>
              <span>检索段落：{qaAnswer.top_k}</span>
            </div>
          </section>

          <CitationList
            eyebrow="引用来源"
            title="引用来源"
            subtitle="来自当前论文"
            citations={qaAnswer.citations}
            emptyMessage="当前回答暂无引用来源。"
          />

          <EvidenceDetails
            eyebrow="证据详情"
            title="证据详情"
            subtitle="点击展开"
          >
            {qaAnswer.evidence_chunks.length > 0 ? (
              <div className="preview-list evidence-list">
                {qaAnswer.evidence_chunks.map((chunk) => (
                  <article
                    key={`${chunk.rank}-${chunk.page_start}-${chunk.page_end}`}
                    className="preview-entry"
                  >
                    <div className="preview-meta-line">
                      <strong>{formatPageRange(chunk.page_start, chunk.page_end)}</strong>
                      <span>排序 {chunk.rank}</span>
                    </div>
                    <div className="chunk-submeta technical-submeta">
                      {chunk.section ? <span>{chunk.section}</span> : null}
                      <span>段落 {chunk.chunk_index + 1}</span>
                      <span>证据分数 {formatScore(chunk.final_score)}</span>
                      {chunk.vector_score !== null ? (
                        <span>语义 {formatScore(chunk.vector_score)}</span>
                      ) : null}
                      {chunk.lexical_score !== null ? (
                        <span>关键词 {formatScore(chunk.lexical_score)}</span>
                      ) : null}
                    </div>
                    <p>{truncatePreview(chunk.text, 260)}</p>
                  </article>
                ))}
              </div>
            ) : (
              <div className="preview-empty">当前回答暂无证据详情。</div>
            )}
          </EvidenceDetails>
        </div>
      ) : (
        <p className="quiet-result-note">提交问题后，这里会显示回答与引用来源。</p>
      )}
    </div>
  );
}
