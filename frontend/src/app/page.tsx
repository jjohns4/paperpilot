"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { ApiClientError, getPaper, listPapers, uploadPaper } from "@/lib/api";
import type { Paper } from "@/lib/types";

const TOKEN_STORAGE_KEY = "paperpilot.beta_access_token";
const WORKSPACE_TABS = ["Paper Map", "Ask", "Read", "Notes"];

function formatFileSize(fileSizeBytes: number): string {
  if (fileSizeBytes < 1024) {
    return `${fileSizeBytes} B`;
  }
  if (fileSizeBytes < 1024 * 1024) {
    return `${(fileSizeBytes / 1024).toFixed(1)} KB`;
  }
  return `${(fileSizeBytes / (1024 * 1024)).toFixed(2)} MB`;
}

function formatTimestamp(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleString();
}

function getUserErrorMessage(error: unknown, fallback: string): string {
  if (error instanceof ApiClientError) {
    if (error.code === "invalid_beta_access_token") {
      return "Your beta access token was rejected. Please change token and try again.";
    }
    return error.message;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return fallback;
}

function isPdfUploadCandidate(file: File): boolean {
  const lowerName = file.name.toLowerCase();
  const isPdfName = lowerName.endsWith(".pdf");
  const isAllowedType =
    !file.type ||
    file.type === "application/pdf" ||
    file.type === "application/octet-stream";

  return isPdfName && isAllowedType;
}

export default function HomePage() {
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const [isHydrated, setIsHydrated] = useState(false);
  const [token, setToken] = useState<string | null>(null);
  const [tokenInput, setTokenInput] = useState("");
  const [papers, setPapers] = useState<Paper[]>([]);
  const [selectedPaper, setSelectedPaper] = useState<Paper | null>(null);
  const [selectedPaperId, setSelectedPaperId] = useState<string | null>(null);
  const [isLoadingLibrary, setIsLoadingLibrary] = useState(false);
  const [isRefreshingLibrary, setIsRefreshingLibrary] = useState(false);
  const [isLoadingPaper, setIsLoadingPaper] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [libraryLoaded, setLibraryLoaded] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  useEffect(() => {
    const savedToken = window.localStorage.getItem(TOKEN_STORAGE_KEY);
    if (savedToken) {
      setToken(savedToken);
      setTokenInput(savedToken);
    }
    setIsHydrated(true);
  }, []);

  const loadPaperDetails = useCallback(async (paperId: string, activeToken: string) => {
    setIsLoadingPaper(true);
    try {
      const paper = await getPaper(activeToken, paperId);
      setSelectedPaper(paper);
      setSelectedPaperId(paper.id);
    } catch (error) {
      setErrorMessage(
        getUserErrorMessage(error, "Failed to load paper details."),
      );
    } finally {
      setIsLoadingPaper(false);
    }
  }, []);

  const loadPapers = useCallback(async (
    activeToken: string,
    focusPaperId?: string,
    options?: { refresh?: boolean },
  ) => {
    setIsLoadingLibrary(true);
    setIsRefreshingLibrary(Boolean(options?.refresh));
    setLibraryLoaded(false);
    try {
      const response = await listPapers(activeToken);
      setErrorMessage(null);
      setPapers(response.papers);
      setLibraryLoaded(true);

      const nextSelectedId =
        focusPaperId ||
        (selectedPaperId &&
        response.papers.some((paper) => paper.id === selectedPaperId)
          ? selectedPaperId
          : response.papers[0]?.id);

      if (nextSelectedId) {
        await loadPaperDetails(nextSelectedId, activeToken);
      } else {
        setSelectedPaper(null);
        setSelectedPaperId(null);
      }
    } catch (error) {
      setPapers([]);
      setSelectedPaper(null);
      setSelectedPaperId(null);
      setErrorMessage(getUserErrorMessage(error, "Failed to load papers."));
    } finally {
      setIsLoadingLibrary(false);
      setIsRefreshingLibrary(false);
    }
  }, [loadPaperDetails, selectedPaperId]);

  useEffect(() => {
    if (!isHydrated || !token) {
      return;
    }

    void loadPapers(token);
  }, [isHydrated, token, loadPapers]);

  function handleTokenSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const cleanedToken = tokenInput.trim();

    if (!cleanedToken) {
      setErrorMessage("Enter the private beta access token to continue.");
      return;
    }

    window.localStorage.setItem(TOKEN_STORAGE_KEY, cleanedToken);
    setToken(cleanedToken);
    setErrorMessage(null);
    setSuccessMessage("Private beta token stored locally in this browser.");
  }

  function handleResetToken() {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
    setToken(null);
    setTokenInput("");
    setPapers([]);
    setSelectedPaper(null);
    setSelectedPaperId(null);
    setLibraryLoaded(false);
    setErrorMessage(null);
    setSuccessMessage(null);
  }

  async function handlePaperSelection(paperId: string) {
    if (!token) {
      return;
    }

    setErrorMessage(null);
    await loadPaperDetails(paperId, token);
  }

  async function handleFileChange(
    event: React.ChangeEvent<HTMLInputElement>,
  ) {
    const file = event.target.files?.[0];

    if (!file || !token) {
      return;
    }

    setSuccessMessage(null);

    if (!isPdfUploadCandidate(file)) {
      setErrorMessage("Only PDF files can be uploaded in this stage.");
      event.target.value = "";
      return;
    }

    setIsUploading(true);
    setErrorMessage(null);

    try {
      const response = await uploadPaper(token, file);
      setErrorMessage(null);
      setSuccessMessage(
        `Uploaded ${response.paper.original_filename}. The protected library has been refreshed.`,
      );
      await loadPapers(token, response.paper.id);
    } catch (error) {
      setErrorMessage(getUserErrorMessage(error, "Upload failed."));
    } finally {
      setIsUploading(false);
      event.target.value = "";
    }
  }

  async function handleRefreshLibrary() {
    if (!token) {
      return;
    }

    setSuccessMessage(null);
    await loadPapers(token, selectedPaperId || undefined, { refresh: true });
  }

  const currentStates = [
    { name: "no token", active: !token },
    {
      name: "empty library",
      active:
        Boolean(token) && libraryLoaded && !isLoadingLibrary && papers.length === 0,
    },
    { name: "uploading", active: isUploading },
    {
      name: "ready/list loaded",
      active:
        Boolean(token) && libraryLoaded && !isLoadingLibrary && papers.length > 0,
    },
    { name: "selected paper", active: Boolean(selectedPaper) },
    { name: "error", active: Boolean(errorMessage) },
  ];

  if (!isHydrated) {
    return (
      <main className="gate-shell">
        <section className="gate-card">
          <p className="eyebrow">Preparing workspace</p>
          <h1>AI Reading Workspace for Academic PDFs</h1>
          <p className="support-copy">
            Loading the local private beta access state for this browser.
          </p>
        </section>
      </main>
    );
  }

  if (!token) {
    return (
      <main className="gate-shell">
        <section className="gate-card">
          <p className="eyebrow">Private beta access</p>
          <h1>AI Reading Workspace for Academic PDFs</h1>
          <p className="support-copy">
            PaperPilot is a private beta reading workspace for academic PDFs.
            This gate is not full authentication. It stores a beta access token
            locally so the app can call protected paper APIs.
          </p>
          <form className="gate-form" onSubmit={handleTokenSubmit}>
            <label className="field">
              <span>Beta access token</span>
              <input
                type="password"
                value={tokenInput}
                onChange={(event) => setTokenInput(event.target.value)}
                placeholder="Enter PAPERPILOT_ACCESS_TOKEN"
              />
            </label>
            <button type="submit" className="primary-action">
              Enter private beta
            </button>
          </form>
          {errorMessage ? <p className="banner error">{errorMessage}</p> : null}
          <div className="gate-signals">
            <div>
              <strong>Current stage</strong>
              <p>Protected upload and paper library only.</p>
            </div>
            <div>
              <strong>Data boundary</strong>
              <p>Do not upload sensitive or private documents.</p>
            </div>
            <div>
              <strong>Road ahead</strong>
              <p>Answers will later be citation-grounded inside the workspace.</p>
            </div>
          </div>
        </section>
      </main>
    );
  }

  return (
    <main className="workspace-page">
      <header className="topbar">
        <div>
          <p className="eyebrow">PaperPilot Stage 1B</p>
          <h1>AI Reading Workspace for Academic PDFs</h1>
        </div>
        <div className="topbar-actions">
          <span className="chip accent">Private beta token saved locally</span>
          <button type="button" className="token-action" onClick={handleResetToken}>
            Change token
          </button>
        </div>
      </header>

      <section className="beta-notice">
        <div>
          <strong>Private beta notice</strong>
          <p>
            This stage supports protected upload and paper library only. It is
            not full authentication, and it is not yet parsing, grounded QA,
            notes, or export.
          </p>
        </div>
        <div>
          <strong>Document caution</strong>
          <p>
            Do not upload sensitive documents. Private beta storage and access
            are intentionally simple at this stage.
          </p>
        </div>
      </section>

      {errorMessage ? <p className="banner error">{errorMessage}</p> : null}
      {successMessage ? <p className="banner success">{successMessage}</p> : null}

      <section className="flow-strip" aria-label="Product flow">
        <p className="section-kicker">Fixed product flow</p>
        <div className="flow-line">
          <span className="flow-step">Upload PDF</span>
          <span className="flow-step">Paper Map</span>
          <span className="flow-step">Grounded QA</span>
          <span className="flow-step">Notes</span>
          <span className="flow-step">Markdown Export</span>
        </div>
      </section>

      <section className="workspace-grid">
        <aside className="workspace-panel left-rail">
          <div className="panel-heading">
            <div>
              <p className="section-kicker">Upload entry</p>
              <h2>Protected paper intake</h2>
            </div>
            <span className="chip">{isUploading ? "uploading" : "ready"}</span>
          </div>

          <div className="upload-box">
            <p>
              Stage 1B supports protected upload and library only. Parsing comes
              next. Frontend validation rejects obvious non-PDF files before the
              request is sent.
            </p>
            <p className="upload-support">
              Accepted file type: <strong>.pdf</strong>
            </p>
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,application/pdf"
              className="hidden-input"
              onChange={handleFileChange}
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

          <div className="panel-heading library-heading">
            <div>
              <p className="section-kicker">Paper library</p>
              <h2>Real papers from the backend</h2>
            </div>
            <div className="library-actions">
              <span className="chip muted">
                {isLoadingLibrary ? "loading" : `${papers.length} papers`}
              </span>
              <button
                type="button"
                className="secondary-action compact"
                onClick={() => void handleRefreshLibrary()}
                disabled={isLoadingLibrary}
              >
                {isRefreshingLibrary ? "Refreshing..." : "Refresh library"}
              </button>
            </div>
          </div>

          {isLoadingLibrary ? (
            <div className="empty-card">
              <strong>Loading library</strong>
              <p>Protected paper records are being loaded from `/api/papers`.</p>
            </div>
          ) : null}

          {!isLoadingLibrary && papers.length === 0 ? (
            <div className="empty-card">
              <strong>Empty library</strong>
              <p>
                Upload the first PDF to create a real paper record in the private
                beta library.
              </p>
            </div>
          ) : null}

          <div className="library-list">
            {papers.map((paper) => (
              <button
                key={paper.id}
                type="button"
                className={
                  paper.id === selectedPaperId ? "library-card active" : "library-card"
                }
                onClick={() => void handlePaperSelection(paper.id)}
              >
                <div>
                  <strong>{paper.original_filename}</strong>
                  <p>{formatFileSize(paper.file_size_bytes)}</p>
                </div>
                <div className="library-meta">
                  <span>{paper.status}</span>
                  <span>{formatTimestamp(paper.created_at)}</span>
                </div>
              </button>
            ))}
          </div>
        </aside>

        <section className="workspace-panel viewer-panel">
          <div className="panel-heading">
            <div>
              <p className="section-kicker">Center panel</p>
              <h2>PDF viewer placeholder</h2>
            </div>
            <span className="chip">
              {isLoadingPaper ? "loading paper" : selectedPaper ? selectedPaper.status : "no paper"}
            </span>
          </div>

          {selectedPaper ? (
            <div className="paper-detail-grid">
              <div className="paper-summary-card">
                <div className="paper-summary-header">
                  <div>
                    <p className="section-kicker">Selected paper</p>
                    <h3>{selectedPaper.original_filename}</h3>
                  </div>
                  <span className={`status-pill status-${selectedPaper.status}`}>
                    {selectedPaper.status}
                  </span>
                </div>
                <div className="paper-summary-grid">
                  <div>
                    <span>File size</span>
                    <strong>{formatFileSize(selectedPaper.file_size_bytes)}</strong>
                  </div>
                  <div>
                    <span>Uploaded</span>
                    <strong>{formatTimestamp(selectedPaper.created_at)}</strong>
                  </div>
                </div>
              </div>

              <div className="metadata-card">
                <p className="section-kicker">Paper metadata</p>
                <dl className="metadata-list">
                  <div>
                    <dt>Status</dt>
                    <dd>{selectedPaper.status}</dd>
                  </div>
                  <div>
                    <dt>Content type</dt>
                    <dd>{selectedPaper.content_type}</dd>
                  </div>
                  <div>
                    <dt>Paper ID</dt>
                    <dd className="secondary-metadata">{selectedPaper.id}</dd>
                  </div>
                </dl>
                <div className="debug-card">
                  <p className="section-kicker">Development storage path</p>
                  <code>{selectedPaper.storage_path}</code>
                </div>
              </div>

              <div className="viewer-placeholder">
                <div className="viewer-page">
                  <p className="section-kicker">PDF area placeholder</p>
                  <h3>{selectedPaper.original_filename}</h3>
                  <p>
                    Real PDF rendering is deferred. This area is reserved for the
                    paper itself, page navigation, and citation target location.
                  </p>
                  <div className="page-lines">
                    <span />
                    <span />
                    <span />
                    <span />
                    <span />
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <div className="empty-card tall">
              <strong>No paper selected</strong>
              <p>
                Choose a paper from the library after upload. This center panel
                will later host the real PDF reader, page navigation, and citation targets.
              </p>
            </div>
          )}
        </section>

        <aside className="workspace-panel right-rail">
          <div className="panel-heading">
            <div>
              <p className="section-kicker">Right panel</p>
              <h2>Workspace tabs</h2>
            </div>
            <span className="chip muted">placeholders for next slices</span>
          </div>

          <div className="tabs">
            {WORKSPACE_TABS.map((tab, index) => (
              <button
                key={tab}
                type="button"
                className={index === 0 ? "tab active" : "tab"}
              >
                {tab}
              </button>
            ))}
          </div>

          <div className="tab-stack">
            <div className="tab-card">
              <p className="section-kicker">Paper Map</p>
              <h3>Structured reading comes next</h3>
              <p>
                The future Paper Map will summarize problem, method, experiments,
                and limitations so the user understands the paper before asking
                isolated questions.
              </p>
            </div>

            <div className="tab-card">
              <p className="section-kicker">Ask</p>
              <h3>Not generic chat</h3>
              <p>
                Answers will later be citation-grounded against paper pages and
                chunks. This stage deliberately stops at protected upload and
                library behavior.
              </p>
            </div>

            <div className="tab-card">
              <p className="section-kicker">Read and Notes</p>
              <p>
                Reading modes, persistent notes, and Markdown export remain part
                of the fixed product loop. They are not removed, only deferred to
                later slices.
              </p>
            </div>
          </div>

          <div className="state-grid">
            {currentStates.map((state) => (
              <div
                key={state.name}
                className={state.active ? "state-card active" : "state-card"}
              >
                <span>{state.name}</span>
              </div>
            ))}
          </div>
        </aside>
      </section>
    </main>
  );
}
