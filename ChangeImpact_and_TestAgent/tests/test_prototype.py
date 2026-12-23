import asyncio
import json
import subprocess
import sys
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app import app, get_provider, sessions
from models import Decision
from providers import GeminiProvider, MockProvider, ProviderError, Settings
from tools import execute_tool, prepare_repository, run_approved_tests


@pytest.fixture
def repository(tmp_path):
    repo = tmp_path / "synthetic-repo"
    repo.mkdir()
    (repo / "tests").mkdir()
    (repo / ".gitignore").write_text("__pycache__/\ntest-ran-marker\n", encoding="utf-8")
    (repo / "calculator.py").write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")
    (repo / "tests" / "test_calculator.py").write_text(
        "import unittest\nfrom pathlib import Path\nfrom calculator import add\n\n"
        "class CalculatorTest(unittest.TestCase):\n"
        "    def test_add(self):\n"
        "        Path('test-ran-marker').write_text('yes')\n"
        "        self.assertEqual(add(2, 3), 5)\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(
        [
            "git", "-C", str(repo), "-c", "user.name=Demo", "-c", "user.email=demo@example.invalid",
            "-c", "core.hooksPath=" + str(tmp_path / "no-hooks"), "commit", "-qm", "Synthetic baseline",
        ],
        check=True,
    )
    (repo / "calculator.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    return repo


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, encoding="utf-8"
    ).stdout.strip()


def commit(repo, message):
    git(
        repo, "-c", "user.name=Demo", "-c", "user.email=demo@example.invalid",
        "-c", f"core.hooksPath={repo / 'no-hooks'}", "commit", "-qm", message,
        "-m", "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>",
    )


@pytest.fixture
def branched_repository(repository):
    git(repository, "branch", "-M", "main")
    git(repository, "switch", "-qc", "feature/example")
    git(repository, "add", "calculator.py")
    commit(repository, "Synthetic feature")
    git(repository, "switch", "-q", "main")
    (repository / "main-only.txt").write_text("base branch change\n", encoding="utf-8")
    git(repository, "add", "main-only.txt")
    commit(repository, "Synthetic base change")
    git(repository, "switch", "-q", "feature/example")
    return repository


@pytest.fixture(autouse=True)
def clear_state():
    yield
    app.dependency_overrides.clear()
    sessions.clear()


def use(provider):
    app.dependency_overrides[get_provider] = lambda: provider


def start(client, repo, **kwargs):
    return client.post("/api/investigations", json={"repo_path": str(repo), **kwargs})


def test_git_tools_read_actual_diff_and_reject_unlisted_path(repository):
    (repository / "untracked.txt").write_text("not staged", encoding="utf-8")
    repo, commit = prepare_repository(str(repository), "HEAD")
    allowed = set()
    changed = execute_tool("get_changed_files", {}, repo, commit, allowed)
    assert changed["files"] == [{"status": "M", "path": "calculator.py"}]
    diff = execute_tool("read_file_diff", {"file_path": "calculator.py"}, repo, commit, allowed)
    assert "-    return a - b" in diff["diff"]
    assert "+    return a + b" in diff["diff"]
    assert "returned by get_changed_files" in execute_tool(
        "read_file_diff", {"file_path": "../outside"}, repo, commit, allowed
    )["error"]
    assert "Invalid arguments" in execute_tool("get_changed_files", {"unexpected": True}, repo, commit, allowed)["error"]


