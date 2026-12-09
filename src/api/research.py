from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from src.agents.research.graph import FinancialResearchGraph


router = APIRouter(
    prefix="/research",
    tags=["Agentic Research"],
)


class ResearchRunRequest(BaseModel):
    company: str = Field(min_length=1, max_length=200)
    ticker: str | None = Field(default=None, max_length=20)
    research_question: str = Field(min_length=10, max_length=5000)


class ResearchApprovalRequest(BaseModel):
    approved: bool


def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            str(key): _json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]

    if hasattr(value, "model_dump"):
        return _json_safe(value.model_dump())

    if hasattr(value, "isoformat"):
        return value.isoformat()

    return value


class ResearchService:
    def __init__(self):
        self._lock = Lock()
        self._graph: FinancialResearchGraph | None = None
        self._states: dict[str, dict[str, Any]] = {}
        self._executor = ThreadPoolExecutor(
            max_workers=4,
            thread_name_prefix="finsight-research",
        )

    def ensure_graph(self) -> FinancialResearchGraph:
        with self._lock:
            if self._graph is None:
                self._graph = FinancialResearchGraph()
            return self._graph

    def start(
        self,
        company: str,
        ticker: str | None,
        research_question: str,
    ) -> dict[str, Any]:
        thread_id = f"research-{uuid4().hex[:12]}"

        with self._lock:
            self._states[thread_id] = {
                "thread_id": thread_id,
                "status": "running",
                "company": company,
                "ticker": ticker or "",
                "human_approval_pending": False,
                "verification_passed": False,
                "verification_result": None,
                "completed_steps": [],
                "tasks": [],
                "tool_results": {},
                "execution_trace": [],
                "draft_report": "",
                "final_report": "",
                "errors": [],
            }

        self._executor.submit(
            self._run_workflow,
            thread_id,
            company,
            ticker or "",
            research_question,
        )

        return self.status(thread_id)

    def _run_workflow(
        self,
        thread_id: str,
        company: str,
        ticker: str,
        research_question: str,
    ) -> None:
        try:
            graph = self.ensure_graph()
            state = graph.run(
                research_question=research_question,
                thread_id=thread_id,
                company_name=company,
                ticker=ticker,
            )

            with self._lock:
                self._states[thread_id] = self._serialize_state(
                    thread_id,
                    state,
                )

        except Exception as exc:
            print(f"Research workflow failed for {thread_id}: {exc}")

            with self._lock:
                previous = self._states.get(thread_id, {})
                self._states[thread_id] = {
                    **previous,
                    "thread_id": thread_id,
                    "status": "failed",
                    "human_approval_pending": False,
                    "draft_report": "",
                    "final_report": "",
                    "errors": [
                        "Research workflow could not be completed."
                    ],
                }

    def _serialize_state(
        self,
        thread_id: str,
        state: dict[str, Any],
    ) -> dict[str, Any]:
        status_value = state.get("status", "running")

        tasks = _json_safe(state.get("tasks", []))
        verification = _json_safe(
            state.get("verification_result")
        )
        tool_results = _json_safe(
            state.get("tool_results", {})
        )
        trace = _json_safe(
            state.get("execution_trace", [])
        )

        completed_steps = []

        for task in tasks:
            task_status = (
                task.get("status")
                if isinstance(task, dict)
                else getattr(task, "status", "")
            )

            if task_status == "completed":
                completed_steps.append(
                    task.get("task_name")
                    if isinstance(task, dict)
                    else getattr(task, "task_name", "")
                )

        for entry in trace:
            if (
                isinstance(entry, dict)
                and entry.get("node_name") == "verification"
                and entry.get("status") == "completed"
            ):
                completed_steps.append("Evidence verification")
                break

        human_pending = (
            status_value == "awaiting_approval"
            or (
                state.get("human_approval") is None
                and state.get("verification_passed") is True
            )
        )

        draft_report = state.get("draft_report", "")

        if human_pending and not draft_report:
            try:
                from src.agents.research.report import (
                    ResearchReportGenerator,
                )

                fallback_generator = object.__new__(
                    ResearchReportGenerator
                )
                draft_report = (
                    fallback_generator.generate_fallback_report(
                        state
                    )
                )
            except Exception:
                draft_report = ""

        return {
            "thread_id": thread_id,
            "status": status_value,
            "company": state.get("company_name", ""),
            "ticker": state.get("ticker", ""),
            "human_approval_pending": human_pending,
            "verification_passed": bool(
                state.get("verification_passed", False)
            ),
            "verification_result": verification,
            "completed_steps": completed_steps,
            "tasks": tasks,
            "tool_results": tool_results,
            "execution_trace": trace,
            "draft_report": state.get("draft_report", ""),
            "final_report": state.get("final_report", ""),
            "errors": _json_safe(state.get("errors", [])),
        }

    def status(self, thread_id: str) -> dict[str, Any]:
        with self._lock:
            stored = self._states.get(thread_id)

        if stored is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Research thread was not found.",
            )

        graph = self._graph

        if graph is not None:
            try:
                snapshot = graph.graph.get_state({
                    "configurable": {
                        "thread_id": thread_id,
                    }
                })

                values = getattr(snapshot, "values", None)

                if isinstance(values, dict):
                    stored = self._serialize_state(
                        thread_id,
                        values,
                    )

                    with self._lock:
                        self._states[thread_id] = stored

            except Exception:
                pass

        return _json_safe(stored)

    def approval(
        self,
        thread_id: str,
        approved: bool,
    ) -> dict[str, Any]:
        current = self.status(thread_id)

        if current["status"] == "completed":
            if approved:
                return current

            raise HTTPException(
                status_code=409,
                detail="Completed research cannot be rejected.",
            )

        if approved and current["status"] not in (
            "awaiting_approval",
            "failed",
        ):
            raise HTTPException(
                status_code=409,
                detail="Research is not awaiting human approval.",
            )

        graph = self.ensure_graph()

        try:
            state = graph.submit_approval(
                thread_id=thread_id,
                approved=approved,
            )
        except Exception:
            raise HTTPException(
                status_code=409,
                detail="Research approval could not be processed.",
            )

        serialized = self._serialize_state(
            thread_id,
            state,
        )

        with self._lock:
            self._states[thread_id] = serialized

        return serialized

    def report(self, thread_id: str) -> dict[str, Any]:
        current = self.status(thread_id)

        if current["status"] != "completed":
            raise HTTPException(
                status_code=202,
                detail={
                    "message": "Final report is not ready.",
                    "status": current["status"],
                    "human_approval_pending": (
                        current["human_approval_pending"]
                    ),
                },
            )

        return {
            "thread_id": thread_id,
            "status": current["status"],
            "final_report": current["final_report"],
        }


_research_service: ResearchService | None = None
_research_service_lock = Lock()


def get_research_service() -> ResearchService:
    global _research_service

    with _research_service_lock:
        if _research_service is None:
            _research_service = ResearchService()

        return _research_service


@router.post("/run")
def run_research(
    request: ResearchRunRequest,
):
    service = get_research_service()
    return service.start(
        company=request.company.strip(),
        ticker=request.ticker.strip().upper()
        if request.ticker
        else None,
        research_question=request.research_question.strip(),
    )


@router.get("/status/{thread_id}")
def get_research_status(
    thread_id: str,
):
    service = get_research_service()
    return service.status(thread_id)


@router.post("/approval/{thread_id}")
def submit_research_approval(
    thread_id: str,
    request: ResearchApprovalRequest,
):
    service = get_research_service()
    return service.approval(
        thread_id=thread_id,
        approved=request.approved,
    )


@router.get("/report/{thread_id}")
def get_research_report(
    thread_id: str,
):
    service = get_research_service()
    return service.report(thread_id)
