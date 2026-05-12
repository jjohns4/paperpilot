"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { AppShell } from "@/components/AppShell";
import { LibrarySidebar } from "@/components/LibrarySidebar";
import { PaperWorkspace } from "@/components/PaperWorkspace";
import { RightWorkspaceTabs } from "@/components/RightWorkspaceTabs";
import { TokenGate } from "@/components/TokenGate";
import {
  ApiClientError,
  appendPaperNote,
  askPaperQuestion,
  clearQaHistory,
  createAgentTask,
  deletePaper,
  enqueuePaperEmbeddings,
  exportPaperMarkdown,
  generatePaperMap,
  getPaper,
  getPaperFileBlob,
  getPaperMap,
  getPaperNote,
  getQaHistory,
  listAgentTasks,
  listPaperChunks,
  listPaperPages,
  listPapers,
  updatePaperNote,
  uploadPaper,
} from "@/lib/api";
import {
  formatEmbeddingStatusLabel,
  getPaperDisplayTitle,
} from "@/lib/format";
import type {
  AgentTask,
  Citation,
  Paper,
  PaperChunk,
  PaperMapCitation,
  PaperMapResponse,
  PaperMapSection,
  PaperPage,
  QAAnswer,
  QAInteraction,
} from "@/lib/types";
import type { RightTab } from "@/components/RightWorkspaceTabs";

const TOKEN_STORAGE_KEY = "paperpilot.beta_access_token";
const POLL_INTERVAL_MS = 2000;
type AgentCitationItem = {
  citation_id: string;
  page_start: number;
  page_end: number;
  page_label?: string | null;
  section: string | null;
  quote_preview: string;
};

type FocusedCitation = {
  source: "qa" | "paper-map" | "agent";
  citation: Citation | PaperMapCitation | AgentCitationItem;
};

type CenterView = "paper-map" | "pdf";

const AGENT_POLL_INTERVAL_MS = 3000;