def test_branch_diff_uses_merge_base_pins_commits_and_excludes_worktree(branched_repository):
    repo, comparison = prepare_repository(
        str(branched_repository), "main", mode="branch", feature_ref="feature/example"
    )
    assert comparison.base_commit == git(repo, "rev-parse", "main")
    assert comparison.feature_commit == git(repo, "rev-parse", "feature/example")
    assert comparison.merge_base == git(repo, "merge-base", "main", "feature/example")
    (repo / "calculator.py").write_text("def add(a, b):\n    return a * b\n", encoding="utf-8")
    (repo / "staged.txt").write_text("staged only\n", encoding="utf-8")
    git(repo, "add", "staged.txt")
    (repo / "untracked.txt").write_text("untracked only\n", encoding="utf-8")
    allowed = set()
    result = execute_tool("get_changed_files", {}, repo, comparison, allowed)
    assert result["files"] == [{"status": "M", "path": "calculator.py"}]
    diff = execute_tool("read_file_diff", {"file_path": "calculator.py"}, repo, comparison, allowed)["diff"]
    assert "+    return a + b" in diff
    assert "return a * b" not in diff
    git(repo, "add", "calculator.py")
    commit(repo, "Move feature after review starts")
    assert execute_tool("get_changed_files", {}, repo, comparison, set())["files"] == result["files"]
    assert execute_tool("read_file_diff", {"file_path": "calculator.py"}, repo, comparison, allowed)["diff"] == diff


