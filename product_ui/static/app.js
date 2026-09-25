const fileInput = document.getElementById("fileInput");
const sourcePreview = document.getElementById("sourcePreview");
const runButton = document.getElementById("runButton");
const statusText = document.getElementById("statusText");
const statusMessage = document.getElementById("statusMessage");
const statusDot = document.getElementById("statusDot");
const progressBar = document.getElementById("progressBar");
const logTail = document.getElementById("logTail");
const resultSection = document.getElementById("resultSection");
const modelViewer = document.getElementById("modelViewer");
const downloadButton = document.getElementById("downloadButton");
const preparedImage = document.getElementById("preparedImage");
const previewGrid = document.getElementById("previewGrid");
const resultMeta = document.getElementById("resultMeta");

let currentFile = null;
let pollTimer = null;

const stageProgress = {
  QUEUED: 5,
  STARTING: 10,
  GENERATING_3D: 35,
  SMART_MESH: 72,
  FINALIZING: 90,
  SUCCESS: 100,
  FAILED: 100,
};

fileInput.addEventListener("change", () => {
  currentFile = fileInput.files[0] || null;
  runButton.disabled = !currentFile;
  resultSection.classList.add("hidden");
  if (currentFile) {
    sourcePreview.src = URL.createObjectURL(currentFile);
    sourcePreview.classList.remove("hidden");
    setStatus("READY", currentFile.name, "idle", 0);
  } else {
    sourcePreview.classList.add("hidden");
    setStatus("Waiting for image", "Choose one PNG or JPG.", "idle", 0);
  }
});

runButton.addEventListener("click", async () => {
  if (!currentFile) return;
  runButton.disabled = true;
  resultSection.classList.add("hidden");
  setStatus("Uploading", "Sending image to the local product shell.", "running", 2);
  const form = new FormData();
  form.append("file", currentFile);
  try {
    const response = await fetch("/api/jobs", { method: "POST", body: form });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.detail || "Upload failed");
    pollJob(payload.job_id);
  } catch (err) {
    failUI(err.message);
  }
});

async function pollJob(jobId) {
  clearTimeout(pollTimer);
  try {
    const response = await fetch(`/api/jobs/${jobId}`, { cache: "no-store" });
    const job = await response.json();
    if (!response.ok) throw new Error(job.detail || "Status request failed");
    const progress = stageProgress[job.stage] ?? 15;
    const stateClass = job.status === "FAILED" ? "failed" : job.status === "SUCCESS" ? "success" : "running";
    setStatus(job.stage.replaceAll("_", " "), job.message || "", stateClass, progress);
    logTail.textContent = (job.log_tail || []).join("\n") || "Waiting for pipeline output...";

    if (job.status === "SUCCESS") {
      await loadResult(jobId);
      runButton.disabled = false;
      return;
    }
    if (job.status === "FAILED") {
      runButton.disabled = false;
      return;
    }
    pollTimer = setTimeout(() => pollJob(jobId), 1500);
  } catch (err) {
    failUI(err.message);
  }
}

async function loadResult(jobId) {
  const response = await fetch(`/api/jobs/${jobId}/result`, { cache: "no-store" });
  const result = await response.json();
  if (!response.ok) throw new Error(result.detail || "Result unavailable");

  const bust = `?v=${Date.now()}`;
  modelViewer.src = result.asset_url + bust;
  downloadButton.href = result.download_url;
  preparedImage.src = result.prepared_url + bust;
  previewGrid.replaceChildren();
  result.preview_urls.forEach((url, index) => {
    const img = document.createElement("img");
    img.src = url + bust;
    img.alt = `Preview ${index + 1}`;
    previewGrid.appendChild(img);
  });
  resultMeta.textContent =
    `${result.decision || "final"} · ${result.background_removal_applied ? "background removed" : "source alpha reused"}`;
  resultSection.classList.remove("hidden");
  resultSection.scrollIntoView({ behavior: "smooth", block: "start" });
}

function setStatus(title, message, cls, progress) {
  statusText.textContent = title;
  statusMessage.textContent = message;
  statusDot.className = `status-dot ${cls}`;
  progressBar.style.width = `${progress}%`;
}

function failUI(message) {
  setStatus("FAILED", message, "failed", 100);
  logTail.textContent = message;
  runButton.disabled = false;
}
