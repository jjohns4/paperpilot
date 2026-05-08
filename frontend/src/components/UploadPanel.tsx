import type { RefObject } from "react";

import { formatPaperStatusLabel } from "@/components/PaperStatusBadge";
import type { PaperStatus } from "@/lib/types";

type UploadPanelProps = {
  fileInputRef: RefObject<HTMLInputElement | null>;
  isUploading: boolean;
  selectedPaperStatus: PaperStatus | null;
  onFileChange: (event: React.ChangeEvent<HTMLInputElement>) => void;
};

export function UploadPanel({
  fileInputRef,
  isUploading,
  selectedPaperStatus,
  onFileChange,
}: UploadPanelProps) {
  return (
    <section className="upload-toolbar">
      <div className="upload-toolbar-meta">
        <strong>上传</strong>
        <span className="chip">
          {isUploading
            ? "上传中"
            : selectedPaperStatus
              ? formatPaperStatusLabel(selectedPaperStatus)
              : "可上传"}
        </span>
      </div>

      <input
        ref={fileInputRef}
        type="file"
        accept=".pdf,application/pdf"
        className="hidden-input"
        onChange={onFileChange}
      />

      <button
        type="button"
        className="primary-action full-width"
        onClick={() => fileInputRef.current?.click()}
        disabled={isUploading}
      >
        {isUploading ? "正在上传 PDF..." : "上传 PDF"}
      </button>
    </section>
  );
}
