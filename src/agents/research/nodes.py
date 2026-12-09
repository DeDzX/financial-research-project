
from src.agents.research.planner import ResearchPlanner
import src.agents.research.tools as research_tools

from src.agents.research.schemas import (
    ResearchPlan,
    ToolResult,
    EvidenceItem,
)


class ResearchWorkflowNodes:

    def __init__(self, planner=None, tools=None):

        self.planner = planner or ResearchPlanner()
        self.tools = (
            tools
            if tools is not None
            else research_tools.ResearchTools()
        )

    # ======================================================
    # TRACE HELPER
    # ======================================================

    def add_trace(
        self,
        state,
        node_name,
        status,
        message="",
        details=None
    ):

        return {
            "node_name": node_name,
            "status": status,
            "message": message,
            "details": details or {}
        }

    # ======================================================
    # RESULT NORMALIZATION
    # ======================================================

    def normalize_result(self, result):

        if isinstance(result, ToolResult):
            return result

        if isinstance(result, dict):
            return ToolResult(
                tool_name=result.get("tool_name", "unknown"),
                status=result.get("status", "error"),
                data=result.get("data", {}),
                error_message=result.get("error_message"),
                source_references=result.get(
                    "source_references",
                    []
                )
            )

        return ToolResult(
            tool_name="unknown",
            status="error",
            data={},
            error_message="Unexpected tool result format.",
            source_references=[]
        )

    # ======================================================
    # NODE 1: PLANNING
    # ======================================================

    def planning_node(self, state):

        research_question = state.get("research_question", "")

        execution_trace = list(
            state.get("execution_trace", [])
        )

        try:

            plan = self.planner.generate_plan(
                research_question
            )

            if isinstance(plan, dict):
                plan = ResearchPlan(**plan)

            self.planner.validate_plan(plan)

            execution_trace.append(
                self.add_trace(
                    state,
                    "planning",
                    "completed",
                    "Research plan generated and validated.",
                    {
                        "task_count": len(plan.tasks)
                    }
                )
            )

            return {
                "research_plan": plan,
                "tasks": plan.tasks,
                "tool_results": {},
                "evidence": [],
                "verification_result": None,
                "verification_passed": False,
                "retry_count": 0,
                "execution_trace": execution_trace,
                "status": "executing",
                "errors": []
            }

        except Exception as exc:

            execution_trace.append(
                self.add_trace(
                    state,
                    "planning",
                    "failed",
                    str(exc)
                )
            )

            return {
                "status": "failed",
                "errors": [str(exc)],
                "execution_trace": execution_trace
            }

    # ======================================================
    # NODE 2: TOOL EXECUTION
    # ======================================================

    def execute_tools_node(self, state):

        tasks = state.get("tasks", [])

        tool_results = dict(
            state.get("tool_results", {})
        )

        execution_trace = list(
            state.get("execution_trace", [])
        )

        errors = list(
            state.get("errors", [])
        )

        research_question = state.get(
            "research_question",
            ""
        )

        # Read company identity from the research plan
        # as well as the workflow state.
        research_plan = state.get("research_plan")

        if isinstance(research_plan, dict):
            plan_company_name = (
                research_plan.get("company_name") or ""
            )
            plan_ticker = research_plan.get("ticker") or ""

        else:
            plan_company_name = getattr(
                research_plan,
                "company_name",
                ""
            ) or ""

            plan_ticker = getattr(
                research_plan,
                "ticker",
                ""
            ) or ""

        resolved_ticker = state.get("ticker") or plan_ticker or ""

        resolved_company_name = (
            state.get("company_name")
            or plan_company_name
            or ""
        )

        completed_task_ids = {
            task.task_id
            if hasattr(task, "task_id")
            else task["task_id"]

            for task in tasks

            if (
                task.status
                if hasattr(task, "status")
                else task.get("status")
            ) == "completed"
        }

        pending_tasks = [
            task for task in tasks
            if (
                task.status
                if hasattr(task, "status")
                else task.get("status")
            ) == "pending"
        ]

        while pending_tasks:

            ready_tasks = []

            for task in pending_tasks:

                dependencies = (
                    task.depends_on
                    if hasattr(task, "depends_on")
                    else task.get("depends_on", [])
                )

                if all(
                    dependency in completed_task_ids
                    for dependency in dependencies
                ):
                    ready_tasks.append(task)

            if not ready_tasks:

                for task in pending_tasks:

                    if hasattr(task, "status"):
                        task.status = "skipped"
                    else:
                        task["status"] = "skipped"

                    execution_trace.append(
                        self.add_trace(
                            state,
                            "tool_execution",
                            "skipped",
                            "Task skipped because dependencies were not completed."
                        )
                    )

                break

            for task in ready_tasks:

                task_id = (
                    task.task_id
                    if hasattr(task, "task_id")
                    else task["task_id"]
                )

                tool_name = (
                    task.tool_name
                    if hasattr(task, "tool_name")
                    else task["tool_name"]
                )

                input_parameters = (
                    task.input_parameters
                    if hasattr(task, "input_parameters")
                    else task.get("input_parameters", {})
                )

                parameters = dict(
                    input_parameters or {}
                )

                if hasattr(task, "status"):
                    task.status = "running"
                else:
                    task["status"] = "running"

                execution_trace.append(
                    self.add_trace(
                        state,
                        "tool_execution",
                        "started",
                        f"Executing {tool_name}"
                    )
                )

                # The first company lookup must receive
                # the company name from the research plan.
                if (
                    tool_name == "company_lookup"
                    and resolved_company_name
                ):

                    parameters.setdefault(
                        "company_name",
                        resolved_company_name
                    )

                # Pass resolved company information
                # to subsequent tools.

                if (
                    resolved_ticker
                    and not any(
                        parameters.get(key)
                        for key in [
                            "ticker",
                            "company_ticker",
                            "symbol",
                        ]
                    )
                ):
                    parameters["ticker"] = resolved_ticker

                if resolved_company_name:

                    parameters.setdefault(
                        "company_name",
                        resolved_company_name
                    )

                # Supply a default document query.

                if tool_name == "document_retrieval_tool":

                    parameters.setdefault(
                        "query",
                        research_question
                    )

                try:

                    raw_result = self.tools.execute(
                        tool_name,
                        parameters
                    )

                    normalized_result = self.normalize_result(
                        raw_result
                    )

                    tool_results[task_id] = normalized_result

                    result_status = normalized_result.status

                    result_data = (
                        normalized_result.data or {}
                    )

                    # Extract company details from lookup.

                    if (
                        tool_name == "company_lookup"
                        and result_status == "success"
                    ):

                        if isinstance(result_data, dict):

                            lookup_ticker = result_data.get(
                                "ticker"
                            )

                            lookup_company = result_data.get(
                                "company_name"
                            )

                            if lookup_ticker:
                                resolved_ticker = lookup_ticker

                            if (
                                lookup_company
                                and lookup_company != lookup_ticker
                            ):

                                resolved_company_name = lookup_company

                            elif parameters.get("company_name"):

                                resolved_company_name = (
                                    parameters["company_name"]
                                )

                    # Update task status.

                    if result_status == "success":

                        if hasattr(task, "status"):
                            task.status = "completed"
                        else:
                            task["status"] = "completed"

                        completed_task_ids.add(task_id)

                        execution_trace.append(
                            self.add_trace(
                                state,
                                "tool_execution",
                                "completed",
                                f"{tool_name} completed successfully.",
                                {
                                    "ticker": resolved_ticker,
                                    "parameters": parameters
                                }
                            )
                        )

                    else:

                        if hasattr(task, "status"):
                            task.status = "failed"
                        else:
                            task["status"] = "failed"

                        error_message = (
                            normalized_result.error_message
                            or "Tool execution failed."
                        )

                        errors.append(
                            f"{tool_name}: {error_message}"
                        )

                        execution_trace.append(
                            self.add_trace(
                                state,
                                "tool_execution",
                                "failed",
                                f"{tool_name}: {error_message}"
                            )
                        )

                except Exception as exc:

                    error_message = str(exc)

                    errors.append(
                        f"{tool_name}: {error_message}"
                    )

                    tool_results[task_id] = ToolResult(
                        tool_name=tool_name,
                        status="error",
                        data={},
                        error_message=error_message,
                        source_references=[]
                    )

                    if hasattr(task, "status"):
                        task.status = "failed"
                    else:
                        task["status"] = "failed"

                    execution_trace.append(
                        self.add_trace(
                            state,
                            "tool_execution",
                            "failed",
                            f"{tool_name}: {error_message}"
                        )
                    )

                pending_tasks.remove(task)

        completed_count = sum(
            1
            for task in tasks
            if (
                task.status
                if hasattr(task, "status")
                else task.get("status")
            ) == "completed"
        )

        workflow_status = (
            "verifying"
            if completed_count > 0
            else "failed"
        )

        return {
            "tasks": tasks,
            "tool_results": tool_results,
            "execution_trace": execution_trace,
            "errors": errors,
            "ticker": resolved_ticker,
            "company_name": resolved_company_name,
            "status": workflow_status
        }

    # ======================================================
    # NODE 3: EVIDENCE COLLECTION
    # ======================================================

    def evidence_collection_node(self, state):

        tool_results = state.get(
            "tool_results",
            {}
        )

        evidence = list(
            state.get("evidence", [])
        )

        execution_trace = list(
            state.get("execution_trace", [])
        )

        for task_id, result in tool_results.items():

            result = self.normalize_result(result)

            if result.status != "success":
                continue

            data = result.data or {}

            tool_name = result.tool_name

            # ----------------------------------------------
            # DOCUMENT EVIDENCE
            # ----------------------------------------------

            if tool_name == "document_retrieval_tool":

                documents = (
                    data.get("results")
                    or data.get("documents")
                    or []
                )

                for index, document in enumerate(documents):

                    if not isinstance(document, dict):
                        continue

                    content = (
                        document.get("chunk_text")
                        or document.get("content")
                        or document.get("text")
                        or ""
                    )

                    if not content:
                        continue

                    source = (
                        document.get("source")
                        or document.get("document")
                        or document.get("document_name")
                        or "Unknown document"
                    )

                    # IMPORTANT:
                    # Support both the original retriever
                    # field and the normalized tool field.
                    page_number = next(
                        (
                            document.get(key)
                            for key in [
                                "pdf_page_number",
                                "page_number",
                                "page",
                                "pdf_page",
                            ]
                            if (
                                document.get(key) is not None
                                and str(
                                    document.get(key)
                                ).strip()
                            )
                        ),
                        None,
                    )

                    evidence.append(
                        EvidenceItem(
                            evidence_id=(
                                f"{task_id}_doc_{index + 1}"
                            ),
                            source_type="document",
                            content=str(content),
                            source=str(source),
                            company_name=document.get(
                                "company_name"
                            ),
                            ticker=document.get("ticker"),
                            metric_name=None,
                            metric_value=None,
                            unit=None,
                            page_number=page_number
                        )
                    )

            # ----------------------------------------------
            # CALCULATION EVIDENCE
            # ----------------------------------------------

            elif tool_name == "ratio_calculator":

                evidence.append(
                    EvidenceItem(
                        evidence_id=f"{task_id}_calculation",
                        source_type="calculation",
                        content=str(data),
                        source="Quantitative calculation tool",
                        ticker=state.get("ticker"),
                        company_name=state.get("company_name")
                    )
                )

            # ----------------------------------------------
            # OTHER QUANTITATIVE EVIDENCE
            # ----------------------------------------------

            else:

                evidence.append(
                    EvidenceItem(
                        evidence_id=f"{task_id}_evidence",
                        source_type="quantitative",
                        content=str(data),
                        source=f"Tool: {tool_name}",
                        ticker=state.get("ticker"),
                        company_name=state.get("company_name")
                    )
                )

        execution_trace.append(
            self.add_trace(
                state,
                "evidence_collection",
                "completed",
                "Evidence collection completed.",
                {
                    "evidence_count": len(evidence)
                }
            )
        )

        return {
            "evidence": evidence,
            "execution_trace": execution_trace
        }

    # ======================================================
    # NODE 4: VERIFICATION
    # ======================================================

    def verification_node(self, state):

        execution_trace = list(
            state.get("execution_trace", [])
        )

        try:

            from src.agents.research.verification import (
                ResearchVerifier
            )

            verifier = ResearchVerifier()

            verification_result = verifier.verify(state)

            verification_passed = (
                verification_result.passed
            )

            execution_trace.append(
                self.add_trace(
                    state,
                    "verification",
                    (
                        "completed"
                        if verification_passed
                        else "failed"
                    ),
                    (
                        "Verification passed."
                        if verification_passed
                        else "Verification failed."
                    )
                )
            )

            return {
                "verification_result": verification_result,
                "verification_passed": verification_passed,
                "execution_trace": execution_trace,
                "status": (
                    "awaiting_approval"
                    if verification_passed
                    else "failed"
                )
            }

        except Exception as exc:

            execution_trace.append(
                self.add_trace(
                    state,
                    "verification",
                    "failed",
                    str(exc)
                )
            )

            return {
                "verification_passed": False,
                "execution_trace": execution_trace,
                "errors": state.get("errors", []) + [str(exc)],
                "status": "failed"
            }

    # ======================================================
    # NODE 5: HUMAN APPROVAL
    # ======================================================

    def human_approval_node(self, state):

        approved = state.get("human_approval")

        execution_trace = list(
            state.get("execution_trace", [])
        )

        if approved is True:

            execution_trace.append(
                self.add_trace(
                    state,
                    "human_approval",
                    "approved",
                    "Human approval received."
                )
            )

            return {
                "status": "generating_report",
                "execution_trace": execution_trace
            }

        if approved is False:

            execution_trace.append(
                self.add_trace(
                    state,
                    "human_approval",
                    "rejected",
                    "Human approval rejected."
                )
            )

            return {
                "status": "failed",
                "execution_trace": execution_trace
            }

        execution_trace.append(
            self.add_trace(
                state,
                "human_approval",
                "pending",
                "Waiting for human approval."
            )
        )

        return {
            "status": "awaiting_approval",
            "execution_trace": execution_trace
        }

    # ======================================================
    # NODE 6: REPORT GENERATION
    # ======================================================

    def report_generation_node(self, state):

        execution_trace = list(
            state.get("execution_trace", [])
        )

        if not state.get("verification_passed"):

            return {
                "status": "failed",
                "errors": state.get("errors", []) + [
                    "Report generation blocked: verification did not pass."
                ]
            }

        if state.get("human_approval") is not True:

            return {
                "status": "failed",
                "errors": state.get("errors", []) + [
                    "Report generation blocked: human approval is required."
                ]
            }

        try:

            from src.agents.research.report import (
                ResearchReportGenerator
            )

            report_generator = ResearchReportGenerator()

            report = report_generator.generate_report(state)

            execution_trace.append(
                self.add_trace(
                    state,
                    "report_generation",
                    "completed",
                    "Research report generated successfully."
                )
            )

            return {
                "draft_report": report,
                "final_report": report,
                "status": "completed",
                "execution_trace": execution_trace
            }

        except Exception as exc:

            execution_trace.append(
                self.add_trace(
                    state,
                    "report_generation",
                    "fallback",
                    f"Using fallback report: {str(exc)}"
                )
            )

            try:

                report_generator = ResearchReportGenerator()

                fallback_report = (
                    report_generator.generate_fallback_report(
                        state
                    )
                )

                return {
                    "draft_report": fallback_report,
                    "final_report": fallback_report,
                    "status": "completed",
                    "execution_trace": execution_trace,
                    "errors": state.get("errors", []) + [
                        f"LLM report generation failed: {str(exc)}"
                    ]
                }

            except Exception as fallback_exc:

                return {
                    "status": "failed",
                    "execution_trace": execution_trace,
                    "errors": state.get("errors", []) + [
                        str(exc),
                        f"Fallback report failed: {str(fallback_exc)}"
                    ]
                }
