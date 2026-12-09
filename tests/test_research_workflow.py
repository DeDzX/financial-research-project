import importlib
import unittest
from unittest.mock import patch
from uuid import uuid4

import src.agents.research.tools as research_tools_module
import src.retrieval.dense as dense_module
import src.vector_db.local_client as local_client_module
from src.agents.research.graph import FinancialResearchGraph
from src.agents.research.nodes import ResearchWorkflowNodes
from src.agents.research.report import ResearchReportGenerator
from src.agents.research.schemas import (
    EvidenceItem,
    ResearchPlan,
    ResearchTask,
    ToolResult,
)
from src.agents.research.tools import ResearchTools
from src.agents.research.verification import ResearchVerifier
from src.retrieval.dense import DenseRetriever
from src.vector_db.ingest import connect_qdrant
from src.api.research import (
    ResearchRunRequest,
    ResearchService,
)


class ResearchWorkflowTests(unittest.TestCase):
    def test_new_nodes_use_reloaded_research_tools_class(self):
        importlib.reload(research_tools_module)

        nodes = ResearchWorkflowNodes(planner=object())

        self.assertIsInstance(
            nodes.tools,
            research_tools_module.ResearchTools,
        )

    def test_empty_planner_ticker_is_replaced_with_lookup_ticker(self):
        class RecordingTools:
            def __init__(self):
                self.calls = []

            def execute(self, tool_name, parameters):
                self.calls.append((tool_name, parameters.copy()))
                data = (
                    {"ticker": "ADBE", "company_name": "Adobe Inc."}
                    if tool_name == "company_lookup"
                    else {"ticker": parameters.get("ticker")}
                )
                return ToolResult(
                    tool_name=tool_name,
                    status="success",
                    data=data,
                )

        tools = RecordingTools()
        nodes = ResearchWorkflowNodes(planner=object(), tools=tools)
        tasks = [
            ResearchTask(
                task_id="lookup",
                task_name="Lookup",
                description="Resolve Adobe.",
                tool_name="company_lookup",
                input_parameters={"company_name": "Adobe Inc."},
            ),
            ResearchTask(
                task_id="financials",
                task_name="Financials",
                description="Retrieve financials.",
                tool_name="financial_data_tool",
                depends_on=["lookup"],
                input_parameters={"ticker": None},
            ),
        ]

        nodes.execute_tools_node({
            "research_question": "Research Adobe Inc.",
            "research_plan": ResearchPlan(
                research_question="Research Adobe Inc.",
                company_name="Adobe Inc.",
                tasks=tasks,
            ),
            "tasks": tasks,
        })

        self.assertEqual(tools.calls[1][1]["ticker"], "ADBE")

    def test_unavailable_coverage_warns_but_tool_errors_fail(self):
        task = ResearchTask(
            task_id="risk",
            task_name="Risk",
            description="Check risk coverage.",
            tool_name="risk_analysis_tool",
            status="completed",
        )
        evidence = [
            EvidenceItem(
                evidence_id="financial-evidence",
                source_type="quantitative",
                content="Financial results were retrieved.",
            )
        ]
        coverage_result = ToolResult(
            tool_name="risk_analysis_tool",
            status="success",
            data={
                "ticker": "ADBE",
                "coverage_available": False,
                "message": "No anomaly observations are available for ADBE.",
            },
        )

        verification = ResearchVerifier().verify({
            "tasks": [task],
            "evidence": evidence,
            "tool_results": {"risk": coverage_result},
        })

        self.assertTrue(verification.passed)
        coverage_check = next(
            check
            for check in verification.checks
            if check.check_name == "data_coverage"
        )
        self.assertTrue(coverage_check.passed)
        self.assertIn("Warning:", coverage_check.details)
        self.assertIn("No anomaly observations", coverage_check.details)

        failed_verification = ResearchVerifier().verify({
            "tasks": [task],
            "evidence": evidence,
            "tool_results": {
                "risk": ToolResult(
                    tool_name="risk_analysis_tool",
                    status="error",
                    error_message="Tool failed.",
                )
            },
        })
        self.assertFalse(failed_verification.passed)

    def test_dense_retrievers_share_one_local_qdrant_client(self):
        class FakeClient:
            def __init__(self, path):
                self.path = path
                self.closed = False

            def collection_exists(self, collection_name):
                return True

            def close(self):
                self.closed = True

        clients = []

        def create_client(path):
            client = FakeClient(path)
            clients.append(client)
            return client

        local_client_module.close_local_qdrant_clients()
        with (
            patch.object(
                local_client_module,
                "QdrantClient",
                side_effect=create_client,
            ),
            patch.object(
                dense_module,
                "SentenceTransformer",
                side_effect=lambda model_name: object(),
            ),
        ):
            first = DenseRetriever(model_name="test-model")
            second = DenseRetriever(model_name="test-model")
            self.assertIs(first.client, second.client)
            self.assertIs(first.client, connect_qdrant())
            self.assertEqual(len(clients), 1)

        local_client_module.close_local_qdrant_clients()
        self.assertTrue(clients[0].closed)

    def test_complete_adobe_workflow_reaches_approval_and_generates_report(self):
        class FakeDocumentRetriever:
            def search(self, query, top_k=5, filters=None):
                return [{
                    "chunk_id": "adobe-esg-1",
                    "document_name": "Adobe ESG Report",
                    "pdf_page_number": 12,
                    "chunk_text": "Adobe describes its ESG commitments.",
                    "retrieval_score": 0.9,
                }]

        class FixedPlanner:
            def __init__(self):
                self.plan = ResearchPlan(
                    research_question="Research Adobe Inc. (ADBE).",
                    company_name="Adobe Inc.",
                    tasks=[
                        ResearchTask(
                            task_id="lookup",
                            task_name="Company lookup",
                            description="Identify Adobe.",
                            tool_name="company_lookup",
                            input_parameters={
                                "company_name": "Adobe Inc."
                            },
                        ),
                        ResearchTask(
                            task_id="financials",
                            task_name="Financial data",
                            description="Retrieve financial data.",
                            tool_name="financial_data_tool",
                            depends_on=["lookup"],
                            input_parameters={"ticker": None},
                        ),
                        ResearchTask(
                            task_id="ratios",
                            task_name="Ratios",
                            description="Calculate financial ratios.",
                            tool_name="ratio_calculator",
                            depends_on=["financials"],
                        ),
                        ResearchTask(
                            task_id="risk",
                            task_name="Risk",
                            description="Assess anomaly coverage.",
                            tool_name="risk_analysis_tool",
                            depends_on=["financials"],
                            input_parameters={"ticker": None},
                        ),
                        ResearchTask(
                            task_id="forecast",
                            task_name="Forecast",
                            description="Retrieve revenue forecasts.",
                            tool_name="forecasting_tool",
                            depends_on=["financials"],
                            input_parameters={"ticker": None},
                        ),
                        ResearchTask(
                            task_id="documents",
                            task_name="ESG documents",
                            description="Retrieve ESG evidence.",
                            tool_name="document_retrieval_tool",
                            input_parameters={"query": "Adobe ESG"},
                        ),
                        ResearchTask(
                            task_id="comparison",
                            task_name="Compare trends",
                            description="Compare Adobe trends.",
                            tool_name="comparison_tool",
                            depends_on=["ratios", "risk", "forecast"],
                            input_parameters={"tickers": ["ADBE"]},
                        ),
                    ],
                )

            def generate_plan(self, research_question):
                return self.plan

            @staticmethod
            def validate_plan(plan):
                return plan

        class FixedReportGenerator:
            def generate_report(self, state):
                return "Approved report."

            def generate_fallback_report(self, state):
                return "Fallback report."

        tools = ResearchTools(
            document_retriever=FakeDocumentRetriever()
        )
        nodes = ResearchWorkflowNodes(
            planner=FixedPlanner(),
            tools=tools,
        )
        graph = FinancialResearchGraph(
            nodes=nodes,
            report_generator=FixedReportGenerator(),
        )
        thread_id = f"adobe-test-{uuid4().hex}"

        paused_state = graph.run(
            "Research Adobe Inc. (ADBE).",
            thread_id,
        )

        self.assertEqual(paused_state["ticker"], "ADBE")
        self.assertEqual(paused_state["status"], "awaiting_approval")
        self.assertTrue(paused_state["verification_passed"])
        snapshot = graph.graph.get_state({
            "configurable": {"thread_id": thread_id}
        })
        self.assertEqual(snapshot.next, ("human_approval",))
        financial_result = paused_state["tool_results"]["financials"]
        self.assertEqual(
            financial_result.data["available_observation_count"],
            35,
        )
        self.assertTrue(
            financial_result.data["latest_financial_observation"]
        )
        self.assertIn(
            "saas_financial_features.csv",
            financial_result.source_references,
        )
        self.assertEqual(
            paused_state["tool_results"]["ratios"].status,
            "success",
        )
        self.assertEqual(
            len(paused_state["tool_results"]["ratios"].data["ratios"]),
            9,
        )
        self.assertFalse(
            paused_state["tool_results"]["risk"].data[
                "coverage_available"
            ]
        )
        self.assertTrue(
            paused_state["tool_results"]["forecast"].data["forecasts"]
        )
        self.assertEqual(
            paused_state["tool_results"]["documents"].data["documents"][0][
                "page_number"
            ],
            12,
        )
        self.assertEqual(
            paused_state["tool_results"]["comparison"].status,
            "success",
        )
        coverage_check = next(
            check
            for check in paused_state["verification_result"].checks
            if check.check_name == "data_coverage"
        )
        self.assertTrue(coverage_check.passed)
        self.assertIn("Warning:", coverage_check.details)

        completed_state = graph.submit_approval(thread_id, approved=True)
        self.assertEqual(completed_state["status"], "completed")
        self.assertEqual(completed_state["final_report"], "Approved report.")

    def test_fallback_report_discloses_unavailable_anomaly_coverage(self):
        report = ResearchReportGenerator().generate_fallback_report({
            "tool_results": {
                "risk": ToolResult(
                    tool_name="risk_analysis_tool",
                    status="success",
                    data={
                        "coverage_available": False,
                        "message": (
                            "No anomaly observations are available for ADBE."
                        ),
                    },
                )
            }
        })

        self.assertIn("## Data Limitations", report)
        self.assertIn("No anomaly observations are available for ADBE", report)

    def test_report_prompt_distinguishes_historical_predictions(self):
        generator = object.__new__(ResearchReportGenerator)
        prompt = generator.build_prompt({
            "research_question": "Analyze Adobe",
            "company_name": "Adobe Inc.",
            "ticker": "ADBE",
            "tool_results": {
                "forecast": {
                    "data": {
                        "forecast_type": "historical_test_set_predictions",
                        "genuine_future_forecasts_available": False,
                    }
                }
            },
        })

        self.assertIn(
            "historical test-set predictions",
            prompt.lower(),
        )
        self.assertIn(
            "genuine future predictions",
            prompt.lower(),
        )
        self.assertIn(
            "Holt Exponential Smoothing",
            prompt,
        )
        self.assertIn(
            "RPO",
            prompt,
        )
        self.assertIn(
            "result_count",
            prompt,
        )

    def test_forecast_tool_marks_adobe_as_historical_test_set_only(self):
        tools = ResearchTools(document_retriever=object())
        result = tools.forecasting_tool({"ticker": "ADBE"})

        self.assertEqual(
            result.status,
            "success",
        )
        self.assertEqual(
            result.data["forecast_type"],
            "historical_test_set_predictions",
        )
        self.assertFalse(
            result.data["genuine_future_forecasts_available"],
        )
        self.assertTrue(
            result.data["forecasts"],
        )
        self.assertTrue(
            result.data["model_evaluation"],
        )

    def test_research_request_validation_and_unique_thread_service(self):
        with self.assertRaises(Exception):
            ResearchRunRequest(
                company="",
                ticker="ADBE",
                research_question="Too short",
            )

        with self.assertRaises(Exception):
            ResearchRunRequest(
                company="Adobe",
                ticker="ADBE",
                research_question="",
            )

        service = ResearchService()
        first = f"research-{uuid4().hex[:12]}"
        second = f"research-{uuid4().hex[:12]}"
        self.assertNotEqual(first, second)
        service._states[first] = {
            "thread_id": first,
            "status": "awaiting_approval",
            "human_approval_pending": True,
            "verification_passed": True,
            "verification_result": None,
            "completed_steps": [],
            "tasks": [],
            "tool_results": {},
            "execution_trace": [],
            "draft_report": "",
            "final_report": "",
            "errors": [],
        }
        service_status = service.status(first)
        self.assertEqual(service_status["thread_id"], first)
        self.assertTrue(service_status["human_approval_pending"])

    def test_research_service_rejection_and_report_states(self):
        class MockGraph:
            class Snapshot:
                values = None

            def __init__(self):
                self.graph = self
                self.submit_calls = []

            def get_state(self, config):
                return self.Snapshot()

            def submit_approval(self, thread_id, approved):
                self.submit_calls.append((thread_id, approved))
                return {
                    "status": "failed" if not approved else "completed",
                    "human_approval": approved,
                    "company_name": "Adobe Inc.",
                    "ticker": "ADBE",
                    "verification_passed": True,
                    "verification_result": None,
                    "tasks": [],
                    "tool_results": {},
                    "execution_trace": [],
                    "draft_report": "",
                    "final_report": "Approved report." if approved else "",
                    "errors": [],
                }

        service = ResearchService()
        thread_id = "research-test"
        service._states[thread_id] = {
            "thread_id": thread_id,
            "status": "awaiting_approval",
            "human_approval_pending": True,
            "verification_passed": True,
            "verification_result": None,
            "completed_steps": [],
            "tasks": [],
            "tool_results": {},
            "execution_trace": [],
            "draft_report": "Draft.",
            "final_report": "",
            "errors": [],
        }
        mock_graph = MockGraph()
        service._graph = mock_graph

        rejected = service.approval(thread_id, approved=False)
        self.assertEqual(rejected["status"], "failed")
        self.assertEqual(mock_graph.submit_calls[-1], (thread_id, False))

    def test_streamlit_integrates_research_and_preserves_qa(self):
        from pathlib import Path

        app_text = (
            Path("streamlit_app/app.py")
            .read_text(encoding="utf-8")
        )

        self.assertIn("Financial Research", app_text)
        self.assertIn("Document Q&A", app_text)
        self.assertIn("/research/run", app_text)
        self.assertIn("/research/approval/", app_text)
        self.assertIn("/ask", app_text)
        self.assertIn("Download report", app_text)

    def test_react_integrates_research_and_preserves_existing_pages(self):
        from pathlib import Path

        app_text = (
            Path("frontend/src/App.jsx")
            .read_text(encoding="utf-8")
        )
        pages_text = (
            Path("frontend/src/pages.jsx")
            .read_text(encoding="utf-8")
        )
        vite_text = (
            Path("frontend/vite.config.js")
            .read_text(encoding="utf-8")
        )

        self.assertIn("Agentic research", app_text)
        self.assertIn("path: '/research'", app_text)
        self.assertIn("export function ResearchPage", pages_text)
        self.assertIn("/research/run", pages_text)
        self.assertIn("/research/status/", pages_text)
        self.assertIn("/research/approval/", pages_text)
        self.assertIn("Download Markdown", pages_text)
        self.assertIn("'/research':", vite_text)


if __name__ == "__main__":
    unittest.main()
