
from typing import Any, Literal, TypedDict

from src.agents.research.schemas import (
    EvidenceItem,
    ResearchPlan,
    ResearchTask,
    ToolResult,
    TraceEntry,
    VerificationResult,
)


class ResearchState(TypedDict, total=False):

    # --------------------------------------------------
    # USER INPUT
    # --------------------------------------------------

    research_id: str
    research_question: str

    company_name: str
    ticker: str


    # --------------------------------------------------
    # PLANNING
    # --------------------------------------------------

    research_plan: ResearchPlan
    tasks: list[ResearchTask]


    # --------------------------------------------------
    # TOOL EXECUTION
    # --------------------------------------------------

    tool_results: dict[str, ToolResult]

    evidence: list[EvidenceItem]


    # --------------------------------------------------
    # VERIFICATION
    # --------------------------------------------------

    verification_result: VerificationResult

    verification_passed: bool

    retry_count: int


    # --------------------------------------------------
    # HUMAN APPROVAL
    # --------------------------------------------------

    human_approval: bool | None


    # --------------------------------------------------
    # REPORT GENERATION
    # --------------------------------------------------

    draft_report: str

    final_report: str


    # --------------------------------------------------
    # EXECUTION TRACE
    # --------------------------------------------------

    execution_trace: list[TraceEntry]


    # --------------------------------------------------
    # WORKFLOW STATUS
    # --------------------------------------------------

    status: Literal[
        "initialized",
        "planning",
        "executing",
        "verifying",
        "awaiting_approval",
        "generating_report",
        "completed",
        "failed",
    ]

    errors: list[str]
