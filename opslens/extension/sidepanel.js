import { investigate } from "./api_client.js";
import { redact } from "./redaction.js";

const MAX_TEXT = 8000;
const $ = (id) => document.getElementById(id);
const views = ["input-view", "loading-view", "error-view", "result-view"];

let lastPayload = null;
let lastReport = null;

function show(id) {
  views.forEach((v) => ($(v).hidden = v !== id));
}

function refreshPreview() {
  const raw = $("error-text").value;
  $("sanitized").value = redact(raw.trim());
  $("count").textContent = raw.length;
  $("count").parentElement.classList.toggle("over", raw.length > MAX_TEXT);
  $("empty-hint").hidden = raw.trim().length > 0;
}

function validate() {
  const text = $("error-text").value.trim();
  if (!text) return "Please provide some error text to investigate.";
  if ($("error-text").value.length > MAX_TEXT) return `Text is too long (max ${MAX_TEXT} characters). Please trim it.`;
  return null;
}

function buildPayload() {
  return {
    error_text: redact($("error-text").value.trim()),
    context: redact($("context").value.trim()),
    environment: $("environment").value.trim(),
    include_diagnostics: $("diagnostics").checked,
  };
}

async function run(payload) {
  show("loading-view");
  $("stream-output").textContent = "";
  $("stream-status").textContent = "Investigating…";
  try {
    lastReport = await investigate(payload, (event) => {
      if (event.type === "token") $("stream-output").textContent += event.text;
      if (event.type === "retry") {
        $("stream-status").textContent = `Schema validation failed: ${event.message} Retrying once…`;
        $("stream-output").textContent = "";
      }
    });
    renderReport(lastReport);
    show("result-view");
  } catch (e) {
    $("error-msg").textContent = e.message;
    show("error-view");
  }
}

function el(tag, text, cls) {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  if (cls) n.className = cls;
  return n;
}

function listCard(title, items) {
  const card = el("div", undefined, "card");
  card.append(el("h3", title));
  if (!items?.length) {
    card.append(el("p", "None.", "note"));
  } else {
    const ul = el("ul");
    items.forEach((i) => ul.append(el("li", i)));
    card.append(ul);
  }
  return card;
}

// All model output goes through textContent; never innerHTML.
function renderReport(r) {
  const root = $("report");
  root.replaceChildren();

  const head = el("div", undefined, "card");
  head.append(el("h3", "Summary"), el("span", r.category, "badge"), el("p", r.summary));
  root.append(head);

  root.append(listCard("Evidence (from your input)", r.evidence));

  const hyp = el("div", undefined, "card");
  hyp.append(el("h3", "Hypotheses (unconfirmed)"));
  if (!r.hypotheses.length) hyp.append(el("p", "None.", "note"));
  r.hypotheses.forEach((h) => {
    const d = el("div", undefined, "hyp");
    d.append(el("span", h.confidence, `badge ${h.confidence}`), el("b", ` ${h.description}`), el("div", h.reasoning));
    hyp.append(d);
  });
  root.append(hyp);

  root.append(
    listCard("Missing information", r.missing_information),
    listCard("Diagnostic steps", r.diagnostic_steps),
    listCard("Remediation options (review before acting)", r.remediation_options),
    listCard("Limitations", r.limitations),
  );
}

function toMarkdown(r) {
  const list = (a) => (a.length ? a.map((i) => `- ${i}`).join("\n") : "_None_");
  return [
    "# OpsLens Investigation Report",
    `**Category:** ${r.category}`,
    `## Summary\n${r.summary}`,
    `## Evidence\n${list(r.evidence)}`,
    `## Hypotheses (unconfirmed)\n${
      r.hypotheses.length
        ? r.hypotheses.map((h) => `- **[${h.confidence}]** ${h.description}\n  - ${h.reasoning}`).join("\n")
        : "_None_"
    }`,
    `## Missing information\n${list(r.missing_information)}`,
    `## Diagnostic steps\n${list(r.diagnostic_steps)}`,
    `## Remediation options\n${list(r.remediation_options)}`,
    `## Limitations\n${list(r.limitations)}`,
    "_AI-generated; verify before acting._",
  ].join("\n\n");
}

function loadSelection(sel) {
  if (!sel?.text) return;
  $("error-text").value = sel.text;
  show("input-view");
  refreshPreview();
}

$("error-text").addEventListener("input", refreshPreview);

$("submit").addEventListener("click", () => {
  const problem = validate();
  $("validation").hidden = !problem;
  if (problem) {
    $("validation").textContent = problem;
    return;
  }
  lastPayload = buildPayload();
  run(lastPayload);
});

$("retry").addEventListener("click", () => run(lastPayload));
$("back").addEventListener("click", () => show("input-view"));
$("new").addEventListener("click", () => {
  $("error-text").value = "";
  $("context").value = "";
  refreshPreview();
  show("input-view");
});

$("copy").addEventListener("click", async () => {
  await navigator.clipboard.writeText(toMarkdown(lastReport));
  $("copy").textContent = "Copied!";
  setTimeout(() => ($("copy").textContent = "Copy report"), 1500);
});

$("download").addEventListener("click", () => {
  const url = URL.createObjectURL(new Blob([toMarkdown(lastReport)], { type: "text/markdown" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = "opslens-report.md";
  a.click();
  URL.revokeObjectURL(url);
});

chrome.storage.session.get("selection").then(({ selection }) => loadSelection(selection));
chrome.storage.onChanged.addListener((changes, area) => {
  if (area === "session" && changes.selection) loadSelection(changes.selection.newValue);
});

refreshPreview();
