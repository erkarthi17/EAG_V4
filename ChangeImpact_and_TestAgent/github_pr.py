import re
from dataclasses import dataclass
from typing import Any

import httpx

from models import Comparison


class GitHubError(Exception):
    pass


@dataclass(frozen=True)
class GitHubFile:
    path: str
    status: str
    patch: str | None
    previous_path: str | None = None


@dataclass(frozen=True)
class PullRequest:
    base_commit: str
    base_ref: str
    feature_commit: str
    feature_ref: str
    changed_files: int


def _pr_path(url: str) -> str:
    match = re.fullmatch(
        r"https://github\.com/([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9_.-]{1,100})/pull/([1-9][0-9]*)/?",
        url,
        re.IGNORECASE,
    )
    if not match or match.group(2) in (".", ".."):
        raise ValueError("Use a GitHub PR URL like https://github.com/owner/repository/pull/123, without a query or fragment.")
    owner, repo, number = match.groups()
    return f"/repos/{owner}/{repo}/pulls/{number}"


def _get(path: str, token: str) -> dict[str, Any]:
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        response = httpx.get(
            "https://api.github.com" + path, headers=headers, timeout=20, follow_redirects=False
        )
    except httpx.RequestError as error:
        raise GitHubError("Could not reach GitHub. Check your connection and retry.") from error
    if response.status_code in (401, 403, 404):
        raise GitHubError(
            "GitHub denied access or the PR was not found. Check the URL, token permissions, and rate limits."
        )
    if response.status_code != 200:
        raise GitHubError(f"GitHub returned HTTP {response.status_code}. Check the PR and retry.")
    try:
        data = response.json()
    except ValueError as error:
        raise GitHubError("GitHub returned an invalid response. Retry the investigation.") from error
    if not isinstance(data, dict):
        raise GitHubError("GitHub returned an invalid response. Retry the investigation.")
    return data


def _sha(value: Any) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-fA-F]{40}", value):
        raise GitHubError("GitHub returned an invalid commit ID; no comparison was started.")
    return value.lower()


def _pull_request(path: str, token: str) -> PullRequest:
    data = _get(path, token)
    try:
        base, head, count = data["base"], data["head"], data["changed_files"]
        if not isinstance(base["ref"], str) or not isinstance(head["ref"], str):
            raise TypeError
        if not isinstance(count, int) or isinstance(count, bool) or count < 0:
            raise TypeError
        return PullRequest(_sha(base["sha"]), base["ref"], _sha(head["sha"]), head["ref"], count)
    except (KeyError, TypeError) as error:
        raise GitHubError("GitHub returned incomplete PR details; no comparison was started.") from error


def prepare_github_pr(url: str, token: str) -> tuple[Comparison, tuple[GitHubFile, ...]]:
    path = _pr_path(url)
    pr = _pull_request(path, token)
    if pr.changed_files > 200:
        raise GitHubError("The PR has more than 200 changed files; review a smaller change set.")
    repo_path = path.rsplit("/pulls/", 1)[0]
    data = _get(f"{repo_path}/compare/{pr.base_commit}...{pr.feature_commit}?per_page=100&page=1", token)
    try:
        merge_base = _sha(data["merge_base_commit"]["sha"])
        files = data["files"]
        if not isinstance(files, list) or len(files) != pr.changed_files:
            raise GitHubError("GitHub returned an incomplete changed-file list; retry or review a smaller PR.")
        changed = []
        for item in files:
            name, status = item["filename"], item["status"]
            patch, previous = item.get("patch"), item.get("previous_filename")
            if not isinstance(name, str) or not name or not isinstance(status, str):
                raise TypeError
            if patch is not None and not isinstance(patch, str):
                raise TypeError
            if previous is not None and not isinstance(previous, str):
                raise TypeError
            changed.append(GitHubFile(name, status, patch, previous))
    except (KeyError, TypeError) as error:
        raise GitHubError("GitHub returned an incomplete comparison; retry the investigation.") from error
    if _pull_request(path, token) != pr:
        raise GitHubError("The PR changed while its details were being fetched. Start a new investigation.")
    comparison = Comparison(
        mode="github_pr", base_ref=pr.base_ref, base_commit=pr.base_commit,
        comparison_base=merge_base, feature_ref=pr.feature_ref, feature_commit=pr.feature_commit,
        merge_base=merge_base, pr_url=url.rstrip("/"),
    )
    return comparison, tuple(changed)


def github_pr_status(comparison: Comparison, token: str) -> str:
    if not comparison.pr_url:
        raise ValueError("GitHub comparison is missing its PR URL.")
    current = _pull_request(_pr_path(comparison.pr_url), token)
    if (
        current.base_commit != comparison.base_commit
        or current.feature_commit != comparison.feature_commit
        or current.base_ref != comparison.base_ref
        or current.feature_ref != comparison.feature_ref
    ):
        return "The PR base or head changed since this review started. Start a new investigation for the latest changes."
    return "The PR base and head still match the reviewed commits as of this check."
