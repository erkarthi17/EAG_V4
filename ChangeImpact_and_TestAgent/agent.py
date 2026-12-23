import asyncio
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from github_pr import GitHubFile
from models import Comparison, Decision
from providers import Provider, ProviderError, SYSTEM_PROMPT
from tools import execute_tool, run_approved_tests, tool_definitions

MAX_CALLS = 8


@dataclass
class Investigation:
    repo: Path | None
    comparison: Comparison
    history: list[dict]
    simulated: bool
    github_files: tuple[GitHubFile, ...] | None = None
    events: list[dict] = field(default_factory=list)
    allowed_files: set[str] = field(default_factory=set)
    model_calls: int = 0
    tool_calls: int = 0
    pending: bool = False
    finished: bool = False
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)

    def record_result(self, name: str, result: dict[str, Any]) -> dict:
        self.history.append({"role": "tool", "content": json.dumps({"tool_name": name, "result": result}, ensure_ascii=True)})
        event = {"type": "tool_result", "name": name, "result": result}
        self.events.append(event)
        return event

    def export(self) -> dict:
        return {
            "simulated": self.simulated,
            "system_prompt": SYSTEM_PROMPT,
            "tool_definitions": tool_definitions(),
            "conversation": self.history,
            "activity": self.events,
        }


async def step(session: Investigation, provider: Provider) -> dict:
    async with session.lock:
        if session.finished:
            raise ValueError("This investigation has already finished.")
        if session.pending:
            raise ValueError("Approve or decline the pending test request first.")
        if session.model_calls >= MAX_CALLS:
            session.finished = True
            raise ValueError(f"The agent reached the {MAX_CALLS}-call limit without a final answer.")
        raw = await provider.decide(tool_definitions(), session.history)
        try:
            decision = Decision.model_validate_json(raw)
        except ValidationError as error:
            session.finished = True
            raise ProviderError("The model returned an invalid agent decision; start a new investigation.") from error
        session.model_calls += 1
        session.history.append({"role": "assistant", "content": raw})
        events = [{
            "type": "decision", "number": session.model_calls, "reason": decision.reason,
            "action": decision.action, "tool_name": decision.tool_name,
        }]
        session.events.extend(events)
        if decision.action == "finish":
            if session.tool_calls == 0 or decision.tool_name != "none" or not decision.final_answer.strip():
                message = "Finish requires at least one tool attempt, tool_name 'none', and a nonempty final_answer."
                session.history.append({"role": "user", "content": message})
                event = {"type": "feedback", "message": message}
                session.events.append(event)
                events.append(event)
            else:
                session.finished = True
                event = {"type": "final", "answer": decision.final_answer}
                session.events.append(event)
                events.append(event)
            return {"events": events, "finished": session.finished, "pending_approval": False}

        session.tool_calls += 1
        try:
            arguments = json.loads(decision.arguments)
        except (json.JSONDecodeError, TypeError):
            arguments = decision.arguments
        event = {"type": "tool_call", "name": decision.tool_name, "arguments": arguments}
        session.events.append(event)
        events.append(event)
        if decision.tool_name == "run_python_tests" and arguments == {}:
            session.pending = True
            scope = (
                " Branch review requires a clean checkout of the pinned feature commit."
                if session.comparison.mode in ("branch", "github_pr") else ""
            )
            event = {
                "type": "approval_required",
                "message": "Run Python unittest discovery in the selected repository? Tests can execute arbitrary code." + scope,
                "command": "python -m unittest discover -s tests -p test_*.py",
            }
            session.events.append(event)
            events.append(event)
        else:
            result = await run_in_threadpool(
                execute_tool, decision.tool_name, arguments, session.repo, session.comparison, session.allowed_files,
                session.github_files,
            )
            events.append(session.record_result(decision.tool_name, result))
        return {"events": events, "finished": False, "pending_approval": session.pending}


async def approve(session: Investigation, approved: bool) -> dict:
    async with session.lock:
        if not session.pending:
            raise ValueError("There is no test request awaiting approval.")
        session.pending = False
        message = "User approved the test run." if approved else "User declined the test run."
        session.history.append({"role": "user", "content": message})
        approval_event = {"type": "approval", "approved": approved, "message": message}
        session.events.append(approval_event)
        result = await run_in_threadpool(run_approved_tests, session.repo, session.comparison) if approved else {
            "ok": False, "error": "The user declined the test run; no tests were executed."
        }
        result_event = session.record_result("run_python_tests", result)
        return {"events": [approval_event, result_event], "finished": False, "pending_approval": False}
