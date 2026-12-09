
from src.agents.research.schemas import (
    VerificationCheck,
    VerificationResult,
)


class ResearchVerifier:

    # --------------------------------------------------
    # MAIN VERIFICATION METHOD
    # --------------------------------------------------

    def verify(self, state: dict) -> VerificationResult:

        tasks = state.get("tasks", [])
        evidence = state.get("evidence", [])
        tool_results = state.get("tool_results", {})

        checks = []

        # 1. Task execution check
        checks.append(
            self.check_task_execution(tasks)
        )

        # 2. Required task check
        checks.append(
            self.check_required_tasks(tasks)
        )

        # 3. Evidence availability check
        checks.append(
            self.check_evidence(evidence)
        )

        # 4. Tool execution check
        checks.append(
            self.check_tool_results(tool_results)
        )

        # 5. Document citation check
        checks.append(
            self.check_document_citations(evidence)
        )

        # 6. Missing coverage check
        checks.append(
            self.check_data_coverage(tool_results)
        )

        # 7. Evidence quality check
        checks.append(
            self.check_evidence_quality(evidence)
        )

        failed_checks = [
            check for check in checks
            if not check.passed
        ]

        blocking_failures = [
            check for check in failed_checks
            if check.severity != "low"
        ]

        passed = len(blocking_failures) == 0

        issues = [
            check.details
            for check in failed_checks
        ]

        return VerificationResult(
            passed=passed,
            checks=checks,
            issues=issues,
            retryable=False,
        )

    # --------------------------------------------------
    # 1. TASK EXECUTION
    # --------------------------------------------------

    @staticmethod
    def check_task_execution(tasks):

        completed = [
            task for task in tasks
            if task.status == "completed"
        ]

        return VerificationCheck(
            check_name="task_execution",
            passed=len(completed) > 0,
            details=(
                f"{len(completed)} of {len(tasks)} tasks completed."
            ),
            severity="high",
        )

    # --------------------------------------------------
    # 2. REQUIRED TASKS
    # --------------------------------------------------

    @staticmethod
    def check_required_tasks(tasks):

        failed = [
            task for task in tasks
            if task.required
            and task.status != "completed"
        ]

        return VerificationCheck(
            check_name="required_tasks",
            passed=len(failed) == 0,
            details=(
                "All required tasks completed."
                if not failed
                else (
                    "Required tasks not completed: "
                    + ", ".join(
                        task.task_id for task in failed
                    )
                )
            ),
            severity="high",
        )

    # --------------------------------------------------
    # 3. EVIDENCE AVAILABILITY
    # --------------------------------------------------

    @staticmethod
    def check_evidence(evidence):

        return VerificationCheck(
            check_name="evidence_availability",
            passed=len(evidence) > 0,
            details=(
                f"{len(evidence)} evidence items collected."
            ),
            severity="high",
        )

    # --------------------------------------------------
    # 4. TOOL RESULTS
    # --------------------------------------------------

    @staticmethod
    def check_tool_results(tool_results):

        failed = [
            task_id
            for task_id, result in tool_results.items()
            if result.status == "error"
        ]

        return VerificationCheck(
            check_name="tool_execution",
            passed=len(failed) == 0,
            details=(
                "All executed tools returned success."
                if not failed
                else (
                    "Tools returned errors: "
                    + ", ".join(failed)
                )
            ),
            severity="medium",
        )

    # --------------------------------------------------
    # 5. DOCUMENT CITATIONS
    # --------------------------------------------------

    @staticmethod
    def check_document_citations(evidence):

        document_evidence = [
            item for item in evidence
            if item.source_type == "document"
        ]

        if not document_evidence:
            return VerificationCheck(
                check_name="document_citations",
                passed=True,
                details=(
                    "No document evidence was used; "
                    "document citation check not applicable."
                ),
                severity="low",
            )

        missing_source = [
            item.evidence_id
            for item in document_evidence
            if not item.source
        ]

        missing_page = [
            item.evidence_id
            for item in document_evidence
            if item.page_number is None
        ]

        passed = (
            len(missing_source) == 0
            and len(missing_page) == 0
        )

        details = []

        if missing_source:
            details.append(
                "Missing document source: "
                + ", ".join(missing_source)
            )

        if missing_page:
            details.append(
                "Missing page number: "
                + ", ".join(missing_page)
            )

        if not details:
            details.append(
                f"{len(document_evidence)} document evidence "
                "items contain source and page references."
            )

        return VerificationCheck(
            check_name="document_citations",
            passed=passed,
            details=" ".join(details),
            severity="medium",
        )

    # --------------------------------------------------
    # 6. DATA COVERAGE
    # --------------------------------------------------

    @staticmethod
    def check_data_coverage(tool_results):

        limitations = []

        for task_id, result in tool_results.items():

            data = result.data or {}

            if data.get("coverage_available") is False:
                limitations.append(
                    f"{task_id}: "
                    + data.get(
                        "message",
                        "Data coverage unavailable.",
                    )
                )

        return VerificationCheck(
            check_name="data_coverage",
            passed=True,
            details=(
                "No explicit data coverage limitations reported."
                if not limitations
                else "Warning: " + " ".join(limitations)
            ),
            severity="low",
        )

    # --------------------------------------------------
    # 7. EVIDENCE QUALITY
    # --------------------------------------------------

    @staticmethod
    def check_evidence_quality(evidence):

        empty_items = [
            item.evidence_id
            for item in evidence
            if not item.content or not item.content.strip()
        ]

        return VerificationCheck(
            check_name="evidence_quality",
            passed=len(empty_items) == 0,
            details=(
                "All evidence items contain content."
                if not empty_items
                else (
                    "Empty evidence items: "
                    + ", ".join(empty_items)
                )
            ),
            severity="medium",
        )
