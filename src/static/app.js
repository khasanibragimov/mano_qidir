"use strict";

const POLL_MS = 2000;
const $ = (id) => document.getElementById(id);
const urls = document.body.dataset;
const csrfToken = document.querySelector("[name=csrfmiddlewaretoken]").value;

const state = { documents: [], selected: new Set(), rendered: "", searchId: 0 };

/** Element yaratadi. Matn doim textContent orqali qo'yiladi, shuning uchun fayl nomidagi HTML ishlamaydi. */
function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children.filter(Boolean));
  return node;
}

function showMessage(text, isError = false) {
  $("message").textContent = text;
  $("message").classList.toggle("error", isError);
}

// --- Hujjatlar ---

async function loadDocuments() {
  const response = await fetch(urls.documentsUrl);
  if (!response.ok) return;
  const text = await response.text();
  if (text === state.rendered) return; // o'zgarish bo'lmasa, ro'yxat qayta chizilmaydi
  state.rendered = text;
  state.documents = JSON.parse(text).documents;
  const readyIds = new Set(readyDocuments().map((doc) => doc.id));
  state.selected = new Set([...state.selected].filter((id) => readyIds.has(id)));
  renderDocuments();
  updateSearchForm();
}

const readyDocuments = () => state.documents.filter((doc) => doc.status === "ready");

function renderDocuments() {
  $("filter-hint").hidden = readyDocuments().length < 2;
  $("documents").replaceChildren(
    ...(state.documents.length
      ? state.documents.map(renderDocument)
      : [el("li", { className: "empty", textContent: "Hali hujjat yuklanmagan" })])
  );
}

function renderDocument(doc) {
  const checkbox = el("input", {
    type: "checkbox",
    checked: state.selected.has(doc.id),
    disabled: doc.status !== "ready",
    ariaLabel: `Faqat shu hujjatdan qidirish: ${doc.name}`,
    onchange: () => (checkbox.checked ? state.selected.add(doc.id) : state.selected.delete(doc.id)),
  });
  const status = doc.status === "processing" ? `${doc.status_label} · ${doc.progress}%` : doc.status_label;
  const pages = doc.page_count ? `${doc.page_count} sahifa · ` : "";
  return el(
    "li",
    { className: "document" },
    checkbox,
    el("a", { className: "name", href: doc.url, target: "_blank", rel: "noopener", textContent: doc.name }),
    el("button", { type: "button", textContent: "O'chirish", onclick: () => deleteDocument(doc) }),
    el("span", { className: "meta", textContent: pages + status }),
    doc.status === "processing" && el("progress", { max: 100, value: doc.progress }),
    doc.error && el("span", { className: "meta error", textContent: doc.error })
  );
}

async function uploadFiles(files) {
  if (!files.length) return;
  const body = new FormData();
  for (const file of files) body.append("files", file);
  $("upload-errors").replaceChildren();
  $("dropzone").classList.add("over");
  let errors;
  try {
    const response = await fetch(urls.uploadUrl, { method: "POST", headers: { "X-CSRFToken": csrfToken }, body });
    errors = (await response.json()).errors;
  } catch {
    errors = [{ name: "", error: "Yuklab bo'lmadi. Aloqani tekshirib, qayta urinib ko'ring" }];
  }
  $("dropzone").classList.remove("over");
  $("upload-errors").replaceChildren(
    ...errors.map(({ name, error }) => el("li", { textContent: name ? `${name}: ${error}` : error }))
  );
  loadDocuments();
}

async function deleteDocument(doc) {
  if (!confirm(`"${doc.name}" hujjati o'chirilsinmi?`)) return;
  await fetch(`/documents/${doc.id}/delete/`, { method: "POST", headers: { "X-CSRFToken": csrfToken } });
  for (const item of document.querySelectorAll(`.result[data-document="${doc.id}"]`)) item.remove();
  loadDocuments();
}

// --- Qidiruv ---

function updateSearchForm() {
  const ready = readyDocuments().length > 0;
  const wasDisabled = $("query").disabled;
  $("query").disabled = $("search-button").disabled = !ready;
  if (!ready) {
    const indexing = state.documents.some((doc) => ["pending", "processing"].includes(doc.status));
    showMessage(indexing ? "Indekslanmoqda, biroz kuting..." : "Avval hujjat yuklang");
  } else if (wasDisabled) {
    showMessage("");
    const query = new URLSearchParams(location.search).get("q");
    if (query) {
      $("query").value = query;
      runSearch();
    } else {
      $("query").focus();
    }
  }
}

async function runSearch() {
  const query = $("query").value.trim();
  if (!query) return;
  const id = ++state.searchId; // eski so'rovning kech kelgan javobi yangisini bosib ketmasligi uchun
  const params = new URLSearchParams({ q: query });
  history.replaceState(null, "", `?${params}`);
  if (state.selected.size) params.set("docs", [...state.selected].join(","));

  $("results").replaceChildren();
  showMessage("Qidirilmoqda...");
  let data;
  try {
    data = await (await fetch(`${urls.searchUrl}?${params}`)).json();
  } catch {
    data = { error: "Server bilan aloqa yo'q. Qayta urinib ko'ring" };
  }
  if (id !== state.searchId) return;
  if (data.error) return showMessage(data.error, true);

  const seconds = (data.took_ms / 1000).toFixed(1);
  showMessage(data.results.length ? `${data.results.length} ta natija · ${seconds} soniya` : "Hech narsa topilmadi");
  $("results").replaceChildren(...data.results.map(renderResult));
}

function renderResult(result) {
  const level = result.score >= 70 ? "high" : result.score >= 40 ? "mid" : "weak";
  const item = el(
    "li",
    { className: `result${result.low ? " low" : ""}` },
    el(
      "div",
      { className: "result-head" },
      el("strong", { textContent: result.file_name }),
      el("span", { className: "page", textContent: `${result.page}-sahifa` }),
      result.low && el("span", { className: "low-label", textContent: "kam o'xshash" }),
      el("span", { className: `score ${level}`, textContent: `${result.score}%`, title: "O'xshashlik" })
    ),
    // snippet serverda escape qilingan, ichida faqat <mark> teglari bor
    el("p", { className: "snippet", innerHTML: result.snippet }),
    el("a", { href: result.open_url, target: "_blank", rel: "noopener", textContent: "PDF da ochish" })
  );
  item.dataset.document = result.document_id;
  return item;
}

// --- Hodisalar ---

$("search-form").addEventListener("submit", (event) => {
  event.preventDefault();
  runSearch();
});
$("files").addEventListener("change", (event) => {
  uploadFiles([...event.target.files]);
  event.target.value = "";
});
for (const name of ["dragenter", "dragover", "dragleave", "drop"]) {
  $("dropzone").addEventListener(name, (event) => {
    event.preventDefault();
    $("dropzone").classList.toggle("over", name === "dragenter" || name === "dragover");
  });
}
$("dropzone").addEventListener("drop", (event) => uploadFiles([...event.dataTransfer.files]));

loadDocuments();
setInterval(() => loadDocuments().catch(() => {}), POLL_MS);
