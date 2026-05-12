"use client";

import { CitationList } from "@/components/CitationList";
import { ErrorAlert } from "@/components/ErrorAlert";
import { EvidenceDetails } from "@/components/EvidenceDetails";
import { formatTimestamp } from "@/lib/format";
import type { QAInteraction } from "@/lib/types";

type AskPanelProps = {
  paperTitle: string;
  paperStatusLabel: string;
  qaQuestion: string;
  isAsking: boolean;
  qaHistory: QAInteraction[];
  pendingQaQuestion: string | null;
  isLoadingQaHistory: boolean;
  isClearingQaHistory: boolean;
  qaErrorMessage: string | null;
  askDisabledReason: string | null;
  onQuestionChange: (value: string) => void;
  onSubmitQuestion: () => void;
  onClearHistory: () => void;
  onSelectCitation: (citation: QAInteraction["citations"][number]) => void;
  onAddToNote: (interaction: QAInteraction) => void;
};

function getInteractionTitle(interaction: QAInteraction): string {
  if (interaction.status === "failed") {
    return "提问失败";
  }
  if (interaction.status === "unsupported") {
    return interaction.error_code === "citation_validation_failed"
      ? "引用校验失败"
      : "证据不足";
  }
  return "回答";
}

function getInteractionBody(interaction: QAInteraction): string {
  if (interaction.status === "failed") {
    return interaction.error_message || "本次提问未完成，请稍后重试。";
  }
  return interaction.answer;
}

function PendingQuestionCard({ question }: { question: string }) {
  return (
    <section className="surface-card answer-card answer-card-pending">
      <div className="answer-card-header">
        <div>
          <h3>提问中</h3>
        </div>
        <span className="panel-note">正在查找依据并生成回答...</span>
      </div>

      <div className="answer-query">
        <span>问题</span>
        <strong>{question}</strong>
      </div>
    </section>
  );
}

function AskHistoryCard({
  interaction,
  onSelectCitation,
  onAddToNote,
}: {
  interaction: QAInteraction;
  onSelectCitation: (citation: QAInteraction["citations"][number]) => void;
  onAddToNote: (interaction: QAInteraction) => void;
}) {
  return (
    <section
      className={
        interaction.status === "answered"
          ? "surface-card answer-card"
          : "surface-card answer-card answer-card-warning"
      }
    >
      <div className="answer-card-header">
        <div>
          <h3>{getInteractionTitle(interaction)}</h3>
        </div>
        <span className="panel-note">{formatTimestamp(interaction.created_at)}</span>
      </div>

      <div className="answer-query">
        <span>问题</span>
        <strong>{interaction.question}</strong>
      </div>

      <p className="answer-body">{getInteractionBody(interaction)}</p>

      {interaction.status !== "failed" ? (
        <>
          <CitationList
            title="引用来源"
            citations={interaction.citations}
            emptyMessage="当前回答暂无引用来源。"
            onCitationClick={onSelectCitation}
          />

          <EvidenceDetails title="证据详情" subtitle="点击展开证据原文摘录">
            {interaction.evidence.length > 0 ? (
              <div className="preview-list evidence-list">
                {interaction.evidence.map((evidence, index) => (
                  <article
                    key={`${interaction.id}-${evidence.citation_id ?? index}`}
                    className="preview-entry"
                  >
                    <div className="preview-meta-line">
                      <strong>
                        {evidence.citation_id ? `来源 ${evidence.citation_id}` : "证据片段"}
                      </strong>
                      <span>{evidence.page_label}</span>
                    </div>
                    {evidence.section ? (
                      <div className="source-label-row">
                        <span className="chip muted">{evidence.section}</span>
                      </div>
                    ) : null}
                    <p>{evidence.text}</p>
                  </article>
                ))}
              </div>
            ) : (
              <div className="preview-empty">当前回答暂无证据详情。</div>
            )}
          </EvidenceDetails>

          <div className="add-to-note-row">
            <button
              type="button"
              className="secondary-action compact"
              onClick={() => onAddToNote(interaction)}
            >
              加入笔记
            </button>
          </div>
        </>
      ) : null}
    </section>
  );
}

export function AskPanel({
  paperTitle,
  paperStatusLabel,
  qaQuestion,
  isAsking,
  qaHistory,
  pendingQaQuestion,
  isLoadingQaHistory,
  isClearingQaHistory,
  qaErrorMessage,
  askDisabledReason,
  onQuestionChange,
  onSubmitQuestion,
  onClearHistory,
  onSelectCitation,
  onAddToNote,
}: AskPanelProps) {
  const hasHistory = qaHistory.length > 0;

  function handleClearHistoryRequest() {
    const confirmed = window.confirm("确定清空当前论文的问答记录吗？");
    if (!confirmed) {
      return;
    }

    onClearHistory();
  }

  return (
    <div className="assistant-tab-panel assistant-shell">
      <header className="assistant-header">
        <div className="assistant-header-copy">
          <h3>向这篇论文提问</h3>
          <p>{paperTitle}</p>
        </div>

        <div className="assistant-header-actions">
          <span className="chip muted">{paperStatusLabel}</span>
          <details className="assistant-more-menu">
            <summary className="secondary-action compact">更多</summary>
            <div className="assistant-more-menu-panel">
              <button
                type="button"
                className="secondary-action compact full-width"
                onClick={handleClearHistoryRequest}
                disabled={!hasHistory || isClearingQaHistory || isAsking}
              >
                {isClearingQaHistory ? "清空中..." : "清空问答记录"}
              </button>
            </div>
          </details>
        </div>
      </header>

      <ErrorAlert message={qaErrorMessage} />

      <div className="assistant-history-scroll">
        {isLoadingQaHistory && !hasHistory && !pendingQaQuestion ? (
          <p className="quiet-result-note">正在加载这篇论文的问答记录...</p>
        ) : null}

        {hasHistory ? (
          <div className="assistant-results-stack">
            {qaHistory.map((interaction) => (
              <AskHistoryCard
                key={interaction.id}
                interaction={interaction}
                onSelectCitation={onSelectCitation}
                onAddToNote={onAddToNote}
              />
            ))}
          </div>
        ) : null}

        {pendingQaQuestion ? <PendingQuestionCard question={pendingQaQuestion} /> : null}

        {!hasHistory && !pendingQaQuestion && !isLoadingQaHistory ? (
          <p className="quiet-result-note">提交问题后，这里会保留当前论文的问答记录与引用来源。</p>
        ) : null}
      </div>

      <section className="surface-card ask-composer-card">
        <label className="field">
          <span>问题</span>
          <textarea
            value={qaQuestion}
            onChange={(event) => onQuestionChange(event.target.value)}
            placeholder={"例如：这篇论文主要解决什么问题？\n例如：方法流程是什么？"}
            rows={4}
          />
        </label>

        <div className="assistant-composer-actions">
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
    </div>
  );
}
