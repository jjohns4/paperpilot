"use client";

import { ErrorAlert } from "@/components/ErrorAlert";

type NotesPanelProps = {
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
};

function getSaveStatusText(
  isSaving: boolean,
  saveStatus: "idle" | "saved" | "saving" | "error",
  isDirty: boolean,
): string | null {
  if (isSaving) {
    return "正在保存...";
  }
  if (saveStatus === "error") {
    return "保存失败，请重试";
  }
  if (isDirty) {
    return "有未保存修改";
  }
  if (saveStatus === "saved") {
    return "已保存";
  }
  return null;
}

function getSaveStatusTone(
  saveStatus: "idle" | "saved" | "saving" | "error",
  isDirty: boolean,
): string {
  if (saveStatus === "error") {
    return "notes-save-status-error";
  }
  if (isDirty) {
    return "notes-save-status-dirty";
  }
  return "";
}

export function NotesPanel({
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
}: NotesPanelProps) {
  const isDirty = noteContent !== noteSavedContent;
  const statusText = getSaveStatusText(isSavingNote, noteSaveStatus, isDirty);
  const statusTone = getSaveStatusTone(noteSaveStatus, isDirty);

  return (
    <div className="assistant-tab-panel notes-panel">
      <header className="notes-header">
        <div className="notes-header-copy">
          <h3>我的笔记</h3>
          {statusText ? (
            <span className={`notes-save-status ${statusTone}`}>{statusText}</span>
          ) : null}
        </div>
        <div className="notes-header-actions">
          <button
            type="button"
            className="secondary-action compact"
            onClick={onExportMarkdown}
            disabled={isExporting || isLoadingNote}
          >
            {isExporting ? "导出中..." : "导出 Markdown"}
          </button>
        </div>
      </header>

      <ErrorAlert message={noteErrorMessage} />

      <div className="notes-editor-scroll">
        {isLoadingNote ? (
          <p className="quiet-result-note">正在加载笔记...</p>
        ) : (
          <textarea
            className="notes-editor-area"
            value={noteContent}
            onChange={(event) => onNoteContentChange(event.target.value)}
            placeholder="在这里记录阅读笔记...&#10;&#10;支持 Markdown 格式。可以从问答或论文地图中加入内容。"
          />
        )}
      </div>

      <footer className="notes-footer">
        <button
          type="button"
          className="primary-action"
          onClick={onSaveNote}
          disabled={!isDirty || isSavingNote || isLoadingNote}
        >
          {isSavingNote ? "保存中..." : "保存笔记"}
        </button>
      </footer>
    </div>
  );
}
