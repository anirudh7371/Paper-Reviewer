import type { PaperMetadata } from "../types.js";
import { prettyJson } from "../lib/dom.js";

function escapeHtml(raw: string): string {
  return raw
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

const skeletonMarkup = Array.from({ length: 4 })
  .map(
    () =>
      '<div class="skeleton-row" aria-hidden="true"><span></span><span></span></div>'
  )
  .join("");

export function setPanelOutput(
  panelOutput: HTMLElement,
  content: unknown,
  label: string
): void {
  panelOutput.innerHTML = `<pre class="mono" aria-label="${escapeHtml(label)}">${escapeHtml(prettyJson(content))}</pre>`;
}

export function setPanelLoading(
  panelOutput: HTMLElement,
  loadingLabel: string
): void {
  panelOutput.innerHTML = `
    <div class="skeleton" role="status" aria-live="polite" aria-label="${loadingLabel}">
      ${skeletonMarkup}
    </div>
  `;
}

export function setPanelError(panelOutput: HTMLElement, message: string): void {
  panelOutput.innerHTML = `<div class="panel-error" role="alert">${escapeHtml(message)}</div>`;
}

export function setEmptyState(
  panelOutput: HTMLElement,
  title: string,
  message: string
): void {
  panelOutput.innerHTML = `
    <div class="empty-state" role="status" aria-live="polite">
      <h4>${escapeHtml(title)}</h4>
      <p>${escapeHtml(message)}</p>
    </div>
  `;
}

export function renderPaperList(
  panelOutput: HTMLElement,
  papers: PaperMetadata[]
): void {
  if (papers.length === 0) {
    setEmptyState(
      panelOutput,
      "No papers yet",
      "Upload a PDF to start building your review workspace."
    );
    return;
  }

  const items = papers
    .map((paper) => {
      const name = typeof paper.filename === "string" ? paper.filename : "Untitled";
      const status = typeof paper.status === "string" ? paper.status : "unknown";
      return `
        <li class="paper-item" tabindex="0" aria-label="${escapeHtml(name)} status ${escapeHtml(status)}">
          <div class="paper-item-main">
            <p class="paper-title">${escapeHtml(name)}</p>
            <p class="paper-id">${escapeHtml(paper.paper_id)}</p>
          </div>
          <span class="paper-status">${escapeHtml(status)}</span>
        </li>
      `;
    })
    .join("");

  panelOutput.innerHTML = `<ul class="paper-list" role="list">${items}</ul>`;
}
