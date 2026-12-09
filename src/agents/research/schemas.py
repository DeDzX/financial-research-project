
from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field


# --------------------------------------------------
# RESEARCH TASK
# --------------------------------------------------

class ResearchTask(BaseModel):
    task_id: str
    task_name: str
    description: str

    tool_name: str | None = None

    required: bool = True
    depends_on: list[str] = Field(default_factory=list)

    status: Literal[
        "pending",
        "running",
        "completed",
        "failed",
        "skipped",
    ] = "pending"

    input_parameters: dict[str, Any] = Field(default_factory=dict)


# --------------------------------------------------
# RESEARCH PLAN
# --------------------------------------------------

class ResearchPlan(BaseModel):
    research_question: str
    company_name: str | None = None
    ticker: str | None = None

    planning_summary: str = ""

    tasks: list[ResearchTask] = Field(default_factory=list)


# --------------------------------------------------
# TOOL EXECUTION RESULT
# --------------------------------------------------

class ToolResult(BaseModel):
    tool_name: str

    status: Literal[
        "success",
        "error",
    ]

    data: dict[str, Any] = Field(default_factory=dict)

    error_message: str | None = None

    source_references: list[str] = Field(default_factory=list)


# --------------------------------------------------
# RESEARCH EVIDENCE
# --------------------------------------------------

class EvidenceItem(BaseModel):
    evidence_id: str

    source_type: Literal[
        "quantitative",
        "document",
        "calculation",
        "comparison",
    ]

    content: str

    source: str | None = None

    company_name: str | None = None
    ticker: str | None = None

    metric_name: str | None = None
    metric_value: float | None = None
    metric_unit: str | None = None

    page_number: int | None = None


# --------------------------------------------------
# VERIFICATION CHECK
# --------------------------------------------------

class VerificationCheck(BaseModel):
    check_name: str

    passed: bool

    details: str = ""

    severity: Literal[
        "low",
        "medium",
        "high",
    ] = "medium"


# --------------------------------------------------
# VERIFICATION RESULT
# --------------------------------------------------

class VerificationResult(BaseModel):
    passed: bool

    checks: list[VerificationCheck] = Field(default_factory=list)

    issues: list[str] = Field(default_factory=list)

    retryable: bool = False


# --------------------------------------------------
# EXECUTION TRACE
# --------------------------------------------------

class TraceEntry(BaseModel):
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    node_name: str

    status: Literal[
        "started",
        "completed",
        "failed",
        "skipped",
    ]

    message: str = ""

    details: dict[str, Any] = Field(default_factory=dict)
