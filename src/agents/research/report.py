
import json
from typing import Any

from src.generation.generator import OpenRouterGenerator


class ResearchReportGenerator:

    def __init__(self, generator=None):
        self.generator = generator or OpenRouterGenerator()

    # --------------------------------------------------
    # PREPARE RESEARCH CONTEXT
    # --------------------------------------------------

    def prepare_context(self, state: dict) -> dict:

        evidence = state.get("evidence", [])
        tool_results = state.get("tool_results", {})
        tasks = state.get("tasks", [])

        evidence_records = []

        for item in evidence:
            if hasattr(item, "model_dump"):
                item = item.model_dump()

            evidence_records.append(item)

        task_records = []

        for task in tasks:
            if hasattr(task, "model_dump"):
                task = task.model_dump()

            task_records.append(task)

        result_records = {}

        for task_id, result in tool_results.items():

            if hasattr(result, "model_dump"):
                result = result.model_dump()

            result_records[task_id] = result

        return {
            "research_question": state.get("research_question"),
            "company_name": state.get("company_name"),
            "ticker": state.get("ticker"),
            "planning_summary": getattr(
                state.get("research_plan"),
                "planning_summary",
                "",
            ),
            "tasks": task_records,
            "evidence": evidence_records,
            "tool_results": result_records,
        }

    # --------------------------------------------------
    # BUILD REPORT PROMPT
    # --------------------------------------------------

    def build_prompt(self, context: dict) -> str:

        research_context = json.dumps(
            context,
            indent=2,
            default=str,
        )

        return f"""
You are FinSight Intelligence, an AI financial research analyst.

Generate a professional, evidence-grounded financial research report.

RESEARCH QUESTION:
{context.get("research_question")}

COMPANY:
{context.get("company_name")}

TICKER:
{context.get("ticker")}

RESEARCH DATA:
{research_context}

REPORT STRUCTURE:

# Financial Research Report

## 1. Executive Summary
Summarize the most important findings.

## 2. Company Overview
Describe the company only using available evidence.

## 3. Financial Performance
Discuss available revenue trends and margins.

## 4. Financial Ratios and Historical Trends
Discuss ratios and trends only when present in the tool results.

## 5. Risk and Anomaly Analysis
Discuss detected anomalies and risk indicators.
If risk data is unavailable, clearly state that it is unavailable.

## 6. Revenue Forecasting and Model Evaluation
- The forecasting CSV must be treated as historical test-set predictions unless
  the tool explicitly reports genuine_future_forecasts_available=true.
- Label rows with target_period_end and actual_revenue as historical test
  periods; do not call them future forecasts.
- Distinguish actual revenue from each model prediction.
- Preserve MAE and RMSE test/validation metrics.
- Identify Holt Exponential Smoothing as best-performing when its MAE and RMSE
  are lowest in the available evaluation table.
- State explicitly if genuine future predictions are unavailable.

## 7. Document-Based Findings
Summarize relevant document evidence.
Include source document and page number whenever available.
Use the exact document_retrieval_tool result_count and documents list.
Do not claim that retrieved documents are about the target company unless
their company_name field or source evidence identifies that company.
If all retrieved documents belong to other companies, say so clearly.

## 8. Data Limitations
Clearly identify missing datasets, unavailable metrics,
failed tools, and incomplete evidence.

## 9. Conclusion
Provide a concise evidence-based conclusion.

STRICT RULES:

1. Use only information provided in the research data.
2. Never invent financial values, ratios, forecasts, or company facts.
3. Do not interpret missing data as zero.
4. Do not claim that a company has no risk merely because
   anomaly data is unavailable.
5. Distinguish historical results from forecasts.
6. Mention the source for important quantitative findings.
7. Include document page references when available.
8. Clearly disclose unsupported or unavailable findings.
9. Do not invent citations.
10. If evidence is insufficient, explicitly say so.
11. RPO or other financial values may be included only if they appear in the
    latest_financial_observation or another named tool result. If present,
    cite "financial_data_tool (task ID)" and the period end/source dataset.
    Never add RPO or an unsupported metric without a traceable tool field.
12. Do not state that five documents were retrieved unless the tool
    result_count or documents list contains five documents.

Return only the report in Markdown.
"""

    # --------------------------------------------------
    # GENERATE REPORT
    # --------------------------------------------------

    def generate_report(self, state: dict) -> str:

        verification = state.get("verification_result")

        if verification is None:
            raise ValueError(
                "Verification result is missing."
            )

        if not verification.passed:
            raise ValueError(
                "Cannot generate report because verification failed."
            )

        if state.get("human_approval") is not True:
            raise ValueError(
                "Human approval is required before report generation."
            )

        context = self.prepare_context(state)

        prompt = self.build_prompt(context)

        response = self.generator.generate(prompt)

        if not response:
            raise ValueError(
                "The LLM returned an empty report."
            )

        if isinstance(response, dict):
            response = response.get(
                "content",
                response.get("text", ""),
            )

        report = str(response).strip()

        if not report:
            raise ValueError(
                "The generated report contains no content."
            )

        return report

    # --------------------------------------------------
    # FALLBACK REPORT
    # --------------------------------------------------

    def generate_fallback_report(self, state: dict) -> str:

        evidence = state.get("evidence", [])
        tool_results = state.get("tool_results", {})
        coverage_limitations = []

        for task_id, result in tool_results.items():
            data = getattr(result, "data", {}) or {}

            if data.get("coverage_available") is False:
                message = data.get(
                    "message",
                    "Data coverage is unavailable.",
                )
                coverage_limitations.append(
                    f"- {task_id}: {message}"
                )

        lines = [
            "# Financial Research Report",
            "",
            f"**Research question:** "
            f"{state.get('research_question', 'Not specified')}",
            "",
            f"**Company:** "
            f"{state.get('company_name', 'Not identified')}",
            "",
            f"**Ticker:** "
            f"{state.get('ticker', 'Not identified')}",
            "",
            "## Findings",
        ]

        if evidence:
            for item in evidence:

                content = getattr(item, "content", "")
                source = getattr(item, "source", None)

                lines.append(
                    f"- {content} "
                    f"(Source: {source or 'Not specified'})"
                )
        else:
            lines.append(
                "No verified evidence was collected."
            )

        lines.extend([
            "",
            "## Tool Execution",
        ])

        for task_id, result in tool_results.items():
            lines.append(
                f"- {task_id}: {result.status}"
            )

            if result.error_message:
                lines.append(
                    f"  - Limitation: {result.error_message}"
                )

        lines.extend([
            "",
            "## Data Limitations",
        ])

        if coverage_limitations:
            lines.extend(coverage_limitations)
        else:
            lines.append("No unavailable data coverage was reported.")

        lines.extend([
            "",
            "## Conclusion",
            "This fallback report contains only available "
            "research outputs. Further analysis may be "
            "required because LLM report generation failed.",
        ])

        return "\n".join(lines)
