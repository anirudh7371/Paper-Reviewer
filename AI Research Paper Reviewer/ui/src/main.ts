import { api } from "./lib/api.js";
import { byId, readIdList } from "./lib/dom.js";
import {
  renderPaperList,
  setEmptyState,
  setPanelError,
  setPanelLoading,
  setPanelOutput,
} from "./components/results.js";
import { setGlobalError, setPanelLoading as setBusy, subscribe } from "./lib/state.js";
import type { PanelId, SummaryType } from "./types.js";

const healthNode = byId<HTMLDivElement>("health");
const globalErrorNode = byId<HTMLDivElement>("globalError");

const outputs: Record<PanelId, HTMLElement> = {
  upload: byId("uploadOut"),
  papers: byId("papersOut"),
  search: byId("searchOut"),
  qa: byId("qaOut"),
  summary: byId("summaryOut"),
  review: byId("reviewOut"),
};

subscribe((state) => {
  globalErrorNode.textContent = state.globalError ?? "";
  globalErrorNode.hidden = state.globalError === null;

  (Object.keys(outputs) as PanelId[]).forEach((panel) => {
    const button = document.querySelector<HTMLButtonElement>(`button[data-panel="${panel}"]`);
    if (button) {
      button.disabled = state.panelLoading[panel];
      button.setAttribute("aria-busy", String(state.panelLoading[panel]));
    }
  });
});

function withPanelTask(panel: PanelId, task: () => Promise<void>): Promise<void> {
  setBusy(panel, true);
  setGlobalError(null);

  return task()
    .catch((error: unknown) => {
      const message = error instanceof Error ? error.message : "Unexpected error";
      setPanelError(outputs[panel], message);
      setGlobalError(message);
    })
    .finally(() => {
      setBusy(panel, false);
    });
}

function bindEvents(): void {
  byId<HTMLButtonElement>("healthBtn").addEventListener("click", () => {
    void checkHealth();
  });

  byId<HTMLFormElement>("uploadForm").addEventListener("submit", (event) => {
    event.preventDefault();
    void uploadPdf();
  });

  byId<HTMLFormElement>("papersForm").addEventListener("submit", (event) => {
    event.preventDefault();
    void listPapers(true);
  });

  byId<HTMLFormElement>("searchForm").addEventListener("submit", (event) => {
    event.preventDefault();
    void searchPapers();
  });

  byId<HTMLFormElement>("qaForm").addEventListener("submit", (event) => {
    event.preventDefault();
    void askQuestion();
  });

  byId<HTMLFormElement>("summaryForm").addEventListener("submit", (event) => {
    event.preventDefault();
    void summarizePaper();
  });

  byId<HTMLFormElement>("reviewForm").addEventListener("submit", (event) => {
    event.preventDefault();
    void generateReview();
  });
}

async function checkHealth(): Promise<void> {
  healthNode.textContent = "Checking backend availability...";

  try {
    const data = await api.health();
    healthNode.textContent = `Status: ${data.status} (${data.environment})`;
  } catch (error: unknown) {
    const message = error instanceof Error ? error.message : "Health check failed";
    healthNode.textContent = message;
    setGlobalError(message);
  }
}

async function uploadPdf(): Promise<void> {
  await withPanelTask("upload", async () => {
    const input = byId<HTMLInputElement>("pdfFile");
    const file = input.files?.[0];

    if (!file) {
      setEmptyState(outputs.upload, "File required", "Select a PDF to upload.");
      return;
    }

    setPanelLoading(outputs.upload, "Uploading paper");
    const uploaded = await api.upload(file);
    setPanelOutput(outputs.upload, uploaded, "Upload result");

    // Refresh papers after upload for immediate feedback.
    await listPapers(true);
  });
}

async function listPapers(forceRefresh = false): Promise<void> {
  await withPanelTask("papers", async () => {
    setPanelLoading(outputs.papers, "Loading papers");
    const papers = await api.listPapers(forceRefresh);
    renderPaperList(outputs.papers, papers);
  });
}

async function searchPapers(): Promise<void> {
  await withPanelTask("search", async () => {
    const query = byId<HTMLTextAreaElement>("searchQuery").value.trim();
    const paperIds = readIdList(byId<HTMLInputElement>("searchPaperIds").value);

    if (!query) {
      setEmptyState(outputs.search, "Add a query", "Type a query to run semantic search.");
      return;
    }

    setPanelLoading(outputs.search, "Searching papers");
    const data = await api.search({ query, paper_ids: paperIds, top_k: 5 });
    setPanelOutput(outputs.search, data, "Search results");
  });
}

async function askQuestion(): Promise<void> {
  await withPanelTask("qa", async () => {
    const question = byId<HTMLTextAreaElement>("qaQuestion").value.trim();
    const paperIds = readIdList(byId<HTMLInputElement>("qaPaperIds").value);

    if (!question) {
      setEmptyState(outputs.qa, "Question needed", "Enter a question to query the indexed papers.");
      return;
    }

    setPanelLoading(outputs.qa, "Generating answer");
    const data = await api.qa({ question, paper_ids: paperIds });
    setPanelOutput(outputs.qa, data, "Question answer");
  });
}

async function summarizePaper(): Promise<void> {
  await withPanelTask("summary", async () => {
    const paperId = byId<HTMLInputElement>("summaryPaperId").value.trim();
    const summaryType = byId<HTMLSelectElement>("summaryType").value as SummaryType;

    if (!paperId) {
      setEmptyState(outputs.summary, "Paper id required", "Enter a paper ID to summarize.");
      return;
    }

    setPanelLoading(outputs.summary, "Summarizing paper");
    const data = await api.summarize(paperId, summaryType);
    setPanelOutput(outputs.summary, data, "Summary output");
  });
}

async function generateReview(): Promise<void> {
  await withPanelTask("review", async () => {
    const paperId = byId<HTMLInputElement>("reviewPaperId").value.trim();

    if (!paperId) {
      setEmptyState(outputs.review, "Paper id required", "Enter a paper ID to generate review.");
      return;
    }

    setPanelLoading(outputs.review, "Generating review");
    const data = await api.review(paperId);
    setPanelOutput(outputs.review, data, "Review output");
  });
}

function setupErrorBoundary(): void {
  window.addEventListener("error", (event) => {
    setGlobalError(event.message || "Unexpected runtime error");
  });

  window.addEventListener("unhandledrejection", (event) => {
    const reason = event.reason;
    const message = reason instanceof Error ? reason.message : "Unhandled async error";
    setGlobalError(message);
  });
}

function init(): void {
  setupErrorBoundary();
  bindEvents();

  setEmptyState(outputs.upload, "Ready to upload", "Choose a PDF and submit to start processing.");
  setEmptyState(outputs.papers, "No data loaded", "Use Refresh Papers to fetch indexed papers.");
  setEmptyState(outputs.search, "Search idle", "Search results will appear here.");
  setEmptyState(outputs.qa, "Q&A idle", "Answers and source citations will appear here.");
  setEmptyState(outputs.summary, "Summary idle", "Summary output will appear here.");
  setEmptyState(outputs.review, "Review idle", "Generated review sections will appear here.");

  void checkHealth();
  void listPapers();
}

init();