def test_branch_tests_require_matching_clean_checkout(branched_repository):
    repo, comparison = prepare_repository(
        str(branched_repository), "main", mode="branch", feature_ref="feature/example"
    )
    (repo / "untracked.txt").write_text("uncommitted\n", encoding="utf-8")
    blocked = run_approved_tests(repo, comparison)
    assert not blocked["ok"] and "uncommitted" in blocked["error"]
    assert not (repo / "test-ran-marker").exists()
    (repo / "untracked.txt").unlink()
    (repo / "calculator.py").write_text("dirty\n", encoding="utf-8")
    assert not run_approved_tests(repo, comparison)["ok"]
    (repo / "calculator.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    git(repo, "switch", "-q", "main")
    blocked = run_approved_tests(repo, comparison)
    assert not blocked["ok"] and "selected feature commit" in blocked["error"]
    git(repo, "switch", "-q", "feature/example")
    passed = run_approved_tests(repo, comparison)
    assert passed["ok"] and passed["tests_run"] == 1
    assert passed["tested_commit"] == comparison.feature_commit


def test_branch_review_api_returns_comparison_metadata_and_validates_refs(branched_repository):
    use(MockProvider())
    with TestClient(app) as client:
        response = start(client, branched_repository, comparison_mode="branch", base_ref="main", feature_ref="feature/example")
        assert response.status_code == 200
        comparison = response.json()["comparison"]
        assert comparison["mode"] == "branch"
        assert comparison["merge_base"] == git(branched_repository, "merge-base", "main", "feature/example")
        assert comparison["feature_commit"] == git(branched_repository, "rev-parse", "feature/example")
        first = client.post(f"/api/investigations/{response.json()['id']}/step").json()
        assert first["events"][-1]["result"]["files"] == [{"status": "M", "path": "calculator.py"}]
        exported = client.get(f"/api/investigations/{response.json()['id']}/export").json()
        assert json.loads(exported["conversation"][0]["content"])["comparison"] == comparison
        assert start(client, branched_repository, comparison_mode="branch", base_ref="main", feature_ref="missing").status_code == 400
        assert start(client, branched_repository, comparison_mode="branch", base_ref="main", feature_ref="--help").status_code == 400


def test_branch_approval_refuses_dirty_checkout(branched_repository):
    use(MockProvider())
    with TestClient(app) as client:
        response = start(client, branched_repository, comparison_mode="branch", base_ref="main", feature_ref="feature/example")
        url = f"/api/investigations/{response.json()['id']}"
        for _ in range(3):
            step = client.post(url + "/step").json()
        assert step["pending_approval"]
        (branched_repository / "untracked.txt").write_text("new\n", encoding="utf-8")
        result = client.post(url + "/approval", json={"approved": True}).json()["events"][-1]["result"]
        assert not result["ok"] and "uncommitted" in result["error"]
        assert not (branched_repository / "test-ran-marker").exists()


def test_branch_tests_do_not_certify_checkout_modified_by_tests(branched_repository):
    tests = branched_repository / "tests" / "test_calculator.py"
    tests.write_text(
        "import unittest\nfrom pathlib import Path\n"
        "class MutationTest(unittest.TestCase):\n"
        "    def test_change(self):\n"
        "        Path('calculator.py').write_text('changed')\n",
        encoding="utf-8",
    )
    git(branched_repository, "add", "tests/test_calculator.py")
    commit(branched_repository, "Add synthetic mutating test")
    repo, comparison = prepare_repository(
        str(branched_repository), "main", mode="branch", feature_ref="feature/example"
    )
    result = run_approved_tests(repo, comparison)
    assert result["tests_run"] == 1 and not result["ok"]
    assert result["tested_commit"] is None and "could not be verified clean" in result["note"]


def test_branch_review_requires_a_merge_base(branched_repository):
    tree = git(branched_repository, "rev-parse", "HEAD^{tree}")
    unrelated = git(
        branched_repository, "-c", "user.name=Demo", "-c", "user.email=demo@example.invalid",
        "commit-tree", tree, "-m", "Unrelated synthetic history",
        "-m", "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>",
    )
    with pytest.raises(ValueError, match="No merge base"):
        prepare_repository(str(branched_repository), "main", mode="branch", feature_ref=unrelated)


def test_approved_tests_actually_run_and_no_tests_is_not_success(repository, tmp_path):
    assert not (repository / "test-ran-marker").exists()
    result = run_approved_tests(repository)
    assert result["ok"] and result["tests_run"] == 1
    assert (repository / "test-ran-marker").exists()
    (tmp_path / "tests").mkdir()
    assert run_approved_tests(tmp_path)["tests_run"] == 0
    assert not run_approved_tests(tmp_path)["ok"]


def test_mock_loop_denial_preserves_history_without_running_tests(repository):
    use(MockProvider())
    with TestClient(app) as client:
        response = start(client, repository)
        assert response.status_code == 200
        session_id = response.json()["id"]
        url = f"/api/investigations/{session_id}"
        first = client.post(url + "/step").json()
        second = client.post(url + "/step").json()
        third = client.post(url + "/step").json()
        assert first["events"][0]["tool_name"] == "get_changed_files"
        assert second["events"][0]["tool_name"] == "read_file_diff"
        assert third["pending_approval"]
        assert not (repository / "test-ran-marker").exists()
        assert client.post(url + "/step").status_code == 409
        denied = client.post(url + "/approval", json={"approved": False}).json()
        assert "declined" in denied["events"][-1]["result"]["error"]
        assert not (repository / "test-ran-marker").exists()
        final = client.post(url + "/step").json()
        assert final["finished"] and "not a real LLM" in final["events"][-1]["answer"]
        exported = client.get(url + "/export").json()
        assert exported["simulated"] is True
        assert [item["role"] for item in exported["conversation"]] == [
            "user", "assistant", "tool", "assistant", "tool", "assistant", "user", "tool", "assistant"
        ]
        assert client.post(url + "/approval", json={"approved": True}).status_code == 409


def test_approval_runs_once_and_returns_real_result(repository):
    use(MockProvider())
    with TestClient(app) as client:
        session_id = start(client, repository).json()["id"]
        url = f"/api/investigations/{session_id}"
        for _ in range(3):
            response = client.post(url + "/step")
            assert response.status_code == 200
        result = client.post(url + "/approval", json={"approved": True}).json()
        assert result["events"][-1]["result"]["tests_run"] == 1
        assert (repository / "test-ran-marker").exists()
        assert client.post(url + "/approval", json={"approved": True}).status_code == 409


class ScriptedProvider:
    simulated = False

    def __init__(self):
        self.calls = []

    async def decide(self, tools, history):
        self.calls.append(json.loads(json.dumps(history)))
        if len(self.calls) == 1:
            return Decision(action="tool", reason="Inspect changes", tool_name="get_changed_files", arguments="{}", final_answer="").model_dump_json()
        return Decision(action="finish", reason="Summarize", tool_name="none", arguments="{}", final_answer="Review the listed changes.").model_dump_json()


def test_real_provider_requires_consent_and_receives_full_history(repository):
    provider = ScriptedProvider()
    use(provider)
    with TestClient(app) as client:
        assert start(client, repository).status_code == 400
        session_id = start(client, repository, share_confirmed=True).json()["id"]
        url = f"/api/investigations/{session_id}/step"
        assert client.post(url).status_code == 200
        assert client.post(url).json()["finished"]
        assert [len(call) for call in provider.calls] == [1, 3]
        assert provider.calls[1][0] == provider.calls[0][0]
        assert json.loads(provider.calls[1][2]["content"])["tool_name"] == "get_changed_files"


def test_invalid_repo_and_base_ref_are_visible(repository):
    use(MockProvider())
    with TestClient(app) as client:
        assert start(client, repository / "missing").status_code == 400
        assert "Base ref" in start(client, repository, base_ref="--help").json()["detail"]
        assert start(client, repository, base_ref="missing-ref").status_code == 400
        assert client.post("/api/investigations", json={"repo_path": str(repository)}, headers={"Origin": "https://example.invalid"}).status_code == 403


def test_gemini_request_uses_full_history_without_network(monkeypatch):
    captured = {}
    history = [
        {"role": "user", "content": "synthetic request"},
        {"role": "assistant", "content": "previous decision"},
        {"role": "tool", "content": "previous result"},
    ]

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": [{"message": {"content": '{"action":"finish"}'}}]}

    class Client:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, url, headers, json):
            captured.update({"url": url, "payload": json})
            return Response()

    monkeypatch.setattr("providers.httpx.AsyncClient", Client)
    provider = GeminiProvider(Settings(gemini_api_key="not-a-real-key", gemini_model="test-model"))
    assert asyncio.run(provider.decide([{"name": "example"}], history))
    payload = captured["payload"]
    assert json.loads(payload["messages"][1]["content"])["conversation"] == history
    assert payload["response_format"]["json_schema"]["name"] == "agent_decision"
    assert "generativelanguage.googleapis.com" in captured["url"]


