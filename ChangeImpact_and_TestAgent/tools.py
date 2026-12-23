import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from github_pr import GitHubFile
from models import Comparison

MAX_OUTPUT = 16000


class EmptyArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DiffArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")
    file_path: str = Field(min_length=1, max_length=1000)


TOOLS = {
    "get_changed_files": (
        "List changed files in the chosen GitHub PR, pinned branch commits, or tracked working tree. Untracked files are excluded.",
        EmptyArguments,
    ),
    "read_file_diff": (
        "Read the actual diff for one file returned by get_changed_files.",
        DiffArguments,
    ),
    "run_python_tests": (
        "Request human approval to run the predefined Python unittest suite in the repository's tests directory.",
        EmptyArguments,
    ),
}


def tool_definitions() -> list[dict[str, Any]]:
    return [
        {"name": name, "description": description, "input_schema": model.model_json_schema()}
        for name, (description, model) in TOOLS.items()
    ]


def _git(repo: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(repo), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20, check=False,
    )


def _resolve_commit(repo: Path, ref: str, label: str) -> str:
    if ref.startswith("-") or not re.fullmatch(r"[A-Za-z0-9._/-]+", ref) or ".." in ref:
        raise ValueError(f"{label} ref must be a simple commit hash, branch or tag name.")
    commit = _git(repo, ["rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}"])
    if commit.returncode:
        raise ValueError(f"{label} ref was not found. Use an existing local branch, tag or commit.")
    return commit.stdout.strip()


def prepare_repository(
    path: str, base_ref: str, mode: str = "working_tree", feature_ref: str = "HEAD"
) -> tuple[Path, Comparison]:
    repo = Path(path).expanduser().resolve()
    if not repo.is_dir():
        raise ValueError("Repository folder does not exist or is not a directory.")
    if mode not in ("working_tree", "branch"):
        raise ValueError("Comparison mode must be working_tree or branch.")
    try:
        root = _git(repo, ["rev-parse", "--show-toplevel"])
        if root.returncode:
            raise ValueError("The selected folder is not inside a Git repository.")
        repo = Path(root.stdout.strip()).resolve()
        base_commit = _resolve_commit(repo, base_ref, "Base")
        if mode == "branch":
            feature_commit = _resolve_commit(repo, feature_ref, "Feature")
            merge = _git(repo, ["merge-base", "--all", base_commit, feature_commit])
            if merge.returncode:
                raise ValueError("No merge base found. Check the refs and whether the repository is shallow.")
            merge_bases = merge.stdout.splitlines()
            if len(merge_bases) != 1:
                raise ValueError("The branches do not have a single merge base; select a simpler comparison.")
            return repo, Comparison(
                mode="branch", base_ref=base_ref, base_commit=base_commit,
                comparison_base=merge_bases[0], feature_ref=feature_ref,
                feature_commit=feature_commit, merge_base=merge_bases[0],
            )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ValueError("Could not run Git. Check that Git is installed and the repository is accessible.") from error
    return repo, Comparison(
        mode="working_tree", base_ref=base_ref, base_commit=base_commit, comparison_base=base_commit
    )


def _comparison_args(comparison: Comparison) -> list[str]:
    if comparison.mode == "branch":
        if not comparison.feature_commit:
            raise ValueError("Branch comparison is missing its feature commit.")
        return [comparison.comparison_base, comparison.feature_commit]
    return [comparison.comparison_base]


def _changed(repo: Path, comparison: Comparison) -> dict[str, Any]:
    result = _git(repo, [
        "diff", "--no-ext-diff", "--no-textconv", "--no-renames", "--name-status", "-z",
        *_comparison_args(comparison), "--",
    ])
    if result.returncode:
        return {"ok": False, "error": "Git could not list changes for the selected comparison."}
    parts = result.stdout.split("\0")
    files = [{"status": parts[i], "path": parts[i + 1]} for i in range(0, len(parts) - 1, 2) if parts[i]]
    if len(files) > 200:
        return {"ok": False, "error": "More than 200 changed files. Select a smaller change set before reviewing."}
    note = (
        "Committed changes from merge base to feature commit; working-tree changes are excluded."
        if comparison.mode == "branch" else "Untracked files are not included."
    )
    return {"ok": True, "files": files, "note": note}


