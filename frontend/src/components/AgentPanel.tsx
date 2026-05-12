import { useState } from "react";

import { CitationList } from "@/components/CitationList";
import { formatPageRange } from "@/lib/format";
import type { AgentTask, AgentTaskCitation } from "@/lib/types";

type CitationItem = {
  citation_id: string;
  page_start: number;
  page_end: number;
  page_label?: string | null;
  section: string | null;
  quote_preview: string;
};

type AgentPanelProps = {
  agentTasks: AgentTask[];
  isLoading: boolean;
  isCreating: boolean;
  errorMessage: string | null;
  onCreate: (instruction: string | null) => void;
  onSelectCitation: (citation: CitationItem) => void;
  onAddToNote: (task: AgentTask) => void;
};

function mapCitationToCitationItem(c: AgentTaskCitation): CitationItem {
  return {
    citation_id: c.citation_id,
    page_start: c.page_start,
    page_end: c.page_end,
    page_label: formatPageRange(c.page_start, c.page_end),
    section: c.section_hint,
    quote_preview: c.quote_preview,
  };
}

function buildCitationMap(
  citations: AgentTaskCitation[] | null,
): Map<string, CitationItem> {
  const map = new Map<string, CitationItem>();
  if (!citations) return map;
  for (const c of citations) {
    map.set(c.citation_id, mapCitationToCitationItem(c));
  }
  return map;
}

function stripErrorPrefix(message: string): string {
  const colonIndex = message.indexOf(": ");
  if (colonIndex > 0 && colonIndex < 40 && /^[a-z_]+$/.test(message.slice(0, colonIndex))) {
    return message.slice(colonIndex + 2);
  }
  return message;
}

const STATUS_LABELS: Record<string, string> = {
  queued: "已加入任务队列",
  running: "正在生成精读简报…",
  completed: "精读简报已生成",
  failed: "生成失败",
};

function renderMarkdownLines(
  text: string,
  citationMap: Map<string, CitationItem>,
  onCitationClick: (citation: CitationItem) => void,
): React.ReactNode[] {
  const lines = text.split("\n");
  const elements: React.ReactNode[] = [];
  let listItems: React.ReactNode[] = [];
  let lineKey = 0;

  function flushList() {
    if (listItems.length > 0) {
      elements.push(<ul key={`ul-${lineKey}`}>{listItems}</ul>);
      listItems = [];
    }
  }

  function renderInline(line: string): React.ReactNode[] {
    const parts: React.ReactNode[] = [];
    const regex = /(\*\*(.+?)\*\*|\[(\d+)\])/g;
    let lastIndex = 0;
    let match: RegExpExecArray | null;

    while ((match = regex.exec(line)) !== null) {
      if (match.index > lastIndex) {
        parts.push(line.slice(lastIndex, match.index));
      }
      if (match[2]) {
        parts.push(<strong key={match.index}>{match[2]}</strong>);
      } else if (match[3]) {
        const citId = `[${match[3]}]`;
        const cit = citationMap.get(citId);
        if (cit) {
          parts.push(
            <span
              key={match.index}
              className="agent-citation-link"
              role="button"
              tabIndex={0}
              onClick={() => onCitationClick(cit)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") onCitationClick(cit);
              }}
            >
              {citId}
            </span>,
          );
        } else {
          parts.push(citId);
        }
      }
      lastIndex = regex.lastIndex;
    }
    if (lastIndex < line.length) {
      parts.push(line.slice(lastIndex));
    }
    return parts;
  }

  for (const line of lines) {
    lineKey += 1;
    const trimmed = line.trimEnd();

    if (trimmed.startsWith("# ")) {
      flushList();
      elements.push(<h1 key={lineKey}>{renderInline(trimmed.slice(2))}</h1>);
    } else if (trimmed.startsWith("## ")) {
      flushList();
      elements.push(<h2 key={lineKey}>{renderInline(trimmed.slice(3))}</h2>);
    } else if (trimmed.startsWith("### ")) {
      flushList();
      elements.push(<h3 key={lineKey}>{renderInline(trimmed.slice(4))}</h3>);
    } else if (trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
      listItems.push(<li key={lineKey}>{renderInline(trimmed.slice(2))}</li>);
    } else if (trimmed === "") {
      flushList();
    } else {
      flushList();
      elements.push(<p key={lineKey}>{renderInline(trimmed)}</p>);
    }
  }
  flushList();
  return elements;
}

