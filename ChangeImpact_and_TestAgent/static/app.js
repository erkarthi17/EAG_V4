const $ = (id) => document.getElementById(id);
let sessionId = null;
let busy = false;

function updateComparisonMode() {
  const mode = $("comparison-mode").value;
  const branch = mode === "branch";
  const github = mode === "github_pr";
  $("pr-field").hidden = !github;
  $("base-field").hidden = github;
  $("feature-field").hidden = !branch;
  $("repo-label").textContent = github
    ? "Local repository folder (optional; required for tests)"
    : "Local repository folder";
  $("comparison-hint").textContent = github
    ? "Reads the PR from GitHub and reviews its pinned commits. Configure a backend token for private repositories."
    : branch
      ? "Compares committed changes from the merge base to the feature commit. Local refs are not checked against GitHub."
      : "Compares tracked working-tree changes against the base commit. Untracked files are excluded.";
}

$("comparison-mode").addEventListener("change", updateComparisonMode);
updateComparisonMode();

async function request(path, body) {
  const options = body === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error("Cannot reach the local backend. Check that it is running.");
  }
  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error(`The backend returned an invalid response (HTTP ${response.status}).`);
  }
  if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "The request was rejected.");
  return data;
}

function eventCard(event) {
  let title = event.type;
  let content = "";
  if (event.type === "decision") {
    title = `Model call ${event.number}: ${event.action === "tool" ? event.tool_name : "finish"}`;
    content = event.reason;
  } else if (event.type === "tool_call") {
    title = `Tool call: ${event.name}`;
    content = JSON.stringify(event.arguments, null, 2);
  } else if (event.type === "tool_result") {
    title = `Tool result: ${event.name}`;
    content = JSON.stringify(event.result, null, 2);
  } else if (event.type === "final") {
    title = "Final answer";
    content = event.answer;
  } else {
    title = event.type === "approval_required" ? "Waiting for your approval" : "Agent update";
    content = event.message || "";
  }
  const card = document.createElement("article");
  card.className = "event";
  const heading = document.createElement("h3");
  heading.textContent = title;
  const text = document.createElement("pre");
  text.textContent = content;
  card.append(heading, text);
  $("trace").append(card);
}

function showError(error) {
  $("error").textContent = error.message;
  $("error").hidden = false;
  $("status").textContent = "Investigation stopped.";
  busy = false;
  $("start").disabled = false;
}

async function advance() {
  while (true) {
    $("status").textContent = "Waiting for the next model decision...";
    const data = await request(`/api/investigations/${sessionId}/step`, {});
    data.events.forEach(eventCard);
    if (data.pending_approval) {
      $("approval").hidden = false;
      $("status").textContent = "Waiting for your decision on the test run.";
      return;
    }
    if (data.finished) {
      $("status").textContent = "Investigation complete. Verify conclusions against the evidence.";
      busy = false;
      $("start").disabled = false;
      return;
    }
  }
}

$("start").addEventListener("click", async () => {
  if (busy) return;
  $("error").hidden = true;
  $("trace").replaceChildren();
  $("approval").hidden = true;
  $("export").disabled = true;
  $("start").disabled = true;
  busy = true;
  try {
    const data = await request("/api/investigations", {
      repo_path: $("repo").value.trim(),
      pr_url: $("comparison-mode").value === "github_pr" ? $("pr-url").value.trim() : "",
      base_ref: $("comparison-mode").value === "github_pr" ? "HEAD" : $("base").value.trim(),
      comparison_mode: $("comparison-mode").value,
      feature_ref: $("comparison-mode").value === "branch" ? $("feature").value.trim() : "HEAD",
      question: $("question").value.trim(),
      share_confirmed: $("share").checked,
    });
    sessionId = data.id;
    $("export").disabled = false;
    const comparison = data.comparison;
    const scope = comparison.mode === "github_pr"
      ? `GitHub PR: ${comparison.pr_url}\nBase ${comparison.base_ref}: ${comparison.base_commit}\nHead ${comparison.feature_ref}: ${comparison.feature_commit}\nMerge base: ${comparison.merge_base}\nThe PR may change after the snapshot. The agent may not inspect every changed file.`
      : comparison.mode === "branch"
      ? `Base ${comparison.base_ref}: ${comparison.base_commit}\nFeature ${comparison.feature_ref}: ${comparison.feature_commit}\nMerge base: ${comparison.merge_base}\nLocal refs are not verified against a remote PR.`
      : `Working tree compared with ${comparison.base_ref}: ${comparison.base_commit}; untracked files are excluded.`;
    $("approval-scope").textContent = comparison.mode === "github_pr" && !data.repo
      ? "No local repository was provided. Decline and start a new investigation with a matching checkout to run tests."
      : comparison.mode === "branch" || comparison.mode === "github_pr"
      ? "The pinned feature commit must be checked out with no tracked or untracked changes. Ignored files may still affect tests."
      : "Tests run against the current working tree, which may include uncommitted changes.";
    $("approve").disabled = comparison.mode === "github_pr" && !data.repo;
    eventCard({
      type: "start",
      message: `${data.simulated ? "MOCK MODE: simulated decisions, not a real LLM.\n" : ""}Local repository: ${data.repo || "not provided"}\n${scope}`,
    });
    await advance();
  } catch (error) {
    showError(error);
  }
});

async function answerApproval(approved) {
  $("approve").disabled = true;
  $("decline").disabled = true;
  try {
    const data = await request(`/api/investigations/${sessionId}/approval`, { approved });
    data.events.forEach(eventCard);
    $("approval").hidden = true;
    await advance();
  } catch (error) {
    showError(error);
  } finally {
    $("approve").disabled = false;
    $("decline").disabled = false;
  }
}

$("approve").addEventListener("click", () => answerApproval(true));
$("decline").addEventListener("click", () => answerApproval(false));
$("export").addEventListener("click", async () => {
  try {
    const data = await request(`/api/investigations/${sessionId}/export`);
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = "change-impact-conversation.json";
    link.click();
    URL.revokeObjectURL(url);
  } catch (error) {
    showError(error);
  }
});

try {
  const config = await request("/api/config");
  $("provider").textContent = config.simulated ? "Mock mode · simulated" : "Gemini · real model";
} catch (error) {
  $("provider").textContent = "Provider unavailable";
  showError(error);
}
