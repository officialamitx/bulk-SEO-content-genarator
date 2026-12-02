/* Bulk Content Generator — web edition (vanilla JS, no dependencies) */
const $ = (id) => document.getElementById(id);

const titleInput = $("titleInput");
const paragraphInput = $("paragraphInput");
const keywordsInput = $("keywordsInput");
const keywordCount = $("keywordCount");
const generateBtn = $("generateBtn");
const spinner = $("spinner");
const sectionCount = $("sectionCount");
const kwProcessed = $("kwProcessed");
const progressBar = $("progressBar");
const statusEl = $("status");
const preview = $("preview");
const downloadZipBtn = $("downloadZipBtn");
const downloadPdfBtn = $("downloadPdfBtn");
const copyAllBtn = $("copyAllBtn");
const clearPreviewBtn = $("clearPreviewBtn");
const resetBtn = $("resetBtn");
const clearKwBtn = $("clearKwBtn");
const kwFile = $("kwFile");
const zipNameInput = $("zipNameInput");

let lastResult = null;   // {total_keywords, total_sections, sections:[{heading, paragraph}]}

/* ---------------- persistence (localStorage) ---------------- */
const FIELDS = [["titleInput", "bcg_title"], ["paragraphInput", "bcg_paragraph"], ["keywordsInput", "bcg_keywords"], ["zipNameInput", "bcg_zipname"]];
function saveState() { FIELDS.forEach(([el, key]) => localStorage.setItem(key, $(el).value)); }
function loadState() {
  FIELDS.forEach(([el, key]) => { const v = localStorage.getItem(key); if (v !== null) $(el).value = v; });
}
function restoreCounts() {
  const n = countKeywords();
  keywordCount.textContent = `${n.toLocaleString()} keywords`;
  if (lastResult) {
    sectionCount.textContent = lastResult.total_sections.toLocaleString();
    kwProcessed.textContent = lastResult.total_keywords.toLocaleString();
  }
}
function countKeywords() {
  return keywordsInput.value.split("\n").map(l => l.trim()).filter(Boolean).length;
}

/* ---------------- status helpers ---------------- */
function setStatus(msg, kind = "") {
  statusEl.textContent = msg;
  statusEl.className = "status" + (kind ? " " + kind : "");
}
function setBusy(busy, progress = null) {
  generateBtn.disabled = busy;
  downloadZipBtn.disabled = busy || !lastResult;
  downloadPdfBtn.disabled = busy || !lastResult;
  spinner.classList.toggle("hidden", !busy);
  if (progress !== null) progressBar.style.width = `${Math.round(progress * 100)}%`;
}

