//frontend/static/app.js
let adobeClientId = "";
let adobeView = null;
let currentPreviewRef = null;

// ------------------ Load Adobe Client ID ------------------
async function loadConfig() {
  try {
    const res = await fetch("/api/config");
    if (!res.ok) throw new Error("Failed to fetch /api/config");
    const cfg = await res.json();
    adobeClientId = cfg.adobeClientId || "";
    console.log("Adobe Client ID loaded:", adobeClientId);
  } catch (err) {
    console.error("Config load failed:", err);
    alert("Failed to load Adobe Client ID. PDF preview will not work.");
  }
}

// ------------------ Initialize AdobeDC.View ------------------
function initAdobeView() {
  if (!adobeClientId) {
    console.error("Adobe Client ID missing, cannot initialize AdobeDC.View");
    return;
  }
  adobeView = new AdobeDC.View({
    clientId: adobeClientId,
    divId: "adobe-dc-view"
  });
  console.log("AdobeDC.View initialized");
  registerSelectionListener();
}

// ------------------ Text selection listener ------------------
function registerSelectionListener() {
  adobeView.registerCallback(
    AdobeDC.View.Enum.CallbackType.EVENT_LISTENER,
    async (event) => {
      if (event.type === "PREVIEW_SELECTION_END" && currentPreviewRef) {
        try {
          const apis = await currentPreviewRef.getAPIs();
          const selection = await apis.getSelectedContent();
          const selectedText = (selection && selection.data) ? selection.data : "";
          if (selectedText && selectedText.trim().length > 4) {
            await runQuery(selectedText);
          }
        } catch (e) {
          console.warn("Selection read failed:", e);
        }
      }
    },
    { enablePDFAnalytics: false }
  );
}

// ------------------ Upload handlers ------------------
function initUploadHandlers() {
  const libForm = document.getElementById("libForm");
  const libFiles = document.getElementById("libFiles");
  const libStatus = document.getElementById("libStatus");

  libForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!libFiles.files.length) return;
    libStatus.innerText = "Uploading & indexing...";
    try {
      const fd = new FormData();
      for (const f of libFiles.files) fd.append("files", f);
      const res = await fetch("/api/upload/library", { method: "POST", body: fd });
      const out = await res.json();
      libStatus.innerText = `Uploaded ${out.uploaded.length} files. Indexed ${out.indexed_sections} sections.`;
    } catch (err) {
      console.error("Library upload failed:", err);
      libStatus.innerText = "Upload failed!";
    }
  });

  const curForm = document.getElementById("curForm");
  const curFile = document.getElementById("curFile");
  const curStatus = document.getElementById("curStatus");

  curForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!curFile.files.length) return;
    curStatus.innerText = "Uploading...";
    try {
      const fd = new FormData();
      fd.append("file", curFile.files[0]);
      const res = await fetch("/api/upload/current", { method: "POST", body: fd });
      const out = await res.json();
      curStatus.innerText = `Loaded: ${out.fileName}`;
      previewCurrent(out.fileUrl, out.fileName);
    } catch (err) {
      console.error("Current file upload failed:", err);
      curStatus.innerText = "Upload failed!";
    }
  });
}

// ------------------ Preview PDF ------------------
function previewCurrent(fileUrl, fileName) {
  if (!adobeView) {
    console.error("AdobeDC.View not initialized yet.");
    return;
  }
  const config = { enableAnnotationAPIs: false, showLeftHandPanel: true };
  currentPreviewRef = adobeView.previewFile(
    {
      content: { location: { url: fileUrl } },
      metaData: { fileName }
    },
    config
  );
}

// ------------------ Run query ------------------
async function runQuery(text) {
  const resultsDiv = document.getElementById("results");
  resultsDiv.innerHTML = `<div class="text-muted p-2">Searching related sections...</div>`;
  try {
    const fd = new FormData();
    fd.append("text", text);
    fd.append("want_audio", "true");
    const res = await fetch("/api/query", { method: "POST", body: fd });
    const out = await res.json();
    resultsDiv.innerHTML = "";

    if (!out.results || !out.results.length) {
      resultsDiv.innerHTML = `<div class="text-danger p-2">No related sections found.</div>`;
      return;
    }

    // Audio
    const audio = document.getElementById("ttsAudio");
    if (out.audio_url) {
      audio.src = out.audio_url;
      audio.classList.remove("d-none");
    } else {
      audio.classList.add("d-none");
    }

    // Results list
    out.results.forEach((r) => {
      const item = document.createElement("a");
      item.className = "list-group-item list-group-item-action";
      item.innerHTML = `
        <div class="d-flex w-100 justify-content-between">
          <strong>${r.section_title}</strong>
          <small>${(r.score * 100).toFixed(1)}%</small>
        </div>
        <div class="small text-muted">${r.document} — Page ${r.page_number}</div>
        <div class="mt-1">${escapeHtml(String(r.snippet))}${r.snippet.length >= 400 ? "..." : ""}</div>
        ${r.why ? `<div class="mt-2"><em>Why relevant:</em> ${escapeHtml(String(r.why))}</div>` : ""}
        <button class="btn btn-sm btn-outline-primary mt-2">Open this PDF at page</button>
      `;
      item.querySelector("button").addEventListener("click", () => {
        const url = `/files/library/${encodeURIComponent(r.document)}`;
        const cfg = { showLeftHandPanel: true };
        currentPreviewRef = adobeView.previewFile(
          { content: { location: { url } }, metaData: { fileName: r.document } },
          cfg
        );
        currentPreviewRef.getAPIs().then((apis) => {
          apis.gotoLocation({ pageNumber: r.page_number });
        });
      });
      resultsDiv.appendChild(item);
    });
  } catch (err) {
    console.error("Query failed:", err);
    resultsDiv.innerHTML = `<div class="text-danger p-2">Search failed.</div>`;
  }
}

// ------------------ HTML escape ------------------
function escapeHtml(s) {
  return s.replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;" }[m]));
}

// ------------------ DOMContentLoaded ------------------
document.addEventListener("DOMContentLoaded", async () => {
  await loadConfig();

  // Wait for Adobe SDK ready
  document.addEventListener("adobe_dc_view_sdk.ready", initAdobeView);

  // Initialize upload handlers
  initUploadHandlers();
});
