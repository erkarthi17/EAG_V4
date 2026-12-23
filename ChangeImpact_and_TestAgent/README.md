# Change Impact & Test Agent

A small local web app that uses Gemini to inspect a Git change, request a predefined test, and explain what the evidence does—and does not—show. The agent chooses tools; Python executes them. Tests require explicit approval.

Choose a GitHub PR link, a local branch comparison, or local working-tree changes. GitHub PR review does not require a local clone unless you want to run tests.

The app also has an offline **mock** mode for checking the interface. Mock decisions are simulated and do **not** satisfy the assignment's real-LLM requirement.

## What this assignment adds

| Requirement | Implementation |
|---|---|
| An agentic app | Local browser interface and Python backend. |
| Multiple LLM calls with all prior interaction | Each model request contains the initial user request, every earlier model decision, tool result, and approval decision. |
| Show the agent's steps | The activity panel displays each decision summary, tool call, arguments, result, approval, and final answer. |
| At least three custom tools | `get_changed_files`, `read_file_diff`, and `run_python_tests`, described below. |
| Named tools, schemas, useful errors | Pydantic input schemas and descriptions are included in every model request; errors are displayed and returned to the model. |
| Keep it simple | One repository, three tools, one predefined test suite, no vector database or RAG. |

Decision summaries explain what the agent chose; they are not private model chain-of-thought. A real model may choose a different order or stop without using every tool. For the assignment demo, request all three and verify the trace.

## Prerequisites

- Windows, Python 3.10+ and Git on `PATH`.
- For real LLM calls: a Gemini API key and a model available to your account.
- Use a **synthetic repository** for the demo. In Gemini mode, the question, file names, diffs, and test output are sent to Google. There is **no automatic redaction**; review the data before starting and never use secrets or confidential code.

## Setup

In PowerShell, from this folder:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

By default `.env` uses `MODEL_PROVIDER=mock`. For a real assignment run, edit your local `.env`:

```text
MODEL_PROVIDER=gemini
GEMINI_API_KEY=<your Gemini API key>
GEMINI_MODEL=gemini-3.5-flash-lite
GITHUB_TOKEN=<optional GitHub token for private repositories>
```

Use your own credentials, never commit `.env`, and adjust the model if it is unavailable to your account. The GitHub token stays on the backend; do not enter it into the PR URL, question, or browser form. For a fine-grained token, grant access only to the required repositories with **Pull requests: read** and **Contents: read** permissions. Public PRs can be read without a token, subject to GitHub's rate limits. Restart the backend after changing `.env`.

The backend sends requests to Gemini's OpenAI-compatible API. Provider availability, rate limits, privacy terms, and costs depend on your account.

Start the app:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8010
```

Open `http://127.0.0.1:8010`. The badge identifies **Mock** or **Gemini**. Changing `.env` requires restarting the backend.

## Create and run the synthetic demo

Choose a **new folder that does not exist**. This command initializes a separate synthetic Git repository, creates a baseline on `main`, and commits a change to `calculator.py` on `feature/changeimpact-demo`:

```powershell
.\.venv\Scripts\python.exe demo\create_demo.py C:\temp\change-impact-demo
```

The script refuses to overwrite an existing folder. In the app:

1. Select **Local branch review** and enter that folder as the repository, with base `main` and feature `feature/changeimpact-demo` (or `HEAD`).
2. Ask: `Inspect the changed file, explain the impact, and request the Python tests.`
3. If using Gemini, acknowledge that evidence will be sent to Google; click **Start investigation**.
4. Follow the activity trace. When prompted, inspect the displayed test command and choose **Approve and run tests** or **Decline**.
5. Verify the tool results and final answer. Download the conversation for the assignment; **inspect it for sensitive data before publishing**.

The synthetic diff changes subtraction to addition. The sample unittest checks `add(2, 3) == 5`. An approved run should report one passing test; declining must not run it.

## Review a GitHub pull request

1. Select **GitHub pull request link** and enter a URL such as `https://github.com/owner/repository/pull/123`. Only GitHub.com PR URLs without query strings or fragments are accepted. GitHub Enterprise Server is not supported.
2. Optionally enter a local repository folder if you want to run tests. It must have the PR's exact head commit checked out, with no tracked or untracked changes. The app does not fetch or change your checkout.
3. Confirm Gemini sharing when using the real model and start the investigation. The backend reads the PR's base and head from GitHub, gets their comparison, and checks that the PR did not change during retrieval. The activity panel shows the pinned commits and merge base.
4. Follow the tool trace and approve tests only if you trust the checkout. If no folder was supplied, decline the test request and start a new investigation with a matching checkout when testing is needed.
5. At completion, the app checks whether the PR base or head changed and displays a warning if it did or if the check failed. The PR can change again afterward; check GitHub before acting on the result.

The app reads GitHub data but does not comment on, approve, or merge the PR. It accepts at most 200 changed files and rejects incomplete file lists. The agent chooses which patches to inspect and may not inspect every file, especially with the eight-call limit. GitHub may omit patches for binary or large files, or provide incomplete patches; these limitations are reported and should be checked on GitHub. App-side diff output is also limited to 16,000 characters per file.

## Review a local feature branch

