"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { AppShell } from "@/components/AppShell";
import { LibrarySidebar } from "@/components/LibrarySidebar";
import { PaperWorkspace } from "@/components/PaperWorkspace";
import { RightWorkspaceTabs } from "@/components/RightWorkspaceTabs";
import { TokenGate } from "@/components/TokenGate";
import {
  ApiClientError,
  askPaperQuestion,
  enqueuePaperEmbeddings,
  getPaper,
  listPaperChunks,
  listPaperPages,
  listPapers,
  uploadPaper,
} from "@/lib/api";
import type {
  Paper,
  PaperChunk,
  PaperPage,
  QAAnswer,
  RetrievalMode,
} from "@/lib/types";

const TOKEN_STORAGE_KEY = "paperpilot.beta_access_token";
const POLL_INTERVAL_MS = 2000;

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
  const tokenRef = useRef<string | null>(null);
  const embeddingRequestIdRef = useRef(0);
  const qaRequestIdRef = useRef(0);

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
  const [qaQuestion, setQaQuestion] = useState("");
  const [qaRetrievalMode, setQaRetrievalMode] = useState<RetrievalMode>("hybrid");
  const [qaTopK, setQaTopK] = useState(5);
  const [isStartingEmbeddings, setIsStartingEmbeddings] = useState(false);
  const [isAsking, setIsAsking] = useState(false);
  const [qaAnswer, setQaAnswer] = useState<QAAnswer | null>(null);
  const [qaErrorMessage, setQaErrorMessage] = useState<string | null>(null);
  const selectedPollingPaperId = selectedPaper?.id ?? null;
  const selectedPollingStatus = selectedPaper?.status ?? null;
  const selectedPollingEmbeddingStatus = selectedPaper?.embedding_status ?? null;

  const setActivePaperId = useCallback((paperId: string | null) => {
    selectedPaperIdRef.current = paperId;
    setSelectedPaperId(paperId);
  }, []);

  const clearParsedContent = useCallback(() => {
    setPaperPages([]);
    setPaperChunks([]);
    setContentErrorMessage(null);
  }, []);

  const invalidateQaRequests = useCallback(() => {
    qaRequestIdRef.current += 1;
  }, []);

  const invalidateEmbeddingRequests = useCallback(() => {
    embeddingRequestIdRef.current += 1;
  }, []);

  const clearQaFeedback = useCallback(() => {
    setQaAnswer(null);
    setQaErrorMessage(null);
    setIsAsking(false);
  }, []);

  const clearEmbeddingFeedback = useCallback(() => {
    setIsStartingEmbeddings(false);
  }, []);

  const cancelCurrentQaFeedback = useCallback(() => {
    invalidateQaRequests();
    clearQaFeedback();
  }, [clearQaFeedback, invalidateQaRequests]);

  const cancelCurrentEmbeddingFeedback = useCallback(() => {
    invalidateEmbeddingRequests();
    clearEmbeddingFeedback();
  }, [clearEmbeddingFeedback, invalidateEmbeddingRequests]);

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

  useEffect(() => {
    tokenRef.current = token;
  }, [token]);

  useEffect(() => {
    cancelCurrentQaFeedback();
    cancelCurrentEmbeddingFeedback();
  }, [selectedPaperId, token, cancelCurrentEmbeddingFeedback, cancelCurrentQaFeedback]);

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
      !(
        selectedPollingStatus === "parsing" ||
        (selectedPollingStatus === "ready" &&
          selectedPollingEmbeddingStatus === "embedding")
      )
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
        setErrorMessage(null);

        if (paper.status === "ready" && selectedPollingStatus !== "ready") {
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
    selectedPollingEmbeddingStatus,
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

  async function handleGenerateEmbeddings() {
    if (!token || !selectedPaper || selectedPaper.status !== "ready") {
      return;
    }

    if (
      selectedPaper.embedding_status === "embedding" ||
      isStartingEmbeddings
    ) {
      return;
    }

    if (
      selectedPaper.embedding_status !== "not_started" &&
      selectedPaper.embedding_status !== "failed"
    ) {
      return;
    }

    const paperId = selectedPaper.id;
    const activeToken = token;
    const requestId = embeddingRequestIdRef.current + 1;
    embeddingRequestIdRef.current = requestId;

    cancelCurrentQaFeedback();
    setIsStartingEmbeddings(true);
    setErrorMessage(null);
    setSuccessMessage(null);

    try {
      const updatedPaper = await enqueuePaperEmbeddings(activeToken, paperId);

      if (
        requestId !== embeddingRequestIdRef.current ||
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setSelectedPaper(updatedPaper);
      syncPaperIntoLibrary(updatedPaper);
      setSuccessMessage(
        `Preparing AI search for ${updatedPaper.original_filename}. Ask opens when embeddings are ready.`,
      );
    } catch (error) {
      if (
        requestId !== embeddingRequestIdRef.current ||
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setErrorMessage(
        getUserErrorMessage(error, "Failed to prepare AI search for this paper."),
      );
    } finally {
      if (
        requestId === embeddingRequestIdRef.current &&
        selectedPaperIdRef.current === paperId &&
        tokenRef.current === activeToken
      ) {
        setIsStartingEmbeddings(false);
      }
    }
  }

  function handleQaQuestionChange(nextQuestion: string) {
    cancelCurrentQaFeedback();
    setQaQuestion(nextQuestion);
  }

  function handleQaRetrievalModeChange(nextMode: RetrievalMode) {
    cancelCurrentQaFeedback();
    setQaRetrievalMode(nextMode);
  }

  function handleQaTopKChange(nextTopK: number) {
    cancelCurrentQaFeedback();
    const normalized = Number.isFinite(nextTopK)
      ? Math.min(Math.max(Math.trunc(nextTopK), 1), 10)
      : 5;
    setQaTopK(normalized);
  }

  function getAskDisabledReason(): string | null {
    if (!token) {
      return "Enter the private beta token to use Ask.";
    }
    if (!selectedPaper) {
      return "Select a paper to start citation-grounded Ask.";
    }
    if (selectedPaper.status === "parsing") {
      return "This PDF is still being parsed. Ask opens after parsing finishes.";
    }
    if (selectedPaper.status === "failed") {
      return (
        selectedPaper.error_message ||
        "Parsing failed for this paper. Ask requires a successfully parsed paper."
      );
    }
    if (selectedPaper.status !== "ready") {
      return "This paper is not ready for grounded QA yet.";
    }
    if (selectedPaper.embedding_status === "embedding" || isStartingEmbeddings) {
      return "AI search is being prepared. Ask opens when embeddings finish.";
    }
    if (selectedPaper.embedding_status === "failed") {
      return (
        selectedPaper.embedding_error_message ||
        "AI search preparation failed. Retry embeddings before asking this paper."
      );
    }
    if (selectedPaper.embedding_status !== "ready") {
      return "Generate embeddings to prepare AI search before asking this paper.";
    }
    if (!qaQuestion.trim()) {
      return "Enter a question to ask the selected paper.";
    }
    return null;
  }

  function getAskReadinessState(): {
    title: string;
    message: string;
    tone: "default" | "progress" | "ready" | "error";
    canGenerateEmbeddings: boolean;
  } {
    if (!token) {
      return {
        title: "Private beta access required",
        message:
          "Enter the private beta token to unlock paper upload, AI search preparation, and Ask.",
        tone: "default",
        canGenerateEmbeddings: false,
      };
    }

    if (!selectedPaper) {
      return {
        title: "Select a paper",
        message:
          "Choose a paper from the library to inspect parsing status, prepare AI search, and ask grounded questions.",
        tone: "default",
        canGenerateEmbeddings: false,
      };
    }

    if (selectedPaper.status === "parsing") {
      return {
        title: "Parsing PDF...",
        message:
          "PaperPilot is still extracting pages and chunks. Ask opens after parsing finishes.",
        tone: "progress",
        canGenerateEmbeddings: false,
      };
    }

    if (selectedPaper.status === "failed") {
      return {
        title: "Parsing failed",
        message:
          selectedPaper.error_message ||
          "This paper could not be parsed, so Ask cannot start yet.",
        tone: "error",
        canGenerateEmbeddings: false,
      };
    }

    if (selectedPaper.status !== "ready") {
      return {
        title: "Paper not ready",
        message: "This paper is not ready for AI search and grounded QA yet.",
        tone: "default",
        canGenerateEmbeddings: false,
      };
    }

    if (selectedPaper.embedding_status === "embedding" || isStartingEmbeddings) {
      return {
        title: "Preparing AI search...",
        message:
          "Embeddings are being generated for this paper. Ask opens as soon as AI search is ready.",
        tone: "progress",
        canGenerateEmbeddings: false,
      };
    }

    if (selectedPaper.embedding_status === "ready") {
      return {
        title: "AI search ready",
        message:
          "This paper is parsed and embedded. Ask can now return grounded answers, citations, and evidence.",
        tone: "ready",
        canGenerateEmbeddings: false,
      };
    }

    if (selectedPaper.embedding_status === "failed") {
      return {
        title: "Embedding failed. Retry.",
        message:
          selectedPaper.embedding_error_message ||
          "AI search could not be prepared for this paper. Retry embeddings to enable Ask.",
        tone: "error",
        canGenerateEmbeddings: true,
      };
    }

    return {
      title: "Parsed. AI search is not ready yet.",
      message:
        "Pages and chunks are available. Generate embeddings to prepare AI search before asking questions.",
      tone: "default",
      canGenerateEmbeddings: true,
    };
  }

  async function handleAskQuestion() {
    if (!token || !selectedPaper) {
      return;
    }

    const disabledReason = getAskDisabledReason();
    if (disabledReason) {
      setQaErrorMessage(disabledReason);
      return;
    }

    const cleanedQuestion = qaQuestion.trim();
    if (!cleanedQuestion) {
      setQaErrorMessage("Enter a question before asking the paper.");
      return;
    }

    const paperId = selectedPaper.id;
    const activeToken = token;
    const requestId = qaRequestIdRef.current + 1;
    qaRequestIdRef.current = requestId;

    setIsAsking(true);
    setQaErrorMessage(null);
    setQaAnswer(null);

    try {
      const answer = await askPaperQuestion(activeToken, paperId, {
        query: cleanedQuestion,
        top_k: qaTopK,
        retrieval_mode: qaRetrievalMode,
      });

      if (
        requestId !== qaRequestIdRef.current ||
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setQaAnswer(answer);
    } catch (error) {
      if (
        requestId !== qaRequestIdRef.current ||
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setQaErrorMessage(
        getUserErrorMessage(error, "Failed to generate a grounded answer."),
      );
    } finally {
      if (
        requestId === qaRequestIdRef.current &&
        selectedPaperIdRef.current === paperId &&
        tokenRef.current === activeToken
      ) {
        setIsAsking(false);
      }
    }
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
    { name: "asking", active: isAsking },
    { name: "selected paper", active: Boolean(selectedPaper) },
    {
      name: "error",
      active: Boolean(errorMessage || contentErrorMessage || qaErrorMessage),
    },
  ];

  if (!isHydrated || !token) {
    return (
      <TokenGate
        isHydrated={isHydrated}
        tokenInput={tokenInput}
        errorMessage={errorMessage}
        onTokenInputChange={setTokenInput}
        onSubmit={handleTokenSubmit}
      />
    );
  }

  return (
    <AppShell
      onChangeToken={handleResetToken}
      errorMessage={errorMessage}
      successMessage={successMessage}
      leftSidebar={
        <LibrarySidebar
          fileInputRef={fileInputRef}
          isUploading={isUploading}
          selectedPaperStatus={selectedPaper?.status ?? null}
          onFileChange={handleFileChange}
          isLoadingLibrary={isLoadingLibrary}
          isRefreshingLibrary={isRefreshingLibrary}
          papers={papers}
          selectedPaperId={selectedPaperId}
          onSelectPaper={(paperId) => void handlePaperSelection(paperId)}
          onRefreshLibrary={() => void handleRefreshLibrary()}
        />
      }
      centerPanel={
        <PaperWorkspace
          selectedPaper={selectedPaper}
          isLoadingPaper={isLoadingPaper}
          isLoadingContent={isLoadingContent}
          contentErrorMessage={contentErrorMessage}
          paperPages={paperPages}
          paperChunks={paperChunks}
        />
      }
      rightSidebar={
        <RightWorkspaceTabs
          currentStates={currentStates}
          selectedPaper={selectedPaper}
          qaQuestion={qaQuestion}
          qaRetrievalMode={qaRetrievalMode}
          qaTopK={qaTopK}
          isAsking={isAsking}
          qaAnswer={qaAnswer}
          qaErrorMessage={qaErrorMessage}
          askDisabledReason={getAskDisabledReason()}
          askReadiness={getAskReadinessState()}
          isStartingEmbeddings={isStartingEmbeddings}
          onQuestionChange={handleQaQuestionChange}
          onRetrievalModeChange={handleQaRetrievalModeChange}
          onTopKChange={handleQaTopKChange}
          onGenerateEmbeddings={() => void handleGenerateEmbeddings()}
          onSubmitQuestion={() => void handleAskQuestion()}
        />
      }
    />
  );
}