/* ---------------- generate ---------------- */
async function generate() {
  const payload = { title: titleInput.value, paragraph: paragraphInput.value, keywords: keywordsInput.value };
  if (!payload.title.trim()) return setStatus("Please enter Title 1.", "err");
  if (!payload.paragraph.trim()) return setStatus("Please enter the paragraph text.", "err");
  if (!countKeywords()) return setStatus("Please enter at least one keyword (one per line).", "err");

  setBusy(true, 0.15);
  setStatus("Generating content…");
  try {
    const res = await fetch("/generate", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Generation failed.");

    lastResult = data;
    renderPreview(data.sections);
    sectionCount.textContent = data.total_sections.toLocaleString();
    kwProcessed.textContent = data.total_keywords.toLocaleString();
    setBusy(false, 1);
    setStatus(`✔ Generated ${data.total_sections.toLocaleString()} sections from ${data.total_keywords.toLocaleString()} keywords. Review the preview, then download.`, "ok");
  } catch (err) {
    setBusy(false, 0);
    setStatus("✖ " + err.message, "err");
  }
}

function escapeHtml(s) {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

function renderPreview(sections) {
  const sep = "-".repeat(44);
  preview.textContent = "";
  const frag = document.createDocumentFragment();
  const chunkSize = 500;
  for (let i = 0; i < sections.length; i += chunkSize) {
    const wrap = document.createElement("div");
    wrap.innerHTML = sections.slice(i, i + chunkSize).map(s =>
      `<div class="section"><div class="heading">${escapeHtml(s.heading)}</div>` +
      `<div class="para">${escapeHtml(s.paragraph)}</div><div class="sep">${sep}</div></div>`
    ).join("");
    frag.appendChild(wrap);
  }
  preview.appendChild(frag);
}

/* ---------------- downloads ---------------- */
function sanitizeZipName(name) {
  let n = (name || "").trim().replace(/\s+/g, "_").replace(/[<>:"/\\|?*\x00-\x1f]/g, "_").replace(/[ ._]+$/g, "");
  return n || "Generated_PDFs";
}

async function download(kind) {
  const payload = { title: titleInput.value, paragraph: paragraphInput.value, keywords: keywordsInput.value, zip_name: zipNameInput.value };
  setBusy(true, 0.2);
  setStatus(kind === "zip" ? "Building one PDF per keyword…" : "Building combined PDF…");
  // animate the bar while the server works
  let p = 0.2;
  const timer = setInterval(() => { p = Math.min(p + 0.06, 0.9); progressBar.style.width = `${Math.round(p * 100)}%`; }, 250);
  try {
    const url = kind === "zip" ? "/download/zip" : "/download/pdf";
    const res = await fetch(url, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw new Error(data.error || "Export failed.");
    }
    const blob = await res.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = kind === "zip" ? sanitizeZipName(zipNameInput.value) + ".zip" : "Generated_Content.pdf";
    document.body.appendChild(a); a.click(); a.remove();
    URL.revokeObjectURL(a.href);
    clearInterval(timer);
    setBusy(false, 1);
    setStatus("✔ Download ready — check your browser downloads.", "ok");
  } catch (err) {
    clearInterval(timer);
    setBusy(false, 0);
    setStatus("✖ " + err.message, "err");
  }
}

/* ---------------- import keywords ---------------- */
kwFile.addEventListener("change", async () => {
  const file = kwFile.files[0];
  if (!file) return;
  setStatus("Importing keywords…");
  const form = new FormData(); form.append("file", file);
  try {
    const res = await fetch("/import-keywords", { method: "POST", body: form });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Import failed.");
    const existing = keywordsInput.value.split("\n").map(l => l.trim()).filter(Boolean);
    const merged = [...existing, ...data.keywords];
    keywordsInput.value = merged.join("\n");
    keywordCount.textContent = `${merged.length.toLocaleString()} keywords`;
    setStatus(`✔ Imported ${data.count.toLocaleString()} keywords from ${file.name} (total in list: ${merged.length.toLocaleString()}).`, "ok");
  } catch (err) {
    setStatus("✖ " + err.message, "err");
  }
  kwFile.value = "";
});

/* ---------------- clipboard / clear / reset ---------------- */
copyAllBtn.addEventListener("click", async () => {
  if (!lastResult) return setStatus("Generate content first.", "");
  const text = lastResult.sections.map(s => `${s.heading}\n\n${s.paragraph}\n\n${"-".repeat(44)}`).join("\n");
  try { await navigator.clipboard.writeText(text); setStatus(`✔ Copied ${lastResult.total_sections.toLocaleString()} sections to the clipboard.`, "ok"); }
  catch { setStatus("✖ Clipboard permission denied.", "err"); }
});

clearPreviewBtn.addEventListener("click", () => {
  lastResult = null; preview.textContent = ""; preview.innerHTML =
    '<div class="placeholder">Preview cleared. Edit the inputs and click “Generate Content”.</div>';
  sectionCount.textContent = "0"; kwProcessed.textContent = "0";
  setBusy(false, 0); setStatus("Preview cleared.");
});

resetBtn.addEventListener("click", () => {
  if (!confirm("Clear all inputs, preview and counters?")) return;
  titleInput.value = ""; paragraphInput.value = ""; keywordsInput.value = ""; zipNameInput.value = "";
  clearPreviewBtn.click(); saveState(); restoreCounts();
  setStatus("All fields reset.");
});

clearKwBtn.addEventListener("click", () => {
  keywordsInput.value = ""; saveState(); restoreCounts();
});

/* ---------------- wire up ---------------- */
generateBtn.addEventListener("click", generate);
downloadZipBtn.addEventListener("click", () => download("zip"));
downloadPdfBtn.addEventListener("click", () => download("pdf"));
keywordsInput.addEventListener("input", () => { saveState(); keywordCount.textContent = `${countKeywords().toLocaleString()} keywords`; });
titleInput.addEventListener("input", saveState);
paragraphInput.addEventListener("input", saveState);
zipNameInput.addEventListener("input", saveState);

loadState();
restoreCounts();
setStatus("Ready.");
