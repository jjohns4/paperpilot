import { useState } from "react";

import { AskPanel } from "@/components/AskPanel";
import { PaperMapPanel } from "@/components/PaperMapPanel";
import { ReadinessCard } from "@/components/ReadinessCard";
import type {
  Paper,
  PaperMapResponse,
  QAAnswer,
  RetrievalMode,
} from "@/lib/types";

type AskReadiness = {
  title: string;
  message: string;
  tone: "default" | "progress" | "ready" | "error";
  canGenerateEmbeddings: boolean;
};

type RightWorkspaceTabsProps = {
  selectedPaper: Paper | null;
  paperMap: PaperMapResponse | null;
  isGeneratingPaperMap: boolean;
  paperMapErrorMessage: string | null;
  paperMapNotGenerated: boolean;
  paperMapDisabledReason: string | null;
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

type TabKey = "ask" | "paper-map";

const TAB_LABELS: Array<{ key: TabKey; label: string }> = [
  { key: "ask", label: "提问" },
  { key: "paper-map", label: "论文地图" },
];

export function RightWorkspaceTabs({
  selectedPaper,
  paperMap,
  isGeneratingPaperMap,
  paperMapErrorMessage,
  paperMapNotGenerated,
  paperMapDisabledReason,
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
  const [activeTab, setActiveTab] = useState<TabKey>("ask");
  const isAiReady =
    selectedPaper?.status === "ready" && selectedPaper.embedding_status === "ready";

  const readinessActions = askReadiness.canGenerateEmbeddings ? (
    <button
      type="button"
      className="primary-action"
      onClick={onGenerateEmbeddings}
      disabled={isStartingEmbeddings}
    >
      {selectedPaper?.embedding_status === "failed"
        ? "重新准备 AI 检索"
        : "准备 AI 检索"}
    </button>
  ) : null;

  return (
    <aside className="workspace-panel right-rail">
      <div className="workspace-section-heading sticky-section-heading">
        <h2>AI 阅读助手</h2>
        {selectedPaper ? <span className="chip muted">基于当前论文</span> : null}
      </div>

      {!selectedPaper ? (
        <section className="empty-state-card quiet-assistant-state">
          <h3>选择论文后可使用 AI 阅读助手。</h3>
        </section>
      ) : !isAiReady ? (
        <ReadinessCard
          eyebrow="AI 阅读助手"
          title={askReadiness.title}
          message={askReadiness.message}
          tone={askReadiness.tone}
          actions={readinessActions}
        />
      ) : (
        <>
          <div
            className="assistant-tab-row"
            role="tablist"
            aria-label="AI 阅读助手视图"
          >
            {TAB_LABELS.map((tab) => (
              <button
                key={tab.key}
                type="button"
                className={activeTab === tab.key ? "tab active" : "tab"}
                onClick={() => setActiveTab(tab.key)}
                role="tab"
                aria-selected={activeTab === tab.key}
              >
                {tab.label}
              </button>
            ))}
          </div>

          <div className="assistant-panel-stack">
            {activeTab === "ask" ? (
              <AskPanel
                qaQuestion={qaQuestion}
                qaRetrievalMode={qaRetrievalMode}
                qaTopK={qaTopK}
                isAsking={isAsking}
                qaAnswer={qaAnswer}
                qaErrorMessage={qaErrorMessage}
                askDisabledReason={askDisabledReason}
                onQuestionChange={onQuestionChange}
                onRetrievalModeChange={onRetrievalModeChange}
                onTopKChange={onTopKChange}
                onSubmitQuestion={onSubmitQuestion}
              />
            ) : null}

            {activeTab === "paper-map" ? (
              <PaperMapPanel
                paperMap={paperMap}
                isGeneratingPaperMap={isGeneratingPaperMap}
                paperMapErrorMessage={paperMapErrorMessage}
                paperMapNotGenerated={paperMapNotGenerated}
                paperMapDisabledReason={paperMapDisabledReason}
                onGeneratePaperMap={onGeneratePaperMap}
              />
            ) : null}
          </div>
        </>
      )}
    </aside>
  );
}