def test_gemini_missing_key_is_explicit():
    provider = GeminiProvider(Settings(gemini_api_key=""))
    with pytest.raises(ProviderError, match="GEMINI_API_KEY"):
        asyncio.run(provider.decide([], []))


def test_gemini_404_suggests_checking_model_without_leaking_provider_body(monkeypatch):
    class Client:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, url, headers, json):
            return httpx.Response(
                404, request=httpx.Request("POST", url), text="potentially sensitive provider body"
            )

    monkeypatch.setattr("providers.httpx.AsyncClient", Client)
    provider = GeminiProvider(Settings(gemini_api_key="not-a-real-key", gemini_model="test-model"))
    with pytest.raises(ProviderError, match="GEMINI_MODEL") as error:
        asyncio.run(provider.decide([], []))
    assert "potentially sensitive provider body" not in str(error.value)


def test_invalid_model_decision_is_an_explicit_failure(repository):
    class InvalidProvider:
        simulated = True

        async def decide(self, tools, history):
            return "not JSON"

    use(InvalidProvider())
    with TestClient(app) as client:
        session_id = start(client, repository).json()["id"]
        response = client.post(f"/api/investigations/{session_id}/step")
        assert response.status_code == 502
        assert "invalid agent decision" in response.json()["detail"]


def test_repeated_premature_finish_hits_bounded_limit(repository):
    class PrematureProvider:
        simulated = True

        async def decide(self, tools, history):
            return Decision(
                action="finish", reason="Done", tool_name="none", arguments="{}", final_answer="No evidence"
            ).model_dump_json()

    use(PrematureProvider())
    with TestClient(app) as client:
        session_id = start(client, repository).json()["id"]
        url = f"/api/investigations/{session_id}/step"
        for _ in range(8):
            response = client.post(url)
            assert response.status_code == 200 and not response.json()["finished"]
        assert "8-call limit" in client.post(url).json()["detail"]