1. Create your feature branch and commit the changes you want reviewed. Only committed changes are included in PR review; staged, unstaged, and untracked files are not. An entirely untracked project folder is also excluded until committed.
2. Open a PR through your normal GitHub workflow. Local branch mode does not inspect the PR; use GitHub PR link mode to do that.
3. Make sure your local refs represent the PR's actual base and head. For example, fetch the remote if needed and use `origin/main` as the base, or update your local `main` through your usual workflow. Verify the feature branch has your intended commits.
4. In the app, enter the repository root, select **PR review**, and set base to `main` (or `origin/main`) and feature to `feature/changeimpactandtestagent` (or `HEAD` when that branch is checked out). The app shows the resolved base commit, feature commit and merge base.
5. To run tests, check out the pinned feature commit and ensure `git status` shows no tracked or untracked changes. Approve only a trusted suite. The predefined command discovers Python unittests under the repository root's `tests` folder; it is not a general test runner.

The comparison is **merge base → feature commit**, so commits made only on the base branch do not appear as feature changes. The resolved commits stay fixed for that investigation even if refs move. Local refs can be stale or differ from the actual PR; the app neither fetches nor verifies GitHub's PR base or head.

For the earlier workflow, select **Working tree**, choose a base commit, and review the current net tracked changes. This mode includes staged and unstaged tracked changes, excludes untracked files, and is not pinned to a snapshot. Tests run on the current checkout after approval.

## How the program flows

```text
Browser: mode + PR URL or local refs + optional repository + question + Gemini-sharing acknowledgement
  -> POST /api/investigations
  -> backend reads the GitHub PR or validates local Git refs, then pins comparison commits
  -> model call 1: initial request + tool definitions
  -> model chooses get_changed_files
  -> backend runs Git, displays the tool result, and appends it to conversation history
  -> model call 2: original request + first model decision + first tool result
  -> model may choose read_file_diff
  -> backend displays the actual diff and appends the result
  -> model calls again with the complete conversation
  -> model may request run_python_tests
  -> browser pauses for your approval; the backend runs nothing before approval
  -> approval/decline and tool result join the conversation
  -> model calls again and may finish with an evidence-based report
  -> for GitHub PRs, the app checks for updated base/head commits and displays the result
```

This sequence is illustrative: Gemini decides its own next action. The backend caps the investigation at eight model calls and requires at least one tool attempt before accepting a final answer. Each request includes the full conversation as structured JSON; it does not depend on provider-side memory. History is kept in server memory for the current run only.

## Custom tools

| Tool | Input schema | Result and example error |
|---|---|---|
| `get_changed_files` | `{}` | Changed files from the pinned GitHub PR or local merge-base comparison, or tracked working-tree changes against the base. Error: the comparison is unavailable. |
| `read_file_diff` | `{"file_path": "string"}` | Actual Git diff, limited to a file previously returned by `get_changed_files`. Error: choose a listed file first. |
| `run_python_tests` | `{}` | After approval, runs `python -m unittest discover -s tests -p test_*.py` with the app's Python interpreter. Error: no `tests` folder, timeout, or user declined. Zero discovered tests are **not** treated as success. |

The GitHub and local branch comparisons exclude all uncommitted changes. Working-tree mode compares tracked staged and unstaged changes relative to the selected commit and excludes untracked files; its results are not an atomic snapshot. Diff and test output are truncated at 16,000 characters, with a truncation flag.

## Files

| File | Purpose |
|---|---|
| `static/index.html`, `static/app.js`, `static/style.css` | Form, activity trace, approval controls, and conversation download. |
| `app.py` | Local HTTP endpoints and request validation. |
| `agent.py` | Bounded model/tool loop, per-investigation history, and approval handling. |
| `providers.py` | Gemini and explicitly simulated mock providers. |
| `github_pr.py` | GitHub PR URL validation, pinned comparison, and update checks. |
| `models.py`, `tools.py` | Decision schemas and the three deterministic tool functions. |
| `demo/create_demo.py` | Creates the separate synthetic Git repository. |
| `tests/test_prototype.py` | Offline tests for Git evidence, approval, history, errors, and provider request shape. |

## Run the prototype tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The tests use temporary synthetic repositories and mocked provider and GitHub responses; they do not call Gemini or GitHub.

## Safety and limitations

- Only use this local prototype on a trusted machine. It has **no user authentication**, persistent storage, or sandbox. Anyone with local access to the app can start investigations.
- Approved tests execute repository code with your account's permissions and may modify files, access the network, or start child processes. Only approve trusted test suites. A timeout cannot guarantee child processes are terminated.
- In GitHub PR and local branch review, the app checks `HEAD` and checkout cleanliness before and after the test. Ignored files can still affect tests, and concurrent or transient changes between checks may go undetected; this is not an isolated or reproducible test environment.
- Tool output and model-generated answers can contain sensitive data. The export includes full conversation and tool output; inspect it before sharing.
- Tool outputs are evidence, not proof of overall correctness. The model's conclusions can still be wrong; review the diff and actual test output yourself.
- Repository content is untrusted. Prompt instructions and restricted tools reduce prompt-injection risk but do not guarantee protection.
- This prototype does not execute arbitrary shell commands, modify Git history, or automatically fix code.