function getUserErrorMessage(error: unknown, fallback: string): string {
  if (error instanceof ApiClientError) {
    if (error.code === "invalid_beta_access_token") {
      return "访问令牌无效，请重新输入后再试。";
    }
    if (error.code === "database_unavailable") {
      return "后端数据服务暂不可用，请稍后再试。";
    }
    if (error.code === "beta_access_not_configured") {
      return "后端尚未配置访问令牌。";
    }
    if (error.code === "paper_file_not_found") {
      return "论文原文文件暂不可用。";
    }
    if (error.code === "paper_not_found") {
      return "论文不存在或已删除。";
    }
    return fallback;
  }
  if (error instanceof Error) {
    const normalized = error.message.toLowerCase();
    if (
      normalized.includes("failed to fetch") ||
      normalized.includes("networkerror") ||
      normalized.includes("network error")
    ) {
      return "无法连接后端服务，请确认 PaperPilot API 已启动。";
    }
    return fallback;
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
  const qaHistoryRequestIdRef = useRef(0);
  const paperMapRequestIdRef = useRef(0);
  const paperPdfRequestIdRef = useRef(0);
  const noteRequestIdRef = useRef(0);
  const agentRequestIdRef = useRef(0);
  const paperPdfObjectUrlRef = useRef<string | null>(null);
  const centerViewManualOverrideRef = useRef(false);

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
  const [deletingPaperId, setDeletingPaperId] = useState<string | null>(null);
  const [isStartingEmbeddings, setIsStartingEmbeddings] = useState(false);
  const [isAsking, setIsAsking] = useState(false);
  const [pendingQaQuestion, setPendingQaQuestion] = useState<string | null>(null);
  const [qaHistory, setQaHistory] = useState<QAInteraction[]>([]);
  const [isLoadingQaHistory, setIsLoadingQaHistory] = useState(false);
  const [isClearingQaHistory, setIsClearingQaHistory] = useState(false);
  const [qaErrorMessage, setQaErrorMessage] = useState<string | null>(null);
  const [activeCitation, setActiveCitation] = useState<FocusedCitation | null>(null);
  const [centerView, setCenterView] = useState<CenterView>("pdf");
  const [paperMap, setPaperMap] = useState<PaperMapResponse | null>(null);
  const [isPaperMapLoading, setIsPaperMapLoading] = useState(false);
  const [isGeneratingPaperMap, setIsGeneratingPaperMap] = useState(false);
  const [paperMapErrorMessage, setPaperMapErrorMessage] = useState<string | null>(
    null,
  );
  const [paperMapNotGenerated, setPaperMapNotGenerated] = useState(false);
  const [paperPdfUrl, setPaperPdfUrl] = useState<string | null>(null);
  const [isLoadingPaperPdf, setIsLoadingPaperPdf] = useState(false);
  const [paperPdfErrorMessage, setPaperPdfErrorMessage] = useState<string | null>(
    null,
  );
  const [noteContent, setNoteContent] = useState("");
  const [noteSavedContent, setNoteSavedContent] = useState("");
  const [isLoadingNote, setIsLoadingNote] = useState(false);
  const [isSavingNote, setIsSavingNote] = useState(false);
  const [noteSaveStatus, setNoteSaveStatus] = useState<"idle" | "saved" | "saving" | "error">("idle");
  const [noteErrorMessage, setNoteErrorMessage] = useState<string | null>(null);
  const [isExporting, setIsExporting] = useState(false);
  const [agentTasks, setAgentTasks] = useState<AgentTask[]>([]);
  const [isLoadingAgentTasks, setIsLoadingAgentTasks] = useState(false);
  const [isCreatingAgentTask, setIsCreatingAgentTask] = useState(false);
  const [agentErrorMessage, setAgentErrorMessage] = useState<string | null>(null);
  const [rightTab, setRightTab] = useState<RightTab>("ask");
  const selectedPollingPaperId = selectedPaper?.id ?? null;
  const selectedPollingStatus = selectedPaper?.status ?? null;
  const selectedPollingEmbeddingStatus = selectedPaper?.embedding_status ?? null;
  const selectedPaperMapPaperId = selectedPaper?.id ?? null;
  const selectedPaperMapStatus = selectedPaper?.status ?? null;
  const selectedPaperMapEmbeddingStatus = selectedPaper?.embedding_status ?? null;
  const qaRetrievalMode = "hybrid" as const;
  const qaTopK = 5;

  const setActivePaperId = useCallback((paperId: string | null) => {
    selectedPaperIdRef.current = paperId;
    setSelectedPaperId(paperId);
  }, []);

  const clearParsedContent = useCallback(() => {
    setPaperPages([]);
    setPaperChunks([]);
    setContentErrorMessage(null);
  }, []);

  const clearPaperPdfFeedback = useCallback(() => {
    if (paperPdfObjectUrlRef.current) {
      window.URL.revokeObjectURL(paperPdfObjectUrlRef.current);
      paperPdfObjectUrlRef.current = null;
    }
    setPaperPdfUrl(null);
    setPaperPdfErrorMessage(null);
    setIsLoadingPaperPdf(false);
  }, []);

  const invalidateQaRequests = useCallback(() => {
    qaRequestIdRef.current += 1;
  }, []);

  const invalidateQaHistoryRequests = useCallback(() => {
    qaHistoryRequestIdRef.current += 1;
  }, []);

  const invalidateEmbeddingRequests = useCallback(() => {
    embeddingRequestIdRef.current += 1;
  }, []);

  const invalidatePaperMapRequests = useCallback(() => {
    paperMapRequestIdRef.current += 1;
  }, []);

  const clearQaFeedback = useCallback(() => {
    setPendingQaQuestion(null);
    setQaErrorMessage(null);
    setIsLoadingQaHistory(false);
    setIsClearingQaHistory(false);
    setIsAsking(false);
  }, []);

  const clearQaHistoryState = useCallback(() => {
    setQaHistory([]);
  }, []);

  const clearEmbeddingFeedback = useCallback(() => {
    setIsStartingEmbeddings(false);
  }, []);

  const clearPaperMapFeedback = useCallback(() => {
    setPaperMap(null);
    setIsPaperMapLoading(false);
    setIsGeneratingPaperMap(false);
    setPaperMapErrorMessage(null);
    setPaperMapNotGenerated(false);
  }, []);

  const clearNoteFeedback = useCallback(() => {
    setNoteContent("");
    setNoteSavedContent("");
    setIsLoadingNote(false);
    setIsSavingNote(false);
    setNoteSaveStatus("idle");
    setNoteErrorMessage(null);
    setIsExporting(false);
  }, []);

  const cancelCurrentNoteFeedback = useCallback(() => {
    noteRequestIdRef.current += 1;
    clearNoteFeedback();
  }, [clearNoteFeedback]);

  const clearAgentFeedback = useCallback(() => {
    setAgentTasks([]);
    setIsLoadingAgentTasks(false);
    setIsCreatingAgentTask(false);
    setAgentErrorMessage(null);
  }, []);

  const cancelCurrentAgentFeedback = useCallback(() => {
    agentRequestIdRef.current += 1;
    clearAgentFeedback();
  }, [clearAgentFeedback]);

  const setCenterViewByUser = useCallback((view: CenterView) => {
    centerViewManualOverrideRef.current = true;
    setCenterView(view);
  }, []);

  const cancelCurrentQaFeedback = useCallback(() => {
    invalidateQaRequests();
    invalidateQaHistoryRequests();
    clearQaFeedback();
  }, [clearQaFeedback, invalidateQaHistoryRequests, invalidateQaRequests]);

  const cancelCurrentEmbeddingFeedback = useCallback(() => {
    invalidateEmbeddingRequests();
    clearEmbeddingFeedback();
  }, [clearEmbeddingFeedback, invalidateEmbeddingRequests]);

  const cancelCurrentPaperMapFeedback = useCallback(() => {
    invalidatePaperMapRequests();
    clearPaperMapFeedback();
  }, [clearPaperMapFeedback, invalidatePaperMapRequests]);

  const cancelCurrentPaperPdfFeedback = useCallback(() => {
    paperPdfRequestIdRef.current += 1;
    clearPaperPdfFeedback();
  }, [clearPaperPdfFeedback]);

  const clearSelectedPaperWorkspaceState = useCallback(() => {
    setSelectedPaper(null);
    setActivePaperId(null);
    setActiveCitation(null);
    centerViewManualOverrideRef.current = false;
    setCenterView("pdf");
    clearParsedContent();
    setQaQuestion("");
    clearQaHistoryState();
    cancelCurrentQaFeedback();
    cancelCurrentEmbeddingFeedback();
    cancelCurrentPaperMapFeedback();
    cancelCurrentPaperPdfFeedback();
    cancelCurrentNoteFeedback();
    cancelCurrentAgentFeedback();
    setRightTab("ask");
  }, [
    cancelCurrentAgentFeedback,
    cancelCurrentEmbeddingFeedback,
    cancelCurrentNoteFeedback,
    cancelCurrentPaperMapFeedback,
    cancelCurrentQaFeedback,
    cancelCurrentPaperPdfFeedback,
    clearParsedContent,
    clearQaHistoryState,
    setActivePaperId,
  ]);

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
    setActiveCitation(null);
    centerViewManualOverrideRef.current = false;
    setCenterView("pdf");
    clearQaHistoryState();
    cancelCurrentQaFeedback();
    cancelCurrentEmbeddingFeedback();
    cancelCurrentPaperMapFeedback();
    cancelCurrentPaperPdfFeedback();
    cancelCurrentNoteFeedback();
    cancelCurrentAgentFeedback();
    setRightTab("ask");
  }, [
    cancelCurrentAgentFeedback,
    clearQaHistoryState,
    selectedPaperId,
    token,
    cancelCurrentEmbeddingFeedback,
    cancelCurrentNoteFeedback,
    cancelCurrentPaperMapFeedback,
    cancelCurrentQaFeedback,
    cancelCurrentPaperPdfFeedback,
  ]);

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
          getUserErrorMessage(error, "加载论文内容失败，请稍后重试。"),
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
        setErrorMessage(getUserErrorMessage(error, "加载论文详情失败。"));
      } finally {
        if (selectedPaperIdRef.current === paperId) {
          setIsLoadingPaper(false);
        }
      }
    },
    [clearParsedContent, loadParsedContent, setActivePaperId, syncPaperIntoLibrary],
  );

  const loadExistingPaperMap = useCallback(
    async (paperId: string, activeToken: string) => {
      const requestId = paperMapRequestIdRef.current + 1;
      paperMapRequestIdRef.current = requestId;
      setIsPaperMapLoading(true);
      setPaperMapErrorMessage(null);
      setPaperMapNotGenerated(false);

      try {
        const response = await getPaperMap(activeToken, paperId);

        if (
          requestId !== paperMapRequestIdRef.current ||
          selectedPaperIdRef.current !== paperId ||
          tokenRef.current !== activeToken
        ) {
          return;
        }

        setPaperMap(response);
        setPaperMapNotGenerated(false);
        if (
          response.status === "generated" &&
          !centerViewManualOverrideRef.current
        ) {
          setCenterView("paper-map");
        }
      } catch (error) {
        if (
          requestId !== paperMapRequestIdRef.current ||
          selectedPaperIdRef.current !== paperId ||
          tokenRef.current !== activeToken
        ) {
          return;
        }

        if (
          error instanceof ApiClientError &&
          error.code === "paper_map_not_found"
        ) {
          setPaperMap(null);
          setPaperMapNotGenerated(true);
          setPaperMapErrorMessage(null);
          return;
        }

        setPaperMap(null);
        setPaperMapNotGenerated(false);
        setPaperMapErrorMessage(
          getUserErrorMessage(error, "加载论文地图失败。"),
        );
      } finally {
        if (
          requestId === paperMapRequestIdRef.current &&
          selectedPaperIdRef.current === paperId &&
          tokenRef.current === activeToken
        ) {
          setIsPaperMapLoading(false);
        }
      }
    },
    [],
  );

  const loadPaperPdf = useCallback(
    async (paperId: string, activeToken: string) => {
      cancelCurrentPaperPdfFeedback();

      const requestId = paperPdfRequestIdRef.current + 1;
      paperPdfRequestIdRef.current = requestId;

      setIsLoadingPaperPdf(true);
      setPaperPdfErrorMessage(null);

      try {
        const blob = await getPaperFileBlob(activeToken, paperId);

        if (
          requestId !== paperPdfRequestIdRef.current ||
          selectedPaperIdRef.current !== paperId ||
          tokenRef.current !== activeToken
        ) {
          return;
        }

        const nextUrl = window.URL.createObjectURL(blob);
        if (paperPdfObjectUrlRef.current) {
          window.URL.revokeObjectURL(paperPdfObjectUrlRef.current);
        }
        paperPdfObjectUrlRef.current = nextUrl;
        setPaperPdfUrl(nextUrl);
      } catch (error) {
        if (
          requestId !== paperPdfRequestIdRef.current ||
          selectedPaperIdRef.current !== paperId ||
          tokenRef.current !== activeToken
        ) {
          return;
        }

        if (paperPdfObjectUrlRef.current) {
          window.URL.revokeObjectURL(paperPdfObjectUrlRef.current);
          paperPdfObjectUrlRef.current = null;
        }
        setPaperPdfUrl(null);
        setPaperPdfErrorMessage(
          getUserErrorMessage(error, "原文 PDF 加载失败，请稍后重试。"),
        );
      } finally {
        if (
          requestId === paperPdfRequestIdRef.current &&
          selectedPaperIdRef.current === paperId &&
          tokenRef.current === activeToken
        ) {
          setIsLoadingPaperPdf(false);
        }
      }
    },
    [cancelCurrentPaperPdfFeedback],
  );

  useEffect(() => {
    return () => {
      if (paperPdfObjectUrlRef.current) {
        window.URL.revokeObjectURL(paperPdfObjectUrlRef.current);
        paperPdfObjectUrlRef.current = null;
      }
    };
  }, []);

  const buildQaInteractionFromAnswer = useCallback((answer: QAAnswer): QAInteraction => {
    return {
      id: answer.interaction_id || `qa-${Date.now()}`,
      paper_id: answer.paper_id,
      question: answer.query,
      answer: answer.answer,
      status: answer.unsupported ? "unsupported" : "answered",
      error_code: answer.reason_code,
      error_message: null,
      citations: answer.citations,
      evidence: answer.evidence_chunks,
      created_at: answer.created_at || new Date().toISOString(),
    };
  }, []);

  const loadQaHistory = useCallback(
    async (paperId: string, activeToken: string) => {
      const requestId = qaHistoryRequestIdRef.current + 1;
      qaHistoryRequestIdRef.current = requestId;
      setIsLoadingQaHistory(true);

      try {
        const response = await getQaHistory(activeToken, paperId);

        if (
          requestId !== qaHistoryRequestIdRef.current ||
          selectedPaperIdRef.current !== paperId ||
          tokenRef.current !== activeToken
        ) {
          return;
        }

        setQaHistory(response.interactions);
      } catch (error) {
        if (
          requestId !== qaHistoryRequestIdRef.current ||
          selectedPaperIdRef.current !== paperId ||
          tokenRef.current !== activeToken
        ) {
          return;
        }

        setQaErrorMessage(
          getUserErrorMessage(error, "加载问答记录失败，请稍后重试。"),
        );
      } finally {
        if (
          requestId === qaHistoryRequestIdRef.current &&
          selectedPaperIdRef.current === paperId &&
          tokenRef.current === activeToken
        ) {
          setIsLoadingQaHistory(false);
        }
      }
    },
    [],
  );

  const loadNote = useCallback(
    async (paperId: string, activeToken: string) => {
      const requestId = noteRequestIdRef.current + 1;
      noteRequestIdRef.current = requestId;
      setIsLoadingNote(true);
      setNoteErrorMessage(null);

      try {
        const response = await getPaperNote(activeToken, paperId);

        if (
          requestId !== noteRequestIdRef.current ||
          selectedPaperIdRef.current !== paperId ||
          tokenRef.current !== activeToken
        ) {
          return;
        }

        setNoteContent(response.content_markdown);
        setNoteSavedContent(response.content_markdown);
      } catch (error) {
        if (
          requestId !== noteRequestIdRef.current ||
          selectedPaperIdRef.current !== paperId ||
          tokenRef.current !== activeToken
        ) {
          return;
        }

        setNoteErrorMessage(
          getUserErrorMessage(error, "加载笔记失败，请稍后重试。"),
        );
      } finally {
        if (
          requestId === noteRequestIdRef.current &&
          selectedPaperIdRef.current === paperId &&
          tokenRef.current === activeToken
        ) {
          setIsLoadingNote(false);
        }
      }
    },
    [],
  );

  const loadAgentTasks = useCallback(
    async (paperId: string, activeToken: string) => {
      const requestId = agentRequestIdRef.current + 1;
      agentRequestIdRef.current = requestId;
      setIsLoadingAgentTasks(true);
      setAgentErrorMessage(null);

      try {
        const response = await listAgentTasks(activeToken, paperId);

        if (
          requestId !== agentRequestIdRef.current ||
          selectedPaperIdRef.current !== paperId ||
          tokenRef.current !== activeToken
        ) {
          return;
        }

        setAgentTasks(response.tasks);
      } catch (error) {
        if (
          requestId !== agentRequestIdRef.current ||
          selectedPaperIdRef.current !== paperId ||
          tokenRef.current !== activeToken
        ) {
          return;
        }

        setAgentErrorMessage(
          getUserErrorMessage(error, "加载精读任务失败，请稍后重试。"),
        );
      } finally {
        if (
          requestId === agentRequestIdRef.current &&
          selectedPaperIdRef.current === paperId &&
          tokenRef.current === activeToken
        ) {
          setIsLoadingAgentTasks(false);
        }
      }
    },
    [],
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
          clearSelectedPaperWorkspaceState();
        }
      } catch (error) {
        setPapers([]);
        clearSelectedPaperWorkspaceState();
        setErrorMessage(getUserErrorMessage(error, "加载论文列表失败。"));
      } finally {
        setIsLoadingLibrary(false);
        setIsRefreshingLibrary(false);
      }
    },
    [clearSelectedPaperWorkspaceState, loadPaperDetails, setActivePaperId],
  );

  useEffect(() => {
    if (!isHydrated || !token) {
      return;
    }

    void loadPapers(token);
  }, [isHydrated, token, loadPapers]);

  useEffect(() => {
    if (!token || !selectedPaperId) {
      return;
    }

    void loadQaHistory(selectedPaperId, token);
    void loadNote(selectedPaperId, token);
  }, [loadNote, loadQaHistory, selectedPaperId, token]);

  useEffect(() => {
    if (
      !token ||
      !selectedPaperId ||
      selectedPaper?.status !== "ready" ||
      selectedPaper?.embedding_status !== "ready"
    ) {
      return;
    }

    void loadAgentTasks(selectedPaperId, token);
  }, [loadAgentTasks, selectedPaper?.status, selectedPaper?.embedding_status, selectedPaperId, token]);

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
          "刷新论文状态失败。",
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

  useEffect(() => {
    if (!token || !selectedPaperMapPaperId) {
      return;
    }

    if (
      selectedPaperMapStatus !== "ready" ||
      selectedPaperMapEmbeddingStatus !== "ready"
    ) {
      return;
    }

    if (
      paperMap ||
      paperMapNotGenerated ||
      isPaperMapLoading ||
      isGeneratingPaperMap
    ) {
      return;
    }

    void loadExistingPaperMap(selectedPaperMapPaperId, token);
  }, [
    isGeneratingPaperMap,
    isPaperMapLoading,
    loadExistingPaperMap,
    paperMap,
    paperMapNotGenerated,
    selectedPaperMapEmbeddingStatus,
    selectedPaperMapPaperId,
      selectedPaperMapStatus,
      token,
  ]);

  useEffect(() => {
    if (!token || !selectedPaperId) {
      return;
    }

    const hasActiveTask = agentTasks.some(
      (t) => t.status === "queued" || t.status === "running",
    );
    if (!hasActiveTask) {
      return;
    }

    const paperId = selectedPaperId;
    let isCancelled = false;

    const pollAgentTasks = async () => {
      if (isCancelled || selectedPaperIdRef.current !== paperId) {
        return;
      }

      try {
        const response = await listAgentTasks(token, paperId);

        if (
          isCancelled ||
          selectedPaperIdRef.current !== paperId ||
          tokenRef.current !== token
        ) {
          return;
        }

        setAgentTasks(response.tasks);
      } catch {
        // Silently continue polling on transient errors.
      }
    };

    const intervalId = window.setInterval(() => {
      void pollAgentTasks();
    }, AGENT_POLL_INTERVAL_MS);

    return () => {
      isCancelled = true;
      window.clearInterval(intervalId);
    };
  }, [agentTasks, selectedPaperId, token]);

  useEffect(() => {
    if (!token || !selectedPaperId) {
      cancelCurrentPaperPdfFeedback();
      return;
    }

    void loadPaperPdf(selectedPaperId, token);
  }, [cancelCurrentPaperPdfFeedback, loadPaperPdf, selectedPaperId, token]);

  useEffect(() => {
    if (!selectedPaper) {
      return;
    }

    if (!centerViewManualOverrideRef.current) {
      if (
        paperMap?.status === "generated" &&
        selectedPaper.status === "ready" &&
        selectedPaper.embedding_status === "ready"
      ) {
        setCenterView("paper-map");
      } else {
        setCenterView("pdf");
      }
    }
  }, [paperMap?.status, selectedPaper]);

  function handleTokenSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const cleanedToken = tokenInput.trim();

    if (!cleanedToken) {
      setErrorMessage("请输入访问令牌后继续。");
      return;
    }

    window.localStorage.setItem(TOKEN_STORAGE_KEY, cleanedToken);
    setToken(cleanedToken);
    setErrorMessage(null);
    setSuccessMessage("访问令牌已保存在当前浏览器。");
  }

  function handleResetToken() {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
    setToken(null);
    setTokenInput("");
    setPapers([]);
    clearSelectedPaperWorkspaceState();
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
    clearSelectedPaperWorkspaceState();
    setActivePaperId(paperId);
    await loadPaperDetails(paperId, token);
  }

  async function handleFileChange(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];

    if (!file || !token) {
      return;
    }

    setSuccessMessage(null);

    if (!isPdfUploadCandidate(file)) {
      setErrorMessage("当前仅支持上传 PDF 文件。");
      event.target.value = "";
      return;
    }

    setIsUploading(true);
    setErrorMessage(null);

    try {
      const response = await uploadPaper(token, file);
      clearSelectedPaperWorkspaceState();
      setActivePaperId(response.paper.id);
      setSelectedPaper(response.paper);
      setErrorMessage(null);
      setSuccessMessage(
        response.paper.status === "parsing"
          ? `已上传 ${response.paper.original_filename}，正在后台解析。`
          : `已上传 ${response.paper.original_filename}。`,
      );
      await loadPapers(token, response.paper.id);
    } catch (error) {
      setErrorMessage(
        getUserErrorMessage(error, "上传失败，请检查文件格式或稍后重试。"),
      );
    } finally {
      setIsUploading(false);
      event.target.value = "";
    }
  }

  async function handleDeletePaper(paperId: string) {
    if (!token || deletingPaperId) {
      return;
    }

    const targetPaper =
      papers.find((paper) => paper.id === paperId) ??
      (selectedPaper?.id === paperId ? selectedPaper : null);

    if (!targetPaper) {
      setErrorMessage("论文不存在或已删除。");
      return;
    }

    const confirmed = window.confirm("确定删除这篇论文吗？删除后不可恢复。");
    if (!confirmed) {
      return;
    }

    const isDeletingSelectedPaper = selectedPaperIdRef.current === paperId;
    setDeletingPaperId(paperId);
    setErrorMessage(null);
    setSuccessMessage(null);

    try {
      await deletePaper(token, paperId);
      setPapers((currentPapers) =>
        currentPapers.filter((paper) => paper.id !== paperId),
      );

      if (isDeletingSelectedPaper) {
        clearSelectedPaperWorkspaceState();
      }

      setSuccessMessage(`已删除《${getPaperDisplayTitle(targetPaper)}》。`);
    } catch (error) {
      setErrorMessage(
        getUserErrorMessage(error, "删除失败，请稍后重试。"),
      );
    } finally {
      setDeletingPaperId(null);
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
        `正在为 ${updatedPaper.original_filename} 准备 AI 检索。`,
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
        getUserErrorMessage(error, "AI 检索准备失败，请稍后重试。"),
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

  async function handleGeneratePaperMap() {
    if (!token || !selectedPaper || selectedPaper.status !== "ready") {
      return;
    }

    if (selectedPaper.embedding_status !== "ready") {
      setPaperMapErrorMessage(
        "AI 检索尚未准备完成。",
      );
      return;
    }

    const paperId = selectedPaper.id;
    const activeToken = token;
    const requestId = paperMapRequestIdRef.current + 1;
    paperMapRequestIdRef.current = requestId;

    setIsGeneratingPaperMap(true);
    setPaperMapErrorMessage(null);
    setPaperMapNotGenerated(false);
    setSuccessMessage(null);

    try {
      const response = await generatePaperMap(activeToken, paperId);

      if (
        requestId !== paperMapRequestIdRef.current ||
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setPaperMap(response);
      if (response.status === "generated") {
        centerViewManualOverrideRef.current = true;
        setCenterView("paper-map");
      }
      setSuccessMessage(
        response.status === "generated"
          ? "论文地图已生成。"
          : "论文地图生成失败，当前证据不足。",
      );
    } catch (error) {
      if (
        requestId !== paperMapRequestIdRef.current ||
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setPaperMapErrorMessage(
        getUserErrorMessage(error, "论文地图生成失败，可以重试。"),
      );
    } finally {
      if (
        requestId === paperMapRequestIdRef.current &&
        selectedPaperIdRef.current === paperId &&
        tokenRef.current === activeToken
      ) {
        setIsGeneratingPaperMap(false);
      }
    }
  }

  function handleQaQuestionChange(nextQuestion: string) {
    setQaErrorMessage(null);
    setQaQuestion(nextQuestion);
  }

  function handleSelectCitation(
    citation: Citation | PaperMapCitation | AgentCitationItem,
    source: FocusedCitation["source"],
  ) {
    setActiveCitation({
      source,
      citation,
    });
    centerViewManualOverrideRef.current = true;
    setCenterView("pdf");
  }

  function getAskDisabledReason(): string | null {
    if (!token) {
      return "请先输入访问令牌。";
    }
    if (!selectedPaper) {
      return "请先选择论文。";
    }
    if (selectedPaper.status === "parsing") {
      return "论文仍在解析，完成后可提问。";
    }
    if (selectedPaper.status === "failed") {
      return (
        selectedPaper.error_message ||
        "论文解析失败，暂时无法提问。"
      );
    }
    if (selectedPaper.status !== "ready") {
      return "当前论文暂不可提问。";
    }
    if (selectedPaper.embedding_status === "embedding" || isStartingEmbeddings) {
      return "AI 检索尚未准备完成。";
    }
    if (selectedPaper.embedding_status === "failed") {
      return (
        selectedPaper.embedding_error_message ||
        "AI 检索准备失败，请重新准备后再提问。"
      );
    }
    if (selectedPaper.embedding_status !== "ready") {
      return "AI 检索尚未准备完成。";
    }
    if (isAsking) {
      return null;
    }
    if (!qaQuestion.trim()) {
      return "请输入问题。";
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
        title: "需要访问令牌",
        message: "输入访问令牌后即可使用上传、提问与论文地图。",
        tone: "default",
        canGenerateEmbeddings: false,
      };
    }

    if (!selectedPaper) {
      return {
        title: "请先选择论文",
        message: "从左侧论文库选择一篇论文，或先上传 PDF。",
        tone: "default",
        canGenerateEmbeddings: false,
      };
    }

    if (selectedPaper.status === "parsing") {
      return {
        title: "正在解析论文",
        message: "解析完成后即可使用 AI 阅读助手。",
        tone: "progress",
        canGenerateEmbeddings: false,
      };
    }

    if (selectedPaper.status === "failed") {
      return {
        title: "论文解析失败",
        message:
          selectedPaper.error_message ||
          "当前论文暂时无法解析。",
        tone: "error",
        canGenerateEmbeddings: false,
      };
    }

    if (selectedPaper.status !== "ready") {
      return {
        title: "论文尚未就绪",
        message: "请等待论文准备完成。",
        tone: "default",
        canGenerateEmbeddings: false,
      };
    }

    if (selectedPaper.embedding_status === "embedding" || isStartingEmbeddings) {
      return {
        title: "正在准备 AI 检索",
        message: "完成后即可提问并生成论文地图。",
        tone: "progress",
        canGenerateEmbeddings: false,
      };
    }

    if (selectedPaper.embedding_status === "ready") {
      return {
        title: "AI 就绪",
        message: "现在可以开始提问或生成论文地图。",
        tone: "ready",
        canGenerateEmbeddings: false,
      };
    }

    if (selectedPaper.embedding_status === "failed") {
      return {
        title: "AI 检索准备失败",
        message:
          selectedPaper.embedding_error_message ||
          "请重新准备 AI 检索。",
        tone: "error",
        canGenerateEmbeddings: true,
      };
    }

    return {
      title: "论文已解析",
      message: "准备 AI 检索后即可提问与生成论文地图。",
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
      setQaErrorMessage("请输入问题后再提交。");
      return;
    }

    const paperId = selectedPaper.id;
    const activeToken = token;
    invalidateQaHistoryRequests();
    const requestId = qaRequestIdRef.current + 1;
    qaRequestIdRef.current = requestId;

    setIsAsking(true);
    setPendingQaQuestion(cleanedQuestion);
    setQaErrorMessage(null);
    setQaQuestion("");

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

      setQaHistory((currentHistory) => [
        ...currentHistory,
        buildQaInteractionFromAnswer(answer),
      ]);
    } catch (error) {
      if (
        requestId !== qaRequestIdRef.current ||
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setQaErrorMessage(
        getUserErrorMessage(error, "提问失败，请稍后重试。"),
      );
      await loadQaHistory(paperId, activeToken);
    } finally {
      if (
        requestId === qaRequestIdRef.current &&
        selectedPaperIdRef.current === paperId &&
        tokenRef.current === activeToken
      ) {
        setIsAsking(false);
        setPendingQaQuestion(null);
      }
    }
  }

  async function handleClearQaHistory() {
    if (!token || !selectedPaper || isClearingQaHistory) {
      return;
    }

    const paperId = selectedPaper.id;
    const activeToken = token;
    const requestId = qaHistoryRequestIdRef.current + 1;
    qaHistoryRequestIdRef.current = requestId;

    setIsClearingQaHistory(true);
    setQaErrorMessage(null);

    try {
      const response = await clearQaHistory(activeToken, paperId);

      if (
        requestId !== qaHistoryRequestIdRef.current ||
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setQaHistory([]);
      setSuccessMessage(response.message);
    } catch (error) {
      if (
        requestId !== qaHistoryRequestIdRef.current ||
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setQaErrorMessage(
        getUserErrorMessage(error, "清空问答记录失败，请稍后重试。"),
      );
    } finally {
      if (
        requestId === qaHistoryRequestIdRef.current &&
        selectedPaperIdRef.current === paperId &&
        tokenRef.current === activeToken
      ) {
        setIsClearingQaHistory(false);
      }
    }
  }

  async function handleSaveNote() {
    if (!token || !selectedPaper || isSavingNote) {
      return;
    }

    const paperId = selectedPaper.id;
    const activeToken = token;
    setIsSavingNote(true);
    setNoteSaveStatus("saving");
    setNoteErrorMessage(null);

    try {
      const response = await updatePaperNote(activeToken, paperId, noteContent);

      if (
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setNoteSavedContent(response.content_markdown);
      setNoteContent(response.content_markdown);
      setNoteSaveStatus("saved");
    } catch (error) {
      if (
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setNoteSaveStatus("error");
      setNoteErrorMessage(
        getUserErrorMessage(error, "保存笔记失败，请稍后重试。"),
      );
    } finally {
      if (
        selectedPaperIdRef.current === paperId &&
        tokenRef.current === activeToken
      ) {
        setIsSavingNote(false);
      }
    }
  }

  async function handleAddQaToNote(interaction: QAInteraction) {
    if (!token || !selectedPaper) {
      return;
    }

    const paperId = selectedPaper.id;
    const activeToken = token;

    const citationLines = interaction.citations
      .map((c) => `- ${c.page_label}`)
      .join("\n");
    const contentMarkdown = `**问题：** ${interaction.question}\n\n**回答：** ${interaction.answer}${citationLines ? `\n\n**引用来源：**\n${citationLines}` : ""}`;

    try {
      const response = await appendPaperNote(activeToken, paperId, null, contentMarkdown);

      if (
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setNoteContent(response.content_markdown);
      setNoteSavedContent(response.content_markdown);
      setNoteSaveStatus("saved");
      setSuccessMessage("已加入笔记。");
    } catch (error) {
      if (
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setNoteErrorMessage(
        getUserErrorMessage(error, "加入笔记失败，请稍后重试。"),
      );
    }
  }

  function translateSectionTitleForNote(title: string): string {
    const normalized = title.trim().toLowerCase();
    if (normalized === "one-sentence summary" || normalized === "one sentence summary" || normalized === "summary") return "一句话总结";
    if (normalized === "research problem") return "研究问题";
    if (normalized === "contributions") return "核心贡献";
    if (normalized === "method pipeline") return "方法流程";
    if (normalized === "experiments" || normalized === "experiments and findings" || normalized === "experiment results") return "实验与结论";
    if (normalized === "limitations" || normalized === "limitations and uncertainties") return "局限性与不确定点";
    if (normalized === "suggested reading path" || normalized === "suggested reading" || normalized === "reading suggestions") return "阅读建议";
    if (normalized === "key terms" || normalized === "keywords") return "关键术语";
    return title;
  }

  async function handleAddMapSectionToNote(section: PaperMapSection) {
    if (!token || !selectedPaper) {
      return;
    }

    const paperId = selectedPaper.id;
    const activeToken = token;

    const itemLines = section.items.map((item) => `- ${item.text}`).join("\n");
    const contentMarkdown = `${section.summary}${itemLines ? `\n\n${itemLines}` : ""}`;
    const sectionTitle = translateSectionTitleForNote(section.title);

    try {
      const response = await appendPaperNote(activeToken, paperId, sectionTitle, contentMarkdown);

      if (
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setNoteContent(response.content_markdown);
      setNoteSavedContent(response.content_markdown);
      setNoteSaveStatus("saved");
      setSuccessMessage("已加入笔记。");
    } catch (error) {
      if (
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setNoteErrorMessage(
        getUserErrorMessage(error, "加入笔记失败，请稍后重试。"),
      );
    }
  }

  async function handleCreateAgentTask(userInstruction: string | null) {
    if (!token || !selectedPaper || isCreatingAgentTask) {
      return;
    }

    const paperId = selectedPaper.id;
    const activeToken = token;
    setIsCreatingAgentTask(true);
    setAgentErrorMessage(null);

    try {
      const task = await createAgentTask(
        activeToken,
        paperId,
        "reading_brief",
        userInstruction,
      );

      if (
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setAgentTasks((current) => [task, ...current]);
    } catch (error) {
      if (
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setAgentErrorMessage(
        getUserErrorMessage(error, "创建精读任务失败，请稍后重试。"),
      );
    } finally {
      if (
        selectedPaperIdRef.current === paperId &&
        tokenRef.current === activeToken
      ) {
        setIsCreatingAgentTask(false);
      }
    }
  }

  async function handleAddAgentResultToNote(task: AgentTask) {
    if (!token || !selectedPaper || !task.result_markdown) {
      return;
    }

    const paperId = selectedPaper.id;
    const activeToken = token;

    try {
      const response = await appendPaperNote(
        activeToken,
        paperId,
        "精读简报",
        task.result_markdown,
      );

      if (
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setNoteContent(response.content_markdown);
      setNoteSavedContent(response.content_markdown);
      setNoteSaveStatus("saved");
      setSuccessMessage("已加入笔记。");
    } catch (error) {
      if (
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setNoteErrorMessage(
        getUserErrorMessage(error, "加入笔记失败，请稍后重试。"),
      );
    }
  }

  async function handleExportMarkdown() {
    if (!token || !selectedPaper || isExporting) {
      return;
    }

    const paperId = selectedPaper.id;
    const activeToken = token;
    setIsExporting(true);

    try {
      const { blob, filename } = await exportPaperMarkdown(activeToken, paperId);

      if (
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      const url = window.URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = filename;
      anchor.click();
      window.URL.revokeObjectURL(url);
    } catch (error) {
      if (
        selectedPaperIdRef.current !== paperId ||
        tokenRef.current !== activeToken
      ) {
        return;
      }

      setNoteErrorMessage(
        getUserErrorMessage(error, "导出失败，请稍后重试。"),
      );
    } finally {
      if (
        selectedPaperIdRef.current === paperId &&
        tokenRef.current === activeToken
      ) {
        setIsExporting(false);
      }
    }
  }

  function getWorkspaceStatus(): string {
    if (isUploading) {
      return "上传中";
    }
    if (!selectedPaper) {
      return libraryLoaded && papers.length === 0 ? "论文库为空" : "";
    }
    if (selectedPaper.status === "parsing") {
      return "正在解析论文";
    }
    if (selectedPaper.status === "failed") {
      return "论文解析失败";
    }
    return formatEmbeddingStatusLabel(selectedPaper.embedding_status);
  }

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
      selectedPaperTitle={
        selectedPaper ? getPaperDisplayTitle(selectedPaper) : null
      }
      workspaceStatus={getWorkspaceStatus()}
      showRightSidebar={Boolean(selectedPaper)}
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
          deletingPaperId={deletingPaperId}
          onDeletePaper={(paperId) => void handleDeletePaper(paperId)}
        />
      }
      centerPanel={
        <PaperWorkspace
          selectedPaper={selectedPaper}
          isLoadingPaper={isLoadingPaper}
          isLoadingContent={isLoadingContent}
          isPaperMapLoading={isPaperMapLoading}
          contentErrorMessage={contentErrorMessage}
          paperPages={paperPages}
          paperChunks={paperChunks}
          hasLibraryPapers={papers.length > 0}
          paperMap={paperMap}
          isGeneratingPaperMap={isGeneratingPaperMap}
          paperMapNotGenerated={paperMapNotGenerated}
          paperMapErrorMessage={paperMapErrorMessage}
          centerView={centerView}
          activeCitation={activeCitation}
          paperPdfUrl={paperPdfUrl}
          isLoadingPaperPdf={isLoadingPaperPdf}
          paperPdfErrorMessage={paperPdfErrorMessage}
          onUploadClick={() => fileInputRef.current?.click()}
          onGenerateEmbeddings={() => void handleGenerateEmbeddings()}
          onGeneratePaperMap={() => void handleGeneratePaperMap()}
          onSelectCenterView={setCenterViewByUser}
          onSelectCitation={(citation) =>
            handleSelectCitation(citation, "paper-map")
          }
          onRetryLoadPaperPdf={() => {
            if (selectedPaperId && token) {
              void loadPaperPdf(selectedPaperId, token);
            }
          }}
          onAddMapSectionToNote={(section) => void handleAddMapSectionToNote(section)}
        />
      }
      rightSidebar={
        <RightWorkspaceTabs
          selectedPaper={selectedPaper}
          qaQuestion={qaQuestion}
          isAsking={isAsking}
          qaHistory={qaHistory}
          pendingQaQuestion={pendingQaQuestion}
          isLoadingQaHistory={isLoadingQaHistory}
          isClearingQaHistory={isClearingQaHistory}
          qaErrorMessage={qaErrorMessage}
          askDisabledReason={getAskDisabledReason()}
          askReadiness={getAskReadinessState()}
          isStartingEmbeddings={isStartingEmbeddings}
          onQuestionChange={handleQaQuestionChange}
          onGenerateEmbeddings={() => void handleGenerateEmbeddings()}
          onSubmitQuestion={() => void handleAskQuestion()}
          onClearQaHistory={() => void handleClearQaHistory()}
          onSelectQaCitation={(citation) => handleSelectCitation(citation, "qa")}
          onAddQaToNote={(interaction) => void handleAddQaToNote(interaction)}
          rightTab={rightTab}
          onChangeRightTab={(tab: RightTab) => setRightTab(tab)}
          noteContent={noteContent}
          noteSavedContent={noteSavedContent}
          isLoadingNote={isLoadingNote}
          isSavingNote={isSavingNote}
          noteSaveStatus={noteSaveStatus}
          noteErrorMessage={noteErrorMessage}
          isExporting={isExporting}
          onNoteContentChange={(value) => {
            setNoteContent(value);
            setNoteSaveStatus("idle");
          }}
          onSaveNote={() => void handleSaveNote()}
          onExportMarkdown={() => void handleExportMarkdown()}
          agentTasks={agentTasks}
          isLoadingAgentTasks={isLoadingAgentTasks}
          isCreatingAgentTask={isCreatingAgentTask}
          agentErrorMessage={agentErrorMessage}
          onCreateAgentTask={(instruction) => void handleCreateAgentTask(instruction)}
          onSelectAgentCitation={(citation) => handleSelectCitation(citation, "agent")}
          onAddAgentResultToNote={(task) => void handleAddAgentResultToNote(task)}
        />
      }
    />
  );
}