def test_demo_creator_makes_a_committed_synthetic_feature(tmp_path):
    destination = tmp_path / "demo"
    script = Path(__file__).resolve().parents[1] / "demo" / "create_demo.py"
    result = subprocess.run(
        [sys.executable, str(script), str(destination)], capture_output=True, text=True, check=True
    )
    assert "Demo repository created" in result.stdout
    repo, comparison = prepare_repository(
        str(destination), "main", mode="branch", feature_ref="feature/changeimpact-demo"
    )
    assert execute_tool("get_changed_files", {}, repo, comparison, set())["files"][0]["path"] == "calculator.py"
    assert run_approved_tests(repo, comparison)["tests_run"] == 1
    second = subprocess.run(
        [sys.executable, str(script), str(destination)], capture_output=True, text=True
    )
    assert second.returncode != 0 and "already exists" in second.stderr


@pytest.fixture
def github_responses(monkeypatch, branched_repository):
    base = git(branched_repository, "rev-parse", "main")
    head = git(branched_repository, "rev-parse", "feature/example")
    merge = git(branched_repository, "merge-base", "main", "feature/example")
    state = {"base": base, "head": head, "requests": [], "status": 200, "missing_patch": False, "count": 1}
    monkeypatch.setenv("GITHUB_TOKEN", "synthetic-token")

    def fake_get(url, **kwargs):
        state["requests"].append((url, kwargs))
        if state["status"] != 200:
            return httpx.Response(state["status"], request=httpx.Request("GET", url), text="private response")
        if "/compare/" in url:
            assert f"{base}...{head}" in url
            file = {"filename": "calculator.py", "status": "modified"}
            if not state["missing_patch"]:
                file["patch"] = "@@ -1,2 +1,2 @@\n-    return a - b\n+    return a + b"
            body = {"merge_base_commit": {"sha": merge}, "files": [file]}
        else:
            body = {
                "base": {"sha": state["base"], "ref": "main"},
                "head": {"sha": state["head"], "ref": "feature/example"},
                "changed_files": state["count"],
            }
        return httpx.Response(200, json=body, request=httpx.Request("GET", url))

    monkeypatch.setattr("github_pr.httpx.get", fake_get)
    return state


def test_github_pr_snapshot_and_later_update_warning(github_responses):
    use(MockProvider())
    with TestClient(app) as client:
        response = client.post("/api/investigations", json={
            "comparison_mode": "github_pr", "pr_url": "https://github.com/example/project/pull/42"
        })
        assert response.status_code == 200
        comparison = response.json()["comparison"]
        assert comparison["feature_commit"] == github_responses["head"]
        assert comparison["base_commit"] == github_responses["base"]
        url = f"/api/investigations/{response.json()['id']}"
        changed = client.post(url + "/step").json()["events"][-1]["result"]
        assert changed["files"] == [{"status": "modified", "path": "calculator.py"}]
        diff = client.post(url + "/step").json()["events"][-1]["result"]
        assert "+    return a + b" in diff["diff"]
        assert client.post(url + "/step").json()["pending_approval"]
        result = client.post(url + "/approval", json={"approved": True}).json()["events"][-1]["result"]
        assert not result["ok"] and "repository" in result["error"].lower()
        github_responses["head"] = "a" * 40
        finish = client.post(url + "/step").json()
        assert finish["finished"] and any("changed" in event.get("message", "").lower() for event in finish["events"])
        exported = client.get(url + "/export").text
        assert "synthetic-token" not in exported
        assert all(req[1]["headers"]["Authorization"] == "Bearer synthetic-token" for req in github_responses["requests"])
        assert all(req[1]["follow_redirects"] is False for req in github_responses["requests"])


def test_github_pr_requires_valid_url_and_reports_github_errors(github_responses):
    use(MockProvider())
    with TestClient(app) as client:
        for url in [
            "http://github.com/example/project/pull/42",
            "https://github.com.evil.example/example/project/pull/42",
            "https://github.com/example/project/pull/42?token=secret",
        ]:
            response = client.post("/api/investigations", json={"comparison_mode": "github_pr", "pr_url": url})
            assert response.status_code == 400
        assert not github_responses["requests"]
        github_responses["status"] = 404
        response = client.post("/api/investigations", json={
            "comparison_mode": "github_pr", "pr_url": "https://github.com/example/project/pull/42"
        })
        assert response.status_code == 502 and "access" in response.json()["detail"].lower()
        assert "private response" not in response.text


