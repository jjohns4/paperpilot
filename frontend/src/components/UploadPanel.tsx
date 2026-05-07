import type { RefObject } from "react";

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
    <>
      <div className="panel-heading">
        <div>
          <p className="section-kicker">Upload entry</p>
          <h2>Protected paper intake</h2>
        </div>
        <span className="chip">
          {isUploading ? "uploading" : selectedPaperStatus || "ready"}
        </span>
      </div>

      <div className="upload-box">
        <p>
          Stage 2C keeps the real Stage 2B flow: protected upload, background
          parsing, and library-backed pages/chunks preview. Citation-grounded QA
          comes later.
        </p>
        <p className="upload-support">
          Accepted file type: <strong>.pdf</strong>
        </p>
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,application/pdf"
          className="hidden-input"
          onChange={onFileChange}
        />
        <button
          type="button"
          className="primary-action"
          onClick={() => fileInputRef.current?.click()}
          disabled={isUploading}
        >
          {isUploading ? "Uploading PDF..." : "Upload PDF"}
        </button>
      </div>
    </>
  );
}
