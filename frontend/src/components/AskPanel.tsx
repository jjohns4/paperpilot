import { CitationList } from "@/components/CitationList";
import { ErrorAlert } from "@/components/ErrorAlert";
import { EvidenceDetails } from "@/components/EvidenceDetails";
import { formatPageRange, truncatePreview } from "@/lib/format";
import type { QAAnswer } from "@/lib/types";

type AskPanelProps = {
  qaQuestion: string;
  isAsking: boolean;
  qaAnswer: QAAnswer | null;
  qaErrorMessage: string | null;
  askDisabledReason: string | null;
  onQuestionChange: (value: string) => void;
  onSubmitQuestion: () => void;
};

export function AskPanel({
  qaQuestion,
  isAsking,
  qaAnswer,
  qaErrorMessage,
  askDisabledReason,
  onQuestionChange,
  onSubmitQuestion,
}: AskPanelProps) {
  return (
    <div className="assistant-tab-panel">
      <div className="assistant-intro">
        <h3>向这篇论文提问</h3>
      </div>

      <section className="surface-card ask-form-card">
        <label className="field">
          <span>问题</span>
          <textarea
            value={qaQuestion}
            onChange={(event) => onQuestionChange(event.target.value)}
            placeholder={"例如：这篇论文主要解决什么问题？\n例如：方法流程是什么？"}
            rows={4}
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
          <p className="panel-note">仅基于当前论文内容回答。</p>
        </div>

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
          </section>

          <CitationList
            title="引用来源"
            citations={qaAnswer.citations}
            emptyMessage="当前回答暂无引用来源。"
          />

          <EvidenceDetails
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
                      {chunk.section ? <span>{chunk.section}</span> : null}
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
