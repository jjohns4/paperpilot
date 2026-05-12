import { AgentPanel } from "@/components/AgentPanel";
import { AskPanel } from "@/components/AskPanel";
import { NotesPanel } from "@/components/NotesPanel";
import { ReadinessCard } from "@/components/ReadinessCard";
import { getPaperDisplayTitle } from "@/lib/format";
import type { AgentTask, Citation, Paper, QAInteraction } from "@/lib/types";

type CitationItem = {
  citation_id: string;
  page_start: number;
  page_end: number;
  page_label?: string | null;
  section: string | null;
  quote_preview: string;
};

type AskReadiness = {
  title: string;
  message: string;
  tone: "default" | "progress" | "ready" | "error";
  canGenerateEmbeddings: boolean;
};

export type RightTab = "ask" | "agent" | "notes";

type RightWorkspaceTabsProps = {
  selectedPaper: Paper | null;
  qaQuestion: string;
  isAsking: boolean;
  qaHistory: QAInteraction[];
  pendingQaQuestion: string | null;
  isLoadingQaHistory: boolean;
  isClearingQaHistory: boolean;
  qaErrorMessage: string | null;
  askDisabledReason: string | null;
  askReadiness: AskReadiness;
  isStartingEmbeddings: boolean;
  onQuestionChange: (value: string) => void;
  onGenerateEmbeddings: () => void;
  onSubmitQuestion: () => void;
  onClearQaHistory: () => void;
  onSelectQaCitation: (citation: Citation) => void;
  onAddQaToNote: (interaction: QAInteraction) => void;
  rightTab: RightTab;
  onChangeRightTab: (tab: RightTab) => void;
  noteContent: string;
  noteSavedContent: string;
  isLoadingNote: boolean;
  isSavingNote: boolean;
  noteSaveStatus: "idle" | "saved" | "saving" | "error";
  noteErrorMessage: string | null;
  isExporting: boolean;
  onNoteContentChange: (value: string) => void;
  onSaveNote: () => void;
  onExportMarkdown: () => void;
  agentTasks: AgentTask[];
  isLoadingAgentTasks: boolean;
  isCreatingAgentTask: boolean;
  agentErrorMessage: string | null;
  onCreateAgentTask: (instruction: string | null) => void;
  onSelectAgentCitation: (citation: CitationItem) => void;
  onAddAgentResultToNote: (task: AgentTask) => void;
};

export function RightWorkspaceTabs({
  selectedPaper,
  qaQuestion,
  isAsking,
  qaHistory,
  pendingQaQuestion,
  isLoadingQaHistory,
  isClearingQaHistory,
  qaErrorMessage,
  askDisabledReason,
  askReadiness,
  isStartingEmbeddings,
  onQuestionChange,
  onGenerateEmbeddings,
  onSubmitQuestion,
  onClearQaHistory,
  onSelectQaCitation,
  onAddQaToNote,
  rightTab,
  onChangeRightTab,
  noteContent,
  noteSavedContent,
  isLoadingNote,
  isSavingNote,
  noteSaveStatus,
  noteErrorMessage,
  isExporting,
  onNoteContentChange,
  onSaveNote,
  onExportMarkdown,
  agentTasks,
  isLoadingAgentTasks,
  isCreatingAgentTask,
  agentErrorMessage,
  onCreateAgentTask,
  onSelectAgentCitation,
  onAddAgentResultToNote,
}: RightWorkspaceTabsProps) {
  const isReady =
    selectedPaper?.status === "ready" &&
    selectedPaper?.embedding_status === "ready";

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
      ) : isReady ? (
        <>
          <div className="right-tab-bar">
            <button
              type="button"
              className={`right-tab-button ${rightTab === "ask" ? "active" : ""}`}
              onClick={() => onChangeRightTab("ask")}
            >
              提问
            </button>
            <button
              type="button"
              className={`right-tab-button ${rightTab === "agent" ? "active" : ""}`}
              onClick={() => onChangeRightTab("agent")}
            >
              精读
            </button>
            <button
              type="button"
              className={`right-tab-button ${rightTab === "notes" ? "active" : ""}`}
              onClick={() => onChangeRightTab("notes")}
            >
              笔记
            </button>
          </div>

          {rightTab === "ask" ? (
            <AskPanel
              paperTitle={getPaperDisplayTitle(selectedPaper)}
              paperStatusLabel="AI 就绪"
              qaQuestion={qaQuestion}
              isAsking={isAsking}
              qaHistory={qaHistory}
              pendingQaQuestion={pendingQaQuestion}
              isLoadingQaHistory={isLoadingQaHistory}
              isClearingQaHistory={isClearingQaHistory}
              qaErrorMessage={qaErrorMessage}
              askDisabledReason={askDisabledReason}
              onQuestionChange={onQuestionChange}
              onSubmitQuestion={onSubmitQuestion}
              onClearHistory={onClearQaHistory}
              onSelectCitation={onSelectQaCitation}
              onAddToNote={onAddQaToNote}
            />
          ) : rightTab === "agent" ? (
            <AgentPanel
              agentTasks={agentTasks}
              isLoading={isLoadingAgentTasks}
              isCreating={isCreatingAgentTask}
              errorMessage={agentErrorMessage}
              onCreate={onCreateAgentTask}
              onSelectCitation={onSelectAgentCitation}
              onAddToNote={onAddAgentResultToNote}
            />
          ) : (
            <NotesPanel
              noteContent={noteContent}
              noteSavedContent={noteSavedContent}
              isLoadingNote={isLoadingNote}
              isSavingNote={isSavingNote}
              noteSaveStatus={noteSaveStatus}
              noteErrorMessage={noteErrorMessage}
              isExporting={isExporting}
              onNoteContentChange={onNoteContentChange}
              onSaveNote={onSaveNote}
              onExportMarkdown={onExportMarkdown}
            />
          )}
        </>
      ) : (
        <ReadinessCard
          eyebrow="AI 阅读助手"
          title={askReadiness.title}
          message={askReadiness.message}
          tone={askReadiness.tone}
          actions={
            askReadiness.canGenerateEmbeddings ? (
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
            ) : null
          }
        />
      )}
    </aside>
  );
}
