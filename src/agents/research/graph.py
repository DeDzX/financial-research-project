
from datetime import datetime, timezone

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from src.agents.research.state import ResearchState
from src.agents.research.nodes import ResearchWorkflowNodes
from src.agents.research.verification import ResearchVerifier
from src.agents.research.report import ResearchReportGenerator
from src.agents.research.schemas import TraceEntry


class FinancialResearchGraph:

    def __init__(
        self,
        nodes=None,
        verifier=None,
        report_generator=None,
        checkpointer=None,
    ):
        self.nodes = nodes or ResearchWorkflowNodes()
        self.verifier = verifier or ResearchVerifier()
        self.report_generator = (
            report_generator or ResearchReportGenerator()
        )
        self.checkpointer = checkpointer or InMemorySaver()

        self.graph = self.build_graph()

    # --------------------------------------------------
    # VERIFICATION NODE
    # --------------------------------------------------

    def verification_node(self, state: dict) -> dict:

        result = self.verifier.verify(state)

        return {
            "verification_result": result,
            "verification_passed": result.passed,
            "status": (
                "awaiting_approval"
                if result.passed
                else "failed"
            ),
            "errors": (
                list(state.get("errors", []))
                + result.issues
            ),
            "execution_trace": self.nodes.add_trace(
                state,
                "verification",
                "completed" if result.passed else "failed",
                "Verification passed."
                if result.passed
                else "Verification failed.",
                {
                    "passed": result.passed,
                    "checks": len(result.checks),
                    "issues": len(result.issues),
                },
            ),
        }

    # --------------------------------------------------
    # REPORT GENERATION NODE
    # --------------------------------------------------

    def report_generation_node(self, state: dict) -> dict:

        try:
            report = self.report_generator.generate_report(state)

            return {
                "draft_report": report,
                "final_report": report,
                "status": "completed",
                "execution_trace": self.nodes.add_trace(
                    state,
                    "report_generation",
                    "completed",
                    "Research report generated successfully.",
                ),
            }

        except Exception as exc:

            # Use the evidence-based fallback report if
            # OpenRouter generation fails.
            try:
                report = (
                    self.report_generator.generate_fallback_report(
                        state
                    )
                )

                return {
                    "draft_report": report,
                    "final_report": report,
                    "status": "completed",
                    "errors": (
                        list(state.get("errors", []))
                        + [
                            "LLM report generation failed: "
                            + str(exc)
                        ]
                    ),
                    "execution_trace": self.nodes.add_trace(
                        state,
                        "report_generation",
                        "completed",
                        "Fallback report generated.",
                        {"llm_error": str(exc)},
                    ),
                }

            except Exception as fallback_exc:

                return {
                    "status": "failed",
                    "errors": (
                        list(state.get("errors", []))
                        + [
                            str(exc),
                            str(fallback_exc),
                        ]
                    ),
                    "execution_trace": self.nodes.add_trace(
                        state,
                        "report_generation",
                        "failed",
                        str(fallback_exc),
                    ),
                }

    # --------------------------------------------------
    # CONDITIONAL ROUTING
    # --------------------------------------------------

    @staticmethod
    def route_after_verification(state: dict):

        if state.get("verification_passed"):
            return "human_approval"

        return END

    @staticmethod
    def route_after_approval(state: dict):

        if state.get("human_approval") is True:
            return "report_generation"

        return END

    # --------------------------------------------------
    # BUILD LANGGRAPH
    # --------------------------------------------------

    def build_graph(self):

        workflow = StateGraph(ResearchState)

        # Register workflow nodes.
        workflow.add_node(
            "planning",
            self.nodes.planning_node,
        )

        workflow.add_node(
            "execute_tools",
            self.nodes.execute_tools_node,
        )

        workflow.add_node(
            "evidence_collection",
            self.nodes.evidence_collection_node,
        )

        workflow.add_node(
            "verification",
            self.verification_node,
        )

        workflow.add_node(
            "human_approval",
            self.nodes.human_approval_node,
        )

        workflow.add_node(
            "report_generation",
            self.report_generation_node,
        )

        # Main workflow sequence.
        workflow.add_edge(START, "planning")
        workflow.add_edge("planning", "execute_tools")
        workflow.add_edge(
            "execute_tools",
            "evidence_collection",
        )
        workflow.add_edge(
            "evidence_collection",
            "verification",
        )

        # Stop if verification fails.
        workflow.add_conditional_edges(
            "verification",
            self.route_after_verification,
            {
                "human_approval": "human_approval",
                END: END,
            },
        )

        # Stop if approval is not granted.
        workflow.add_conditional_edges(
            "human_approval",
            self.route_after_approval,
            {
                "report_generation": "report_generation",
                END: END,
            },
        )

        workflow.add_edge(
            "report_generation",
            END,
        )

        # Pause after verification for human review.
        return workflow.compile(
            checkpointer=self.checkpointer,
            interrupt_after=["verification"],
        )

    # --------------------------------------------------
    # RUN RESEARCH
    # --------------------------------------------------

    def run(
        self,
        research_question: str,
        thread_id: str,
        company_name: str = "",
        ticker: str = "",
    ):

        if not research_question.strip():
            raise ValueError("Research question cannot be empty.")

        initial_state = {
            "research_id": thread_id,
            "research_question": research_question,
            "company_name": company_name or "",
            "ticker": ticker or "",
            "tool_results": {},
            "evidence": [],
            "verification_passed": False,
            "retry_count": 0,
            "human_approval": None,
            "draft_report": "",
            "final_report": "",
            "execution_trace": [],
            "status": "initialized",
            "errors": [],
        }

        config = {
            "configurable": {
                "thread_id": thread_id,
            }
        }

        return self.graph.invoke(
            initial_state,
            config=config,
        )

    # --------------------------------------------------
    # HUMAN APPROVAL / REJECTION
    # --------------------------------------------------

    def submit_approval(
        self,
        thread_id: str,
        approved: bool,
    ):

        config = {
            "configurable": {
                "thread_id": thread_id,
            }
        }

        # Update the paused workflow state.
        self.graph.update_state(
            config,
            {
                "human_approval": approved,
                "status": (
                    "generating_report"
                    if approved
                    else "failed"
                ),
            },
        )

        # Resume from the human approval node.
        return self.graph.invoke(
            None,
            config=config,
        )
