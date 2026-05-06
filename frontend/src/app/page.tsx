"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import {
  ApiClientError,
  getPaper,
  listPaperChunks,
  listPaperPages,
  listPapers,
  uploadPaper,
} from "@/lib/api";
import type { Paper, PaperChunk, PaperPage, PaperStatus } from "@/lib/types";

const TOKEN_STORAGE_KEY = "paperpilot.beta_access_token";
const WORKSPACE_TABS = ["Paper Map", "Ask", "Read", "Notes"];
const PAGE_PREVIEW_LIMIT = 4;
const CHUNK_PREVIEW_LIMIT = 5;
const POLL_INTERVAL_MS = 2000;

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

function formatStatusLabel(status: PaperStatus): string {
  return `${status.charAt(0).toUpperCase()}${status.slice(1)}`;
}

function truncatePreview(text: string, maxLength: number): string {
  const normalized = text.replace(/\s+/g, " ").trim();
  if (normalized.length <= maxLength) {
    return normalized;
  }
  return `${normalized.slice(0, maxLength).trimEnd()}...`;
}

function getUserErrorMessage(error: unknown, fallback: string): string {
  if (error instanceof ApiClientError) {
    if (error.code === "invalid_beta_access_token") {
      return "Your beta access token was rejected. Please change token and try again.";
    }
    if (error.code === "database_unavailable") {
      return "Backend data services are unavailable. Please check service availability and try again.";
    }
    if (error.code === "beta_access_not_configured") {
      return "Private beta access is not configured on the backend.";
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
  const selectedPaperIdRef = useRef<string | null>(null);

  const [isHydrated, setIsHydrated] = useState(false);
  const [token, setToken] = useState<string | null>(null);
  const [tokenInput, setTokenInput] = useState("");
  const [papers, setPapers] = useState<Paper[]>([]);
  const [selectedPaper, setSelectedPaper] = useState<Paper | null>(null);
  const [selectedPaperId, setSelectedPaperId] = useState<string | null>(null);
  const [paperPages, setPaperPages] = useState<PaperPage[]>([]);
  const [paperChunks, setPaperChunks] = useState<PaperChunk[]>([]);
  const [isLoadingLibrary, setIsLoadingLibrary] = useState(false);
  const [isRefreshingLibrary, setIsRefreshingLibrary] = useState(false);
  const [isLoadingPaper, setIsLoadingPaper] = useState(false);
  const [isLoadingContent, setIsLoadingContent] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [libraryLoaded, setLibraryLoaded] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [contentErrorMessage, setContentErrorMessage] = useState<string | null>(null);
  const selectedPollingPaperId = selectedPaper?.id ?? null;
  const selectedPollingStatus = selectedPaper?.status ?? null;

  const setActivePaperId = useCallback((paperId: string | null) => {
    selectedPaperIdRef.current = paperId;
    setSelectedPaperId(paperId);
  }, []);

  const clearParsedContent = useCallback(() => {
    setPaperPages([]);
    setPaperChunks([]);
    setContentErrorMessage(null);
  }, []);

  const syncPaperIntoLibrary = useCallback((paper: Paper) => {
    setPapers((currentPapers) => {
      if (!currentPapers.some((currentPaper) => currentPaper.id === paper.id)) {
        return currentPapers;
      }
      return currentPapers.map((currentPaper) =>
        currentPaper.id === paper.id ? paper : currentPaper,
      );
    });
  }, []);

  useEffect(() => {
    const savedToken = window.localStorage.getItem(TOKEN_STORAGE_KEY);
    if (savedToken) {
      setToken(savedToken);
      setTokenInput(savedToken);
    }
    setIsHydrated(true);
  }, []);

  const loadParsedContent = useCallback(
    async (paperId: string, activeToken: string) => {
      setIsLoadingContent(true);
      setContentErrorMessage(null);

      try {
        const [pagesResponse, chunksResponse] = await Promise.all([
          listPaperPages(activeToken, paperId),
          listPaperChunks(activeToken, paperId),
        ]);

        if (selectedPaperIdRef.current !== paperId) {
          return;
        }

        setPaperPages(pagesResponse.pages);
        setPaperChunks(chunksResponse.chunks);
      } catch (error) {
        if (selectedPaperIdRef.current !== paperId) {
          return;
        }

        setPaperPages([]);
        setPaperChunks([]);
        setContentErrorMessage(
          getUserErrorMessage(error, "Failed to load parsed pages and chunks."),
        );
      } finally {
        if (selectedPaperIdRef.current === paperId) {
          setIsLoadingContent(false);
        }
      }
    },
    [],
  );

  const loadPaperDetails = useCallback(
    async (paperId: string, activeToken: string) => {
      setIsLoadingPaper(true);

      try {
        const paper = await getPaper(activeToken, paperId);

        if (selectedPaperIdRef.current !== paperId) {
          return;
        }

        setSelectedPaper(paper);
        setActivePaperId(paper.id);
        syncPaperIntoLibrary(paper);

        if (paper.status === "ready") {
          await loadParsedContent(paper.id, activeToken);
        } else {
          clearParsedContent();
        }
      } catch (error) {
        if (selectedPaperIdRef.current !== paperId) {
          return;
        }

        setPaperPages([]);
        setPaperChunks([]);
        setContentErrorMessage(null);
        setErrorMessage(getUserErrorMessage(error, "Failed to load paper details."));
      } finally {
        if (selectedPaperIdRef.current === paperId) {
          setIsLoadingPaper(false);
        }
      }
    },
    [clearParsedContent, loadParsedContent, setActivePaperId, syncPaperIntoLibrary],
  );

  const loadPapers = useCallback(
    async (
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
          (selectedPaperIdRef.current &&
          response.papers.some((paper) => paper.id === selectedPaperIdRef.current)
            ? selectedPaperIdRef.current
            : response.papers[0]?.id);

        if (nextSelectedId) {
          setActivePaperId(nextSelectedId);
          await loadPaperDetails(nextSelectedId, activeToken);
        } else {
          setSelectedPaper(null);
          setActivePaperId(null);
          clearParsedContent();
        }
      } catch (error) {
        setPapers([]);
        setSelectedPaper(null);
        setActivePaperId(null);
        clearParsedContent();
        setErrorMessage(getUserErrorMessage(error, "Failed to load papers."));
      } finally {
        setIsLoadingLibrary(false);
        setIsRefreshingLibrary(false);
      }
    },
    [clearParsedContent, loadPaperDetails, setActivePaperId],
  );

  useEffect(() => {
    if (!isHydrated || !token) {
      return;
    }

    void loadPapers(token);
  }, [isHydrated, token, loadPapers]);

  useEffect(() => {
    if (
      !token ||
      !selectedPollingPaperId ||
      selectedPollingStatus !== "parsing"
    ) {
      return;
    }

    const paperId = selectedPollingPaperId;
    let isCancelled = false;
    let isPolling = false;

    const pollPaper = async () => {
      if (isCancelled || isPolling || selectedPaperIdRef.current !== paperId) {
        return;
      }

      isPolling = true;
      try {
        const paper = await getPaper(token, paperId);

        if (isCancelled || selectedPaperIdRef.current !== paperId) {
          return;
        }

        setSelectedPaper(paper);
        syncPaperIntoLibrary(paper);

        if (paper.status === "ready") {
          setErrorMessage(null);
          await loadParsedContent(paper.id, token);
        }
      } catch (error) {
        if (isCancelled || selectedPaperIdRef.current !== paperId) {
          return;
        }

        const message = getUserErrorMessage(
          error,
          "Failed to refresh parsing status.",
        );
        setErrorMessage(message);
        setContentErrorMessage(message);
      } finally {
        isPolling = false;
      }
    };

    void pollPaper();
    const intervalId = window.setInterval(() => {
      void pollPaper();
    }, POLL_INTERVAL_MS);

    return () => {
      isCancelled = true;
      window.clearInterval(intervalId);
    };
  }, [
    loadParsedContent,
    selectedPollingPaperId,
    selectedPollingStatus,
    syncPaperIntoLibrary,
    token,
  ]);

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
    setActivePaperId(null);
    clearParsedContent();
    setLibraryLoaded(false);
    setErrorMessage(null);
    setSuccessMessage(null);
  }

  async function handlePaperSelection(paperId: string) {
    if (!token) {
      return;
    }

    setSuccessMessage(null);
    setErrorMessage(null);
    setActivePaperId(paperId);
    setSelectedPaper(null);
    clearParsedContent();
    await loadPaperDetails(paperId, token);
  }

  async function handleFileChange(event: React.ChangeEvent<HTMLInputElement>) {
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
      setActivePaperId(response.paper.id);
      setSelectedPaper(response.paper);
      clearParsedContent();
      setErrorMessage(null);
      setSuccessMessage(
        response.paper.status === "parsing"
          ? `Uploaded ${response.paper.original_filename}. Parsing has started in the background.`
          : `Uploaded ${response.paper.original_filename}. The file is stored, but parsing is not running yet.`,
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
    { name: "parsing", active: selectedPaper?.status === "parsing" },
    { name: "ready", active: selectedPaper?.status === "ready" },
    { name: "selected paper", active: Boolean(selectedPaper) },
    { name: "error", active: Boolean(errorMessage || contentErrorMessage) },
  ];

  const previewPages = paperPages.slice(0, PAGE_PREVIEW_LIMIT);
  const previewChunks = paperChunks.slice(0, CHUNK_PREVIEW_LIMIT);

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
              <p>Protected upload, parsing, pages, and chunks preview.</p>
            </div>
            <div>
              <strong>Data boundary</strong>
              <p>Do not upload sensitive or private documents.</p>
            </div>
            <div>
              <strong>Road ahead</strong>
              <p>Citation-grounded QA comes after retrieval and answer grounding.</p>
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
          <p className="eyebrow">PaperPilot Stage 2B</p>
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
            This stage supports protected upload, background parsing, page
            preview, and chunk preview. It is not full authentication, and it
            does not implement citation-grounded QA yet.
          </p>
        </div>
        <div>
          <strong>Document caution</strong>
          <p>
            Do not upload sensitive documents. Private beta storage and access
            remain intentionally simple at this stage.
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
            <span className="chip">
              {isUploading ? "uploading" : selectedPaper?.status || "ready"}
            </span>
          </div>

          <div className="upload-box">
            <p>
              Stage 2B supports protected upload, parsing, and library-backed
              pages/chunks preview. Parsing runs in the backend worker after
              upload; citation-grounded QA comes later.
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
              <h2>Protected papers from the backend</h2>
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
                Upload the first academic PDF to create a real parsing candidate
                in the private beta library.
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
                <div className="library-card-header">
                  <strong>{paper.original_filename}</strong>
                  <span className={`status-pill status-${paper.status} compact-pill`}>
                    {formatStatusLabel(paper.status)}
                  </span>
                </div>
                <div className="library-meta">
                  <span>{formatTimestamp(paper.created_at)}</span>
                  <span>{formatFileSize(paper.file_size_bytes)}</span>
                  <span className="library-preview-signal">
                    {paper.status === "ready"
                      ? "pages/chunks ready"
                      : paper.status === "parsing"
                        ? "parsing in background"
                        : paper.status === "failed"
                          ? "parse failed"
                          : "upload stored"}
                  </span>
                </div>
              </button>
            ))}
          </div>
        </aside>

        <section className="workspace-panel viewer-panel">
          <div className="panel-heading">
            <div>
              <p className="section-kicker">Center panel</p>
              <h2>Parsing and content preview</h2>
            </div>
            <span className="chip">
              {isLoadingPaper
                ? "loading paper"
                : selectedPaper
                  ? formatStatusLabel(selectedPaper.status)
                  : "no paper"}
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
                    {formatStatusLabel(selectedPaper.status)}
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
                  <div>
                    <span>Pages parsed</span>
                    <strong>
                      {selectedPaper.status === "ready" ? paperPages.length : "Pending"}
                    </strong>
                  </div>
                  <div>
                    <span>Chunks available</span>
                    <strong>
                      {selectedPaper.status === "ready" ? paperChunks.length : "Pending"}
                    </strong>
                  </div>
                </div>
              </div>

              {selectedPaper.status === "parsing" ? (
                <div className="status-card status-parsing-card">
                  <strong>Parsing in progress</strong>
                  <p>
                    PaperPilot is polling the backend every 2 seconds for this
                    paper. Pages and chunks will appear here as soon as the worker
                    finishes parsing.
                  </p>
                </div>
              ) : null}

              {selectedPaper.status === "failed" ? (
                <div className="status-card status-failed-card">
                  <strong>Parsing failed</strong>
                  <p>{selectedPaper.error_message || "The backend reported a parsing failure."}</p>
                </div>
              ) : null}

              {contentErrorMessage ? (
                <div className="status-card status-failed-card">
                  <strong>Content preview unavailable</strong>
                  <p>{contentErrorMessage}</p>
                </div>
              ) : null}

              <div className="metadata-card">
                <p className="section-kicker">Paper metadata</p>
                <dl className="metadata-list">
                  <div>
                    <dt>Status</dt>
                    <dd>{formatStatusLabel(selectedPaper.status)}</dd>
                  </div>
                  <div>
                    <dt>Content type</dt>
                    <dd>{selectedPaper.content_type}</dd>
                  </div>
                  <div>
                    <dt>Current stage</dt>
                    <dd>Protected upload, parsing, pages, and chunks preview only.</dd>
                  </div>
                </dl>
                <details className="debug-card">
                  <summary>Development details</summary>
                  <div className="debug-content">
                    <div>
                      <p className="section-kicker">Paper ID</p>
                      <code>{selectedPaper.id}</code>
                    </div>
                    <div>
                      <p className="section-kicker">Storage path</p>
                      <code>{selectedPaper.storage_path}</code>
                    </div>
                  </div>
                </details>
              </div>

              <div className="viewer-placeholder">
                <div className="viewer-page">
                  <p className="section-kicker">PDF area placeholder</p>
                  <h3>{selectedPaper.original_filename}</h3>
                  <p>
                    Real PDF rendering is still deferred. This reserved area will
                    later show the PDF, page navigation, and citation targets.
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

              {selectedPaper.status === "ready" ? (
                <div className="content-preview-grid">
                  <section className="preview-card">
                    <div className="preview-card-header">
                      <div>
                        <p className="section-kicker">Pages preview</p>
                        <h3>{paperPages.length} parsed pages</h3>
                      </div>
                      <span className="chip muted">
                        {isLoadingContent ? "loading" : `${previewPages.length} shown`}
                      </span>
                    </div>
                    {isLoadingContent ? (
                      <p className="preview-empty">
                        Loading page text previews from the protected parsing API.
                      </p>
                    ) : previewPages.length > 0 ? (
                      <div className="preview-list">
                        {previewPages.map((page) => (
                          <article key={page.id} className="preview-entry">
                            <div className="preview-meta-line">
                              <strong>Page {page.page_number}</strong>
                              <span>{page.char_count} chars</span>
                            </div>
                            <p>{truncatePreview(page.text, 320) || "No extractable text."}</p>
                          </article>
                        ))}
                      </div>
                    ) : (
                      <p className="preview-empty">
                        No parsed page text is available for preview yet.
                      </p>
                    )}
                  </section>

                  <section className="preview-card">
                    <div className="preview-card-header">
                      <div>
                        <p className="section-kicker">Chunks preview</p>
                        <h3>{paperChunks.length} stored chunks</h3>
                      </div>
                      <span className="chip muted">
                        {isLoadingContent ? "loading" : `${previewChunks.length} shown`}
                      </span>
                    </div>
                    {isLoadingContent ? (
                      <p className="preview-empty">
                        Loading page-aware chunk previews from the protected parsing API.
                      </p>
                    ) : previewChunks.length > 0 ? (
                      <div className="preview-list">
                        {previewChunks.map((chunk) => (
                          <article key={chunk.id} className="preview-entry">
                            <div className="preview-meta-line chunk-meta-line">
                              <strong>Chunk {chunk.chunk_index}</strong>
                              <span>
                                pages {chunk.page_start}-{chunk.page_end}
                              </span>
                            </div>
                            <div className="chunk-submeta">
                              <span>{chunk.section || "No section heuristic"}</span>
                              <span>{chunk.char_count} chars</span>
                            </div>
                            <p>{truncatePreview(chunk.text, 340) || "No chunk text available."}</p>
                          </article>
                        ))}
                      </div>
                    ) : (
                      <p className="preview-empty">
                        No stored chunks are available for preview yet.
                      </p>
                    )}
                  </section>
                </div>
              ) : null}
            </div>
          ) : (
            <div className="empty-card tall">
              <strong>No paper selected</strong>
              <p>
                Choose a paper from the library after upload. This center panel
                shows real parsing status now, and it will later host the PDF
                reader, page navigation, and citation targets.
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
            <span className="chip muted">future reading workflow modules</span>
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
              <h3>Coming after content foundation</h3>
              <p>
                Parsing, pages, and chunks are live now. Paper Map generation
                comes after this content foundation is in place.
              </p>
            </div>

            <div className="tab-card">
              <p className="section-kicker">Ask</p>
              <h3>Citation-grounded QA comes later</h3>
              <p>
                This is not generic chat. The Ask tab will open only after
                retrieval and citation-required answer generation are added.
              </p>
            </div>

            <div className="tab-card">
              <p className="section-kicker">Read</p>
              <h3>Pages and chunks are now visible</h3>
              <p>
                The Read flow can already inspect parsed pages and page-aware
                chunks. Guided reading modes come after the current content
                preview slice.
              </p>
            </div>

            <div className="tab-card">
              <p className="section-kicker">Notes</p>
              <h3>Still part of the fixed loop</h3>
              <p>
                Persistent notes and Markdown export are intentionally deferred,
                not removed from the product scope.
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
