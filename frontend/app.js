const API_BASE = "";
const sessionId = crypto.randomUUID();

const chatEl = document.getElementById("chat");
const emptyState = document.getElementById("empty-state");
const fileInput = document.getElementById("file-input");
const uploadLabel = document.getElementById("upload-label");
const docListEl = document.getElementById("doc-list");
const questionInput = document.getElementById("question-input");
const sendBtn = document.getElementById("send-btn");
const inputBar = document.getElementById("input-bar");

function showEmptyState(show) {
  emptyState.hidden = !show;
}

function scrollChatToBottom() {
  chatEl.scrollTop = chatEl.scrollHeight;
}

function setChatEnabled(enabled) {
  questionInput.disabled = !enabled;
  sendBtn.disabled = !enabled;
}

function addMessage(text, kind) {
  showEmptyState(false);

  const message = document.createElement("div");
  message.className = `msg ${kind}`;
  message.textContent = text;

  chatEl.appendChild(message);
  scrollChatToBottom();
  return message;
}

function getUploadHint() {
  return "Click to upload PDFs<br />(rate cards, SOPs, contracts...)";
}

async function refreshDocs() {
  try {
    const response = await fetch(`${API_BASE}/documents`);
    const data = await response.json();

    docListEl.innerHTML = "";
    for (const doc of data.documents) {
      const item = document.createElement("div");
      item.className = "doc-item";

      const name = document.createElement("span");
      name.className = "name";
      name.title = doc.filename;
      name.textContent = doc.filename;

      const remove = document.createElement("span");
      remove.className = "del";
      remove.textContent = "✕";
      remove.addEventListener("click", async () => {
        await fetch(`${API_BASE}/documents/${doc.doc_id}`, {
          method: "DELETE",
        });
        await refreshDocs();
      });

      item.append(name, remove);
      docListEl.appendChild(item);
    }

    setChatEnabled(data.documents.length > 0);
  } catch (error) {
    console.error("Failed to load documents", error);
  }
}

async function uploadDocuments() {
  const files = fileInput.files;
  if (!files.length) return;

  uploadLabel.textContent = "Uploading & indexing... this can take a moment";

  const formData = new FormData();
  for (const file of files) {
    formData.append("files", file);
  }

  try {
    const response = await fetch(`${API_BASE}/documents/upload`, {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.detail || "Upload failed");
    }

    uploadLabel.innerHTML = getUploadHint();
    await refreshDocs();
  } catch (error) {
    uploadLabel.textContent = "Upload failed - click to retry";
    addMessage(`Upload error: ${error.message}`, "error");
  } finally {
    fileInput.value = "";
  }
}

async function sendMessage() {
  const question = questionInput.value.trim();
  if (!question) return;

  addMessage(question, "user");
  questionInput.value = "";
  setChatEnabled(false);

  const botMessage = addMessage("", "bot");
  const typing = document.createElement("span");
  typing.className = "typing";
  typing.textContent = "OpsPilot is thinking...";
  botMessage.appendChild(typing);

  try {
    const response = await fetch(`${API_BASE}/chat/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId, message: question }),
    });

    if (!response.ok || !response.body) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.detail || "Request failed");
    }

    botMessage.textContent = "";
    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;

      botMessage.textContent += decoder.decode(value, { stream: true });
      scrollChatToBottom();
    }
  } catch (error) {
    botMessage.remove();
    addMessage(`Error: ${error.message}`, "error");
  } finally {
    setChatEnabled(true);
    questionInput.focus();
  }
}

fileInput.addEventListener("change", uploadDocuments);

inputBar.addEventListener("submit", (event) => {
  event.preventDefault();
  sendMessage();
});

questionInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    event.preventDefault();
    sendMessage();
  }
});

uploadLabel.innerHTML = getUploadHint();
showEmptyState(true);
refreshDocs();