def execute_tool(
    name: str, arguments: Any, repo: Path | None, comparison: Comparison, allowed_files: set[str],
    github_files: tuple[GitHubFile, ...] | None = None,
) -> dict[str, Any]:
    definition = TOOLS.get(name)
    if not definition:
        return {"ok": False, "error": f"Unknown tool '{name}'. Choose a listed tool."}
    try:
        parsed = definition[1].model_validate(arguments)
    except ValidationError as error:
        issues = "; ".join(
            f"{'.'.join(map(str, item['loc'])) or 'arguments'}: {item['msg']}"
            for item in error.errors(include_input=False)
        )
        return {"ok": False, "error": f"Invalid arguments for {name}: {issues}"}
    try:
        if comparison.mode == "github_pr":
            if github_files is None:
                return {"ok": False, "error": "The GitHub comparison snapshot is unavailable; start a new investigation."}
            if name == "get_changed_files":
                files = [
                    {"status": item.status, "path": item.path, **({"previous_path": item.previous_path} if item.previous_path else {})}
                    for item in github_files
                ]
                allowed_files.clear()
                allowed_files.update(item.path for item in github_files)
                return {
                    "ok": True, "files": files,
                    "note": "GitHub snapshot from merge base to pinned PR head. Listed files are not inspected until their patches are read.",
                }
            if name == "read_file_diff" and isinstance(parsed, DiffArguments):
                if parsed.file_path not in allowed_files:
                    return {"ok": False, "error": "Choose a file returned by get_changed_files first."}
                item = next((file for file in github_files if file.path == parsed.file_path), None)
                if item is None or item.patch is None:
                    return {"ok": False, "error": "GitHub did not provide a textual patch for this file; it may be binary or too large."}
                return {
                    "ok": True, "file_path": item.path, "diff": item.patch[:MAX_OUTPUT],
                    "truncated": len(item.patch) > MAX_OUTPUT,
                    "note": "GitHub-provided patches can omit context or be incomplete; verify them on GitHub.",
                }
            return {"ok": False, "error": "Tests require explicit user approval before execution."}
        if repo is None:
            return {"ok": False, "error": "A local repository is required for this comparison."}
        if name == "get_changed_files":
            result = _changed(repo, comparison)
            if result["ok"]:
                allowed_files.clear()
                allowed_files.update(item["path"] for item in result["files"])
            return result
        if name == "read_file_diff" and isinstance(parsed, DiffArguments):
            if parsed.file_path not in allowed_files:
                return {"ok": False, "error": "Choose a file returned by get_changed_files first."}
            result = _git(repo, [
                "--literal-pathspecs", "diff", "--no-ext-diff", "--no-textconv", "--no-color",
                "--no-renames", *_comparison_args(comparison), "--", parsed.file_path,
            ])
            if result.returncode:
                return {"ok": False, "error": "Git could not read this file's diff."}
            return {
                "ok": True, "file_path": parsed.file_path, "diff": result.stdout[:MAX_OUTPUT],
                "truncated": len(result.stdout) > MAX_OUTPUT,
            }
        return {"ok": False, "error": "Tests require explicit user approval before execution."}
    except (OSError, subprocess.TimeoutExpired):
        return {"ok": False, "error": "Git could not complete the request. Check Git availability and try again."}


def _checkout_error(repo: Path, comparison: Comparison) -> str | None:
    try:
        head = _git(repo, ["rev-parse", "--verify", "HEAD"])
        if head.returncode or head.stdout.strip() != comparison.feature_commit:
            return "Check out the selected feature commit before running tests; no tests were run."
        status = _git(repo, ["status", "--porcelain=v1", "--untracked-files=normal", "--ignore-submodules=none"])
        if status.returncode:
            return "Could not check the working tree; no tests were run."
        if status.stdout:
            return "The checkout has uncommitted or untracked changes; use a clean checkout before running tests."
    except (OSError, subprocess.TimeoutExpired):
        return "Could not check the working tree; verify Git is available before running tests."
    return None


def run_approved_tests(repo: Path | None, comparison: Comparison | None = None) -> dict[str, Any]:
    if repo is None:
        return {"ok": False, "error": "No local repository was provided; no tests were run. Provide a clean checkout of the pinned PR commit."}
    if comparison and comparison.mode in ("branch", "github_pr"):
        error = _checkout_error(repo, comparison)
        if error:
            return {"ok": False, "error": error}
    if not (repo / "tests").is_dir():
        return {"ok": False, "error": "No tests directory found at the repository root; no tests were run."}
    command = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"]
    try:
        result = subprocess.run(
            command, cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60, check=False,
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "Tests exceeded the 60-second timeout. Check for remaining child processes."}
    except OSError:
        return {"ok": False, "error": "Could not start Python. Verify the app's Python environment."}
    output = result.stdout + result.stderr
    match = re.search(r"\bRan\s+(\d+)\s+tests?\b", output)
    count = int(match.group(1)) if match else None
    result_data = {
        "ok": result.returncode == 0 and count is not None and count > 0,
        "exit_code": result.returncode, "tests_run": count,
        "output": output[:MAX_OUTPUT], "truncated": len(output) > MAX_OUTPUT,
        "note": "No tests were confirmed; check the output." if count is None or count == 0 else "",
    }
    if comparison and comparison.mode in ("branch", "github_pr"):
        error = _checkout_error(repo, comparison)
        result_data["tested_commit"] = comparison.feature_commit if not error else None
        if error:
            result_data["ok"] = False
            result_data["note"] = "Tests ran, but the checkout could not be verified clean at the pinned commit afterward."
    return result_data
