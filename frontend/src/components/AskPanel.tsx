"use client";

import type { KeyboardEvent } from "react";

import { ErrorAlert } from "@/components/ErrorAlert";
import { InlineCitationText } from "@/components/InlineCitationText";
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

function getAssistantMessage(interaction: QAInteraction): string {
  if (interaction.status === "failed") {
    return interaction.error_message || "本次提问未完成，请稍后重试。";
  }

  return interaction.answer;
}

function getAssistantTone(interaction: QAInteraction): string {
  if (interaction.status === "failed") {
    return "assistant-message assistant-message-warning";
  }

  if (interaction.status === "unsupported") {
    return "assistant-message assistant-message-subtle";
  }

  return "assistant-message";
}

function formatCitationPageLabel(
  citation: QAInteraction["citations"][number],
): string {
  if (citation.page_label?.trim()) {
    return citation.page_label.trim();
  }

  if (typeof citation.page_start === "number" && citation.page_start > 0) {
    if (
      typeof citation.page_end === "number" &&
      citation.page_end > citation.page_start
    ) {
      return `第 ${citation.page_start}-${citation.page_end} 页`;
    }

    return `第 ${citation.page_start} 页`;
  }

  return "来源页缺失";
}

function PendingQuestionMessage({ question }: { question: string }) {
  return (
    <div className="ask-turn">
      <article className="ask-message ask-message-user">
        <div className="ask-message-bubble">
          <p className="ask-message-body">{question}</p>
        </div>
      </article>
      <article className="ask-message ask-message-assistant">
        <div className="ask-message-bubble assistant-message assistant-message-pending">
          <p className="ask-message-body">正在查找依据并生成回答...</p>
        </div>
      </article>
    </div>
  );
}

function AskHistoryTurn({
  interaction,
  onSelectCitation,
  onAddToNote,
}: {
  interaction: QAInteraction;
  onSelectCitation: (citation: QAInteraction["citations"][number]) => void;
  onAddToNote: (interaction: QAInteraction) => void;
}) {
  const assistantMessage = getAssistantMessage(interaction);
  const canAddToNote = interaction.status === "answered" || interaction.status === "unsupported";
  const hasCitations = interaction.citations.length > 0;

  return (
    <div className="ask-turn">
      <article className="ask-message ask-message-user">
        <div className="ask-message-meta">
          <span>你</span>
          <time>{formatTimestamp(interaction.created_at)}</time>
        </div>
        <div className="ask-message-bubble">
          <p className="ask-message-body">{interaction.question}</p>
        </div>
      </article>

      <article className="ask-message ask-message-assistant">
        <div className="ask-message-meta">
          <span>PaperPilot</span>
        </div>
        <div className={`ask-message-bubble ${getAssistantTone(interaction)}`}>
          <InlineCitationText
            text={assistantMessage}
            citations={interaction.citations}
            onCitationClick={onSelectCitation}
            className="ask-message-body"
          />
          {hasCitations ? (
            <div className="ask-source-line">
              <span className="ask-source-line-label">来源页：</span>
              <div className="ask-source-line-items">
                {interaction.citations.map((citation, index) => (
                  <span key={`${interaction.id}-${citation.citation_id}`} className="ask-source-item">
                    <button
                      type="button"
                      className="ask-source-link"
                      onClick={() => onSelectCitation(citation)}
                      title="查看原文"
                      aria-label={`查看原文，${citation.citation_id} ${formatCitationPageLabel(citation)}`}
                    >
                      {citation.citation_id} {formatCitationPageLabel(citation)}
                    </button>
                    {index < interaction.citations.length - 1 ? <span>；</span> : null}
                  </span>
                ))}
              </div>
            </div>
          ) : null}
        </div>
        {canAddToNote ? (
          <div className="ask-message-actions">
            <button
              type="button"
              className="secondary-action compact"
              onClick={() => onAddToNote(interaction)}
            >
              加入笔记
            </button>
          </div>
        ) : null}
      </article>
    </div>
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
  const composerHint =
    askDisabledReason && askDisabledReason !== "请输入问题。"
      ? askDisabledReason
      : null;

  function handleClearHistoryRequest() {
    const confirmed = window.confirm("确定清空当前论文的问答记录吗？");
    if (!confirmed) {
      return;
    }

    onClearHistory();
  }

  function handleComposerKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.nativeEvent.isComposing) {
      return;
    }

    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      if (!askDisabledReason && !isAsking) {
        onSubmitQuestion();
      }
    }
  }

  return (
    <div className="assistant-tab-panel assistant-shell ask-panel-shell">
      <header className="assistant-header ask-panel-header">
        <div className="assistant-header-copy">
          <h3>提问</h3>
          <p title={paperTitle}>{paperTitle}</p>
        </div>

        <div className="assistant-header-actions">
          <span className="chip muted">{paperStatusLabel}</span>
          <details className="assistant-more-menu">
            <summary className="secondary-action compact" aria-label="更多操作">
              ···
            </summary>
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

      <div className="assistant-history-scroll ask-history-scroll">
        {isLoadingQaHistory && !hasHistory && !pendingQaQuestion ? (
          <p className="quiet-result-note">正在加载这篇论文的问答记录...</p>
        ) : null}

        {hasHistory ? (
          <div className="ask-message-list">
            {qaHistory.map((interaction) => (
              <AskHistoryTurn
                key={interaction.id}
                interaction={interaction}
                onSelectCitation={onSelectCitation}
                onAddToNote={onAddToNote}
              />
            ))}
          </div>
        ) : null}

        {pendingQaQuestion ? <PendingQuestionMessage question={pendingQaQuestion} /> : null}

        {!hasHistory && !pendingQaQuestion && !isLoadingQaHistory ? (
          <p className="quiet-result-note ask-empty-state">
            向当前论文提问，回答会保留在这里。
          </p>
        ) : null}
      </div>

      <section className="ask-composer-shell">
        <label className="field ask-composer-field">
          <textarea
            value={qaQuestion}
            onChange={(event) => onQuestionChange(event.target.value)}
            onKeyDown={handleComposerKeyDown}
            placeholder="例如：这篇论文主要解决什么问题？"
            rows={2}
          />
        </label>

        <div className="assistant-composer-actions ask-composer-actions">
          {composerHint ? <p className="form-hint secondary-note">{composerHint}</p> : <span />}
          <button
            type="button"
            className="primary-action"
            onClick={onSubmitQuestion}
            disabled={Boolean(askDisabledReason) || isAsking}
          >
            {isAsking ? "提问中..." : "发送"}
          </button>
        </div>
      </section>
    </div>
  );
}
