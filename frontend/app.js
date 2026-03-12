const API = "";  // same origin

// --- State ---
const state = { docs: [] };

// --- DOM refs ---
const dropZone     = document.getElementById("drop-zone");
const fileInput    = document.getElementById("file-input");
const uploadProg   = document.getElementById("upload-progress");
const uploadStatus = document.getElementById("upload-status");
const docList      = document.getElementById("doc-list");
const chatArea     = document.getElementById("chat-area");
const questionInput = document.getElementById("question-input");
const askBtn       = document.getElementById("ask-btn");

// --- Load documents on startup ---
async function loadDocuments() {
  try {
    const res = await fetch(`${API}/documents/`);
    state.docs = await res.json();
    renderDocList();
  } catch (e) {
    console.error("Failed to load documents", e);
  }
}

function renderDocList() {
  docList.innerHTML = "";
  if (state.docs.length === 0) {
    docList.innerHTML = "<li style='font-size:0.82rem;color:#aaa;text-align:center;'>No documents uploaded yet.</li>";
    askBtn.disabled = true;
    return;
  }

  state.docs.forEach(doc => {
    const li = document.createElement("li");
    li.className = "doc-item";
    li.dataset.id = doc.doc_id;

    const label = document.createElement("label");
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.value = doc.doc_id;
    cb.checked = true;
    cb.addEventListener("change", updateAskBtn);

    const info = document.createElement("div");
    info.innerHTML = `<div class="doc-name">${escHtml(doc.filename)}</div>
      <div class="doc-meta">${doc.chunk_count} chunks · ${doc.file_type} · ${fmtDate(doc.upload_time)}</div>`;

    label.appendChild(cb);
    label.appendChild(info);

    const delBtn = document.createElement("button");
    delBtn.className = "btn danger";
    delBtn.textContent = "✕";
    delBtn.title = "Delete document";
    delBtn.addEventListener("click", () => deleteDocument(doc.doc_id));

    li.appendChild(label);
    li.appendChild(delBtn);
    docList.appendChild(li);
  });

  updateAskBtn();
}

function updateAskBtn() {
  const anyChecked = [...docList.querySelectorAll('input[type=checkbox]')].some(cb => cb.checked);
  askBtn.disabled = !anyChecked;
}

function selectedDocIds() {
  return [...docList.querySelectorAll('input[type=checkbox]:checked')].map(cb => cb.value);
}

// --- Upload ---
async function uploadFile(file) {
  uploadProg.classList.remove("hidden");
  uploadStatus.textContent = `Uploading "${file.name}"…`;

  const form = new FormData();
  form.append("file", file);

  try {
    const res = await fetch(`${API}/documents/upload`, { method: "POST", body: form });
    const data = await res.json();
    if (!res.ok) {
      alert(`Upload failed: ${data.detail || res.statusText}`);
      return;
    }
    uploadStatus.textContent = `"${data.filename}" uploaded (${data.chunk_count} chunks).`;
    await loadDocuments();
  } catch (e) {
    alert(`Upload error: ${e.message}`);
  } finally {
    setTimeout(() => uploadProg.classList.add("hidden"), 3000);
  }
}

// --- Delete ---
async function deleteDocument(docId) {
  if (!confirm("Remove this document?")) return;
  await fetch(`${API}/documents/${docId}`, { method: "DELETE" });
  await loadDocuments();
}

// --- Q&A ---
async function askQuestion() {
  const question = questionInput.value.trim();
  if (!question) return;
  const docIds = selectedDocIds();
  if (docIds.length === 0) return;

  questionInput.value = "";
  appendChat("q", escHtml(question));

  const thinkingEl = appendChat("a", `<div class="thinking"><div class="spinner"></div> Thinking…</div>`);

  try {
    const res = await fetch(`${API}/qa/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, doc_ids: docIds }),
    });
    const data = await res.json();
    if (!res.ok) {
      thinkingEl.innerHTML = `<span style="color:#dc2626">Error: ${escHtml(data.detail || res.statusText)}</span>`;
      return;
    }

    const sourcesHtml = data.sources.length
      ? `<div class="sources">Sources: ${data.sources.map(escHtml).join(" · ")}</div>`
      : "";
    thinkingEl.innerHTML = `<div>${markdownToHtml(data.answer)}</div>${sourcesHtml}`;
  } catch (e) {
    thinkingEl.innerHTML = `<span style="color:#dc2626">Request failed: ${escHtml(e.message)}</span>`;
  }
}

function appendChat(role, html) {
  const el = document.createElement("div");
  el.className = role === "q" ? "chat-q" : "chat-a";
  el.innerHTML = html;
  chatArea.appendChild(el);
  chatArea.scrollTop = chatArea.scrollHeight;
  return el;
}

// --- Event listeners ---
dropZone.addEventListener("dragover", e => { e.preventDefault(); dropZone.classList.add("drag-over"); });
dropZone.addEventListener("dragleave", () => dropZone.classList.remove("drag-over"));
dropZone.addEventListener("drop", e => {
  e.preventDefault();
  dropZone.classList.remove("drag-over");
  const file = e.dataTransfer.files[0];
  if (file) uploadFile(file);
});
dropZone.addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", () => {
  if (fileInput.files[0]) uploadFile(fileInput.files[0]);
  fileInput.value = "";
});

askBtn.addEventListener("click", askQuestion);
questionInput.addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); askQuestion(); }
});

// --- Helpers ---
function escHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;")
    .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function fmtDate(iso) {
  try { return new Date(iso).toLocaleDateString(); } catch { return ""; }
}

function markdownToHtml(text) {
  // Minimal markdown: bold, inline code, line breaks
  return escHtml(text)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/`(.+?)`/g, "<code>$1</code>")
    .replace(/\n/g, "<br>");
}

// --- Init ---
loadDocuments();
