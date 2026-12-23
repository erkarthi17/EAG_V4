import json
from pathlib import Path
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

from agent import Investigation, approve, step
from github_pr import GitHubError, github_pr_status, prepare_github_pr
from models import ApprovalRequest, StartRequest
from providers import Provider, ProviderError, Settings, build_provider
from tools import prepare_repository

app = FastAPI(title="Change Impact & Test Agent")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
sessions: dict[str, Investigation] = {}


def get_provider() -> Provider:
    return build_provider(Settings())


@app.middleware("http")
async def check_origin(request: Request, call_next):
    origin = request.headers.get("origin")
    expected_origin = f"{request.url.scheme}://{request.headers.get('host', '')}"
    if request.method == "POST" and origin and origin != expected_origin:
        return JSONResponse(status_code=403, content={"detail": "Requests must originate from the local application."})
    return await call_next(request)


@app.get("/")
def home():
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.get("/api/config")
def config(provider: Provider = Depends(get_provider)):
    return {"provider": "mock" if provider.simulated else "gemini", "simulated": provider.simulated}


def get_session(session_id: str) -> Investigation:
    session = sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Investigation not found. Start a new one.")
    return session


@app.post("/api/investigations")
async def start(request: StartRequest, provider: Provider = Depends(get_provider)):
    if not provider.simulated and not request.share_confirmed:
        raise HTTPException(status_code=400, detail="Confirm that repository evidence will be sent to Gemini.")
    try:
        github_files = None
        if request.comparison_mode == "github_pr":
            repo = None
            if request.repo_path:
                repo, _ = await run_in_threadpool(prepare_repository, request.repo_path, "HEAD")
            comparison, github_files = await run_in_threadpool(
                prepare_github_pr, request.pr_url, Settings().github_token
            )
        else:
            if not request.repo_path:
                raise ValueError("A local repository folder is required for this comparison.")
            repo, comparison = await run_in_threadpool(
                prepare_repository, request.repo_path, request.base_ref, request.comparison_mode, request.feature_ref
            )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except GitHubError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    initial = {
        "question": request.question,
        "base_ref": comparison.base_ref,
        "base_commit": comparison.base_commit,
        "comparison": comparison.model_dump(),
        "test_suite": "Python unittest discovery in tests/; user approval required.",
    }
    session = Investigation(
        repo=repo, comparison=comparison,
        history=[{"role": "user", "content": json.dumps(initial, ensure_ascii=True)}],
        simulated=provider.simulated, github_files=github_files,
    )
    session_id = uuid4().hex
    sessions[session_id] = session
    return {
        "id": session_id, "repo": str(repo) if repo else None, "base_commit": comparison.base_commit,
        "comparison": comparison.model_dump(), "simulated": provider.simulated,
    }


@app.post("/api/investigations/{session_id}/step")
async def next_step(session_id: str, provider: Provider = Depends(get_provider)):
    session = get_session(session_id)
    if session.simulated != provider.simulated:
        raise HTTPException(status_code=409, detail="Provider changed; start a new investigation.")
    try:
        result = await step(session, provider)
        if result["finished"] and session.comparison.mode == "github_pr":
            try:
                message = await run_in_threadpool(github_pr_status, session.comparison, Settings().github_token)
            except (GitHubError, ValueError):
                message = "Could not verify whether the PR changed since this review started; check GitHub before relying on the result."
            event = {"type": "pr_status", "message": message}
            session.events.append(event)
            result["events"].append(event)
        return result
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except ProviderError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error


@app.post("/api/investigations/{session_id}/approval")
async def approve_test(session_id: str, request: ApprovalRequest):
    try:
        return await approve(get_session(session_id), request.approved)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@app.get("/api/investigations/{session_id}/export")
def export(session_id: str):
    return get_session(session_id).export()