def test_github_pr_missing_patch_is_explicit(github_responses):
    github_responses["missing_patch"] = True
    use(MockProvider())
    with TestClient(app) as client:
        response = client.post("/api/investigations", json={
            "comparison_mode": "github_pr", "pr_url": "https://github.com/example/project/pull/42"
        })
        url = f"/api/investigations/{response.json()['id']}"
        client.post(url + "/step")
        result = client.post(url + "/step").json()["events"][-1]["result"]
        assert not result["ok"] and "patch" in result["error"].lower()


def test_github_pr_approved_tests_require_matching_clean_checkout(github_responses, branched_repository):
    use(MockProvider())
    with TestClient(app) as client:
        response = client.post("/api/investigations", json={
            "comparison_mode": "github_pr", "pr_url": "https://github.com/example/project/pull/42",
            "repo_path": str(branched_repository),
        })
        url = f"/api/investigations/{response.json()['id']}"
        for _ in range(3):
            client.post(url + "/step")
        result = client.post(url + "/approval", json={"approved": True}).json()["events"][-1]["result"]
        assert result["ok"] and result["tested_commit"] == github_responses["head"]


def test_github_pr_rejects_changed_or_incomplete_snapshot(github_responses, monkeypatch):
    use(MockProvider())
    with TestClient(app) as client:
        body = {"comparison_mode": "github_pr", "pr_url": "https://github.com/example/project/pull/42"}
        github_responses["count"] = 2
        response = client.post("/api/investigations", json=body)
        assert response.status_code == 502 and "incomplete" in response.json()["detail"].lower()
        github_responses["count"] = 201
        response = client.post("/api/investigations", json=body)
        assert response.status_code == 502 and "200" in response.json()["detail"]
        github_responses["count"] = 1
        github_responses["requests"].clear()
        fake_get = httpx.get

        def update_during_fetch(url, **kwargs):
            if "/pulls/" in url and len(github_responses["requests"]) == 2:
                github_responses["head"] = "b" * 40
            return fake_get(url, **kwargs)

        monkeypatch.setattr("github_pr.httpx.get", update_during_fetch)
        response = client.post("/api/investigations", json=body)
        assert response.status_code == 502 and "changed" in response.json()["detail"].lower()


def test_github_pr_status_failure_and_public_access_are_explicit(github_responses, monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "")
    use(MockProvider())
    with TestClient(app) as client:
        response = client.post("/api/investigations", json={
            "comparison_mode": "github_pr", "pr_url": "https://github.com/example/project/pull/42"
        })
        assert response.status_code == 200
        assert all("Authorization" not in request[1]["headers"] for request in github_responses["requests"])
        url = f"/api/investigations/{response.json()['id']}"
        for _ in range(3):
            client.post(url + "/step")
        client.post(url + "/approval", json={"approved": False})
        github_responses["status"] = 403
        result = client.post(url + "/step").json()
        assert any("Could not verify" in event.get("message", "") for event in result["events"])


def test_github_pr_real_provider_requires_consent_and_gets_comparison_history(github_responses):
    provider = ScriptedProvider()
    use(provider)
    with TestClient(app) as client:
        body = {"comparison_mode": "github_pr", "pr_url": "https://github.com/example/project/pull/42"}
        assert client.post("/api/investigations", json=body).status_code == 400
        assert not github_responses["requests"]
        response = client.post("/api/investigations", json={**body, "share_confirmed": True})
        url = f"/api/investigations/{response.json()['id']}"
        client.post(url + "/step")
        assert client.post(url + "/step").json()["finished"]
        initial = json.loads(provider.calls[1][0]["content"])
        assert initial["comparison"]["feature_commit"] == github_responses["head"]
        assert json.loads(provider.calls[1][2]["content"])["result"]["files"][0]["path"] == "calculator.py"
        assert "synthetic-token" not in json.dumps(provider.calls)