function CreateSection({
  isCreating,
  onCreate,
}: {
  isCreating: boolean;
  onCreate: (instruction: string | null) => void;
}) {
  const [instruction, setInstruction] = useState("");

  return (
    <div className="agent-create-section">
      <p className="agent-create-hint">
        基于论文全文证据，生成中文精读简报，包含研究问题、方法流程、实验结论等。
      </p>
      <textarea
        className="agent-instruction-input field"
        placeholder="额外要求（可选），例如：偏向组会汇报、多关注实验…"
        value={instruction}
        onChange={(e) => setInstruction(e.target.value)}
        maxLength={500}
        rows={2}
        disabled={isCreating}
      />
      <div className="agent-actions">
        <button
          type="button"
          className="primary-action"
          disabled={isCreating}
          onClick={() => onCreate(instruction.trim() || null)}
        >
          {isCreating ? "正在创建…" : "生成精读简报"}
        </button>
      </div>
    </div>
  );
}

export function AgentPanel({
  agentTasks,
  isLoading,
  isCreating,
  errorMessage,
  onCreate,
  onSelectCitation,
  onAddToNote,
}: AgentPanelProps) {
  const latestTask = agentTasks.length > 0 ? agentTasks[0] : null;
  const isActive =
    latestTask?.status === "queued" || latestTask?.status === "running";
  const isCompleted = latestTask?.status === "completed";
  const isFailed = latestTask?.status === "failed";

  const citationMap = isCompleted
    ? buildCitationMap(latestTask?.citations_json ?? null)
    : new Map<string, CitationItem>();

  const citationItems = isCompleted
    ? (latestTask?.citations_json ?? []).map(mapCitationToCitationItem)
    : [];

  function handleRegenerate() {
    const confirmed = window.confirm(
      "重新生成会再次调用模型并产生新的精读简报，是否继续？",
    );
    if (confirmed) {
      onCreate(null);
    }
  }

  return (
    <div className="agent-panel">
      {errorMessage ? (
        <div className="agent-error-banner">{errorMessage}</div>
      ) : null}

      <div className="agent-panel-scroll">
        {isLoading && !latestTask ? (
          <div className="agent-status-banner">正在加载…</div>
        ) : isActive ? (
          <div className="agent-status-banner progress">
            {STATUS_LABELS[latestTask!.status]}
          </div>
        ) : isCompleted && latestTask?.result_markdown ? (
          <>
            <div className="agent-result-content">
              {renderMarkdownLines(
                latestTask.result_markdown,
                citationMap,
                onSelectCitation,
              )}
            </div>
            {citationItems.length > 0 ? (
              <CitationList
                title="引用来源"
                citations={citationItems}
                emptyMessage="无引用来源。"
                onCitationClick={onSelectCitation}
              />
            ) : null}
            <div className="agent-actions">
              <button
                type="button"
                className="primary-action"
                onClick={() => onAddToNote(latestTask)}
              >
                加入笔记
              </button>
            </div>
            <div className="agent-regenerate-row">
              <button
                type="button"
                className="secondary-action compact"
                onClick={handleRegenerate}
                disabled={isCreating}
              >
                重新生成
              </button>
            </div>
          </>
        ) : isCompleted && !latestTask?.result_markdown ? (
          <div className="agent-status-banner error">
            精读简报内容为空，请重试。
          </div>
        ) : isFailed ? (
          <div className="agent-failed-section">
            <div className="agent-status-banner error">
              {latestTask?.error_message
                ? stripErrorPrefix(latestTask.error_message)
                : "生成失败，请重试。"}
            </div>
            <div className="agent-actions">
              <button
                type="button"
                className="primary-action"
                disabled={isCreating}
                onClick={() => onCreate(null)}
              >
                {isCreating ? "正在创建…" : "重试"}
              </button>
            </div>
          </div>
        ) : (
          <CreateSection isCreating={isCreating} onCreate={onCreate} />
        )}
      </div>
    </div>
  );
}
