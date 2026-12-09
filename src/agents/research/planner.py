
import json
import re

from src.generation.generator import OpenRouterGenerator

from src.agents.research.schemas import (
    ResearchPlan,
)


# --------------------------------------------------
# AVAILABLE RESEARCH TOOLS
# --------------------------------------------------

AVAILABLE_TOOLS = {
    "company_lookup",
    "financial_data_tool",
    "ratio_calculator",
    "risk_analysis_tool",
    "forecasting_tool",
    "document_retrieval_tool",
    "comparison_tool",
    "chart_generator",
}


# --------------------------------------------------
# RESEARCH PLANNER
# --------------------------------------------------

class ResearchPlanner:

    def __init__(self, generator=None):

        self.generator = generator or OpenRouterGenerator()


    # --------------------------------------------------
    # BUILD PLANNING PROMPT
    # --------------------------------------------------

    def build_prompt(self, research_question):

        schema = ResearchPlan.model_json_schema()

        prompt = f"""
You are the research planning component of FinSight Intelligence,
an AI-powered financial research and risk intelligence platform.

Your responsibility is to decompose a user's financial research
question into a structured list of executable research tasks.

USER RESEARCH QUESTION:
{research_question}


AVAILABLE TOOLS:

1. company_lookup
   Identifies the company and its stock ticker.

2. financial_data_tool
   Retrieves historical financial trends and structured financial data.

3. ratio_calculator
   Calculates relevant financial ratios using available financial data.

4. risk_analysis_tool
   Retrieves historical anomaly detection results and risk indicators.

5. forecasting_tool
   Retrieves revenue forecasts and forecasting evaluation results.

6. document_retrieval_tool
   Retrieves relevant ESG and financial document evidence.

7. comparison_tool
   Compares financial metrics, historical trends and model results.

8. chart_generator
   Generates charts from retrieved financial data.


PLANNING RULES:

- Break the research question into clear, specific tasks.
- Assign only the available tool names listed above.
- Do not invent financial data or research findings.
- Do not generate answers or a final report.
- Include only tasks relevant to the user's question.
- Include company identification when a company is mentioned.
- Include financial data retrieval before ratio calculations.
- Include data retrieval before comparisons.
- Include relevant document retrieval when the question requires
  ESG or document-based evidence.
- Include chart generation only when visual analysis is useful
  or explicitly requested.
- Use task IDs such as task_001, task_002 and task_003.
- Use depends_on to specify task dependencies.
- Tasks that do not depend on other tasks should have an empty
  depends_on list.
- Set every task status to pending.
- Set required to true for essential research tasks.
- Do not include verification or report generation as tool tasks.
  Those will be handled by separate workflow nodes.
- If the company ticker is unknown, leave ticker as null.
- Do not guess a ticker.

OUTPUT REQUIREMENTS:

Return ONLY valid JSON.
Do not use Markdown code fences.
Do not include explanations outside the JSON.

Your JSON must follow this Pydantic schema:

{json.dumps(schema, indent=2)}
"""

        return prompt


    # --------------------------------------------------
    # EXTRACT JSON RESPONSE
    # --------------------------------------------------

    @staticmethod
    def extract_json(response):

        response = response.strip()

        # Remove Markdown JSON code fences if present.
        response = re.sub(
            r"^```(?:json)?\s*",
            "",
            response,
            flags=re.IGNORECASE,
        )

        response = re.sub(
            r"\s*```$",
            "",
            response,
        )

        # Extract the JSON object.
        start = response.find("{")
        end = response.rfind("}")

        if start == -1 or end == -1:
            raise ValueError(
                "Planner did not return a valid JSON object."
            )

        return json.loads(response[start:end + 1])


    # --------------------------------------------------
    # VALIDATE RESEARCH PLAN
    # --------------------------------------------------

    @staticmethod
    def validate_plan(plan):

        task_ids = {
            task.task_id
            for task in plan.tasks
        }

        if len(task_ids) != len(plan.tasks):
            raise ValueError(
                "Research plan contains duplicate task IDs."
            )

        for task in plan.tasks:

            if task.tool_name not in AVAILABLE_TOOLS:
                raise ValueError(
                    f"Unsupported research tool: {task.tool_name}"
                )

            for dependency in task.depends_on:

                if dependency not in task_ids:
                    raise ValueError(
                        f"Unknown task dependency: {dependency}"
                    )

                if dependency == task.task_id:
                    raise ValueError(
                        "A task cannot depend on itself."
                    )

        return plan


    # --------------------------------------------------
    # GENERATE RESEARCH PLAN
    # --------------------------------------------------

    def generate_plan(self, research_question):

        if not research_question or not research_question.strip():
            raise ValueError(
                "Research question cannot be empty."
            )

        prompt = self.build_prompt(research_question)

        response = self.generator.generate(prompt)

        plan_data = self.extract_json(response)

        plan = ResearchPlan.model_validate(plan_data)

        plan = self.validate_plan(plan)

        return plan
