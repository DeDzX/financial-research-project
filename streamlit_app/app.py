import os

import requests
import streamlit as st


API_BASE = os.getenv(
    "FINSIGHT_API_BASE",
    "http://127.0.0.1:8000",
).rstrip("/")


st.set_page_config(
    page_title="FinSight Intelligence",
    page_icon="📊",
    layout="wide",
)


st.markdown(
    """
    <style>
    .stApp { background-color: #0B1120; color: #E5E7EB; }
    .block-container { max-width: 1180px; padding-top: 2rem; }
    h1, h2, h3, h4 { color: #F8FAFC; }
    .brand {
        color: #5EEAD4;
        font-size: 14px;
        font-weight: 600;
        letter-spacing: 2px;
        text-transform: uppercase;
    }
    .subtitle { color: #94A3B8; line-height: 1.7; }
    .answer-box, .progress-card {
        background: #111827;
        border: 1px solid #263247;
        border-radius: 14px;
        padding: 20px;
        margin-bottom: 16px;
    }
    div[data-testid="stTextArea"] textarea,
    div[data-testid="stTextInput"] input {
        background-color: #0B1120;
        color: #F8FAFC;
        border: 1px solid #334155;
    }
    div[data-testid="stExpander"] {
        background-color: #111827;
        border: 1px solid #263247;
        border-radius: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def safe_json(response):
    try:
        return response.json()
    except ValueError:
        return {}


def render_qa():
    st.title("Document Q&A")
    st.markdown(
        '<p class="subtitle">Evidence-grounded answers from the ESG and '
        'financial document corpus.</p>',
        unsafe_allow_html=True,
    )

    suggested_questions = [
        "What were Tongaat Hulett's Scope 1 emissions in 2021?",
        "How many female Board members did Tongaat Hulett have in 2021?",
        "What were Tongaat Hulett's Scope 2 emissions in 2021?",
        "What climate change initiatives did Tongaat Hulett report?",
    ]

    st.markdown("#### Suggested questions")
    columns = st.columns(2)

    for index, question in enumerate(suggested_questions):
        with columns[index % 2]:
            if st.button(question, key=f"qa_suggested_{index}", use_container_width=True):
                st.session_state["qa_question_input"] = question

    with st.form("qa_question_form"):
        question = st.text_area(
            "Ask a question",
            placeholder="Ask about your ESG documents...",
            height=120,
            key="qa_question_input",
        )
        submitted = st.form_submit_button(
            "Ask FinSight",
            use_container_width=True,
        )

    if submitted:
        if not question.strip():
            st.warning("Please enter a question.")
            return

        with st.spinner("Analyzing documents and generating answer..."):
            try:
                response = requests.post(
                    f"{API_BASE}/ask",
                    json={
                        "query": question.strip(),
                        "top_k": 3,
                    },
                    timeout=120,
                )

                if response.status_code == 200:
                    data = safe_json(response)
                    st.markdown("### AI Research Answer")
                    st.markdown(
                        data.get("answer", "No answer returned.")
                    )

                    sources = data.get("sources", [])

                    if sources:
                        st.divider()
                        st.markdown("### Supporting Evidence")

                        for index, source in enumerate(sources, start=1):
                            company = source.get("company", "Unknown company")
                            document = source.get(
                                "document_name",
                                "Unknown document",
                            )
                            page = source.get(
                                "pdf_page_number",
                                source.get("page", "Unknown"),
                            )
                            report_year = source.get(
                                "report_year",
                                "Unknown",
                            )
                            evidence = source.get(
                                "chunk_text",
                                source.get("evidence", ""),
                            )

                            with st.expander(
                                f"{index}. {company} · {document} · Page {page}"
                            ):
                                st.markdown(
                                    f"**Company:** {company}\n\n"
                                    f"**Document:** {document}\n\n"
                                    f"**Report year:** {report_year}\n\n"
                                    f"**PDF page:** {page}"
                                )
                                st.markdown(
                                    evidence
                                    or "No evidence text was returned."
                                )
                    else:
                        st.info(
                            "No source objects were returned for this answer."
                        )
                elif response.status_code == 503:
                    detail = safe_json(response).get(
                        "detail",
                        "The AI generation service is temporarily unavailable.",
                    )
                    st.warning(detail)
                else:
                    st.error(
                        f"API error ({response.status_code}). "
                        "Please review the request and try again."
                    )

            except requests.exceptions.ConnectionError:
                st.error(
                    "Unable to connect to FinSight API. "
                    "Please ensure the backend is running."
                )
            except requests.exceptions.Timeout:
                st.error(
                    "The request timed out. Please try again."
                )
            except requests.exceptions.RequestException:
                st.error(
                    "The request could not be completed. "
                    "Please check the API connection."
                )


RESEARCH_STAGES = [
    ("Company identification", "company"),
    ("Research planning", "planning"),
    ("Financial data retrieval", "financial_data_tool"),
    ("Financial ratio calculation", "ratio_calculator"),
    ("Risk and anomaly analysis", "risk_analysis_tool"),
    ("Revenue forecasting", "forecasting_tool"),
    ("Document retrieval", "document_retrieval_tool"),
    ("Evidence verification", "verification"),
    ("Human approval", "human_approval"),
    ("Final report generation", "report_generation"),
]


def stage_status(data, label, key):
    status = data.get("status", "running")
    tasks = data.get("tasks", [])
    trace = data.get("execution_trace", [])

    if key == "company":
        return "done" if data.get("ticker") else "active"

    if key == "planning":
        if tasks:
            return "done"
        return "active" if status == "running" else "pending"

    if key == "verification":
        verification = data.get("verification_result")
        if verification:
            return "done"
        return "active" if status == "executing" else "pending"

    if key == "human_approval":
        if data.get("human_approval_pending"):
            return "active"
        if status in ("completed", "awaiting_approval"):
            return "done"
        return "pending"

    if key == "report_generation":
        if data.get("final_report"):
            return "done"
        if status == "generating_report":
            return "active"
        return "pending"

    for task in tasks:
        if isinstance(task, dict) and task.get("tool_name") == key:
            task_status = task.get("status")
            if task_status == "completed":
                return "done"
            if task_status in ("running", "pending"):
                return "active"

    for entry in trace:
        if isinstance(entry, dict):
            message = entry.get("message", "")
            if key in message or entry.get("node_name") == key:
                if entry.get("status") in ("completed", "approved"):
                    return "done"
                if entry.get("status") == "started":
                    return "active"

    return "pending"


def render_progress(data):
    st.markdown("### Workflow Progress")

    columns = st.columns(2)

    for index, (label, key) in enumerate(RESEARCH_STAGES):
        current = stage_status(data, label, key)
        icon = "✓" if current == "done" else "●" if current == "active" else "○"

        with columns[index % 2]:
            st.markdown(
                f"**{icon} {label}**",
                help=(
                    "Completed"
                    if current == "done"
                    else "In progress"
                    if current == "active"
                    else "Pending"
                ),
            )


def fetch_research_status(thread_id):
    try:
        response = requests.get(
            f"{API_BASE}/research/status/{thread_id}",
            timeout=30,
        )

        if response.status_code == 404:
            st.error("The research thread was not found.")
            return None

        if response.status_code != 200:
            st.error("Unable to retrieve research status.")
            return None

        return safe_json(response)

    except requests.exceptions.ConnectionError:
        st.error(
            "Unable to connect to FinSight API. "
            "Please ensure the backend is running."
        )
    except requests.exceptions.Timeout:
        st.error("Status retrieval timed out.")
    except requests.exceptions.RequestException:
        st.error("Status retrieval failed.")

    return None


def render_research():
    st.title("Financial Research")
    st.markdown(
        '<p class="subtitle">Evidence-grounded company research with '
        'human review before final report generation.</p>',
        unsafe_allow_html=True,
    )

    company = st.text_input(
        "Company name",
        value="Adobe Inc.",
    )
    ticker = st.text_input(
        "Ticker symbol",
        value="ADBE",
    ).upper()

    default_question = (
        "Analyze the company's financial performance, financial ratios, "
        "historical trends, risk indicators, revenue forecasts, and "
        "available ESG evidence. Identify important limitations and "
        "provide an evidence-backed research report."
    )

    question = st.text_area(
        "Research question",
        value=default_question,
        height=150,
    )

    if "research_thread_id" not in st.session_state:
        st.session_state["research_thread_id"] = ""

    generate_disabled = bool(
        st.session_state.get("research_submit_in_progress")
    )

    if st.button(
        "Generate Research",
        type="primary",
        disabled=generate_disabled,
        use_container_width=True,
    ):
        if not company.strip() or not question.strip():
            st.warning("Company name and research question are required.")
        else:
            st.session_state["research_submit_in_progress"] = True

            try:
                response = requests.post(
                    f"{API_BASE}/research/run",
                    json={
                        "company": company.strip(),
                        "ticker": ticker.strip(),
                        "research_question": question.strip(),
                    },
                    timeout=30,
                )

                if response.status_code == 200:
                    data = safe_json(response)
                    st.session_state["research_thread_id"] = data.get(
                        "thread_id",
                        "",
                    )
                    st.success("Research workflow started.")
                else:
                    detail = safe_json(response).get(
                        "detail",
                        "The research request could not be started.",
                    )
                    st.error(detail)
            except requests.exceptions.ConnectionError:
                st.error(
                    "Unable to connect to FinSight API. "
                    "Please ensure the backend is running."
                )
            except requests.exceptions.Timeout:
                st.error(
                    "The backend did not accept the request promptly."
                )
            except requests.exceptions.RequestException:
                st.error("The research request failed.")
            finally:
                st.session_state["research_submit_in_progress"] = False

    thread_id = st.session_state["research_thread_id"]

    if thread_id:
        st.divider()
        st.markdown(f"**Thread ID:** `{thread_id}`")

        if st.button("Refresh status", use_container_width=True):
            data = fetch_research_status(thread_id)
            if data:
                st.session_state["research_status"] = data

        data = fetch_research_status(thread_id)

        if data:
            st.session_state["research_status"] = data
            render_progress(data)

            verification = data.get("verification_result")

            if verification:
                st.markdown("### Verification")
                st.write(
                    "Passed"
                    if data.get("verification_passed")
                    else "Failed"
                )

                for check in verification.get("checks", []):
                    label = check.get("check_name", "Check")
                    details = check.get("details", "")
                    passed = check.get("passed", False)
                    severity = check.get("severity", "")

                    if passed:
                        st.success(f"{label}: {details}")
                    else:
                        st.warning(
                            f"{label} ({severity}): {details}"
                        )

            if data.get("human_approval_pending"):
                st.markdown("### Human Approval")

                draft = data.get("draft_report", "")

                if draft:
                    with st.expander("View draft report"):
                        st.markdown(draft)

                approve, reject = st.columns(2)

                if approve.button(
                    "Approve Research",
                    type="primary",
                    use_container_width=True,
                ):
                    try:
                        response = requests.post(
                            f"{API_BASE}/research/approval/{thread_id}",
                            json={"approved": True},
                            timeout=180,
                        )

                        if response.status_code == 200:
                            st.session_state["research_status"] = (
                                safe_json(response)
                            )
                            st.success("Research approved.")
                        else:
                            detail = safe_json(response).get(
                                "detail",
                                "Approval failed.",
                            )
                            st.error(detail)
                    except requests.exceptions.RequestException:
                        st.error("Approval could not be completed.")

                if reject.button(
                    "Reject Research",
                    use_container_width=True,
                ):
                    try:
                        response = requests.post(
                            f"{API_BASE}/research/approval/{thread_id}",
                            json={"approved": False},
                            timeout=30,
                        )

                        if response.status_code == 200:
                            st.session_state["research_status"] = (
                                safe_json(response)
                            )
                            st.warning("Research rejected.")
                        else:
                            detail = safe_json(response).get(
                                "detail",
                                "Rejection failed.",
                            )
                            st.error(detail)
                    except requests.exceptions.RequestException:
                        st.error("Rejection could not be completed.")

            final_report = data.get("final_report", "")

            if data.get("status") == "completed" and final_report:
                st.divider()
                st.markdown("## Final Research Report")
                st.markdown(final_report)
                st.download_button(
                    "Download report (Markdown)",
                    data=final_report,
                    file_name=f"{ticker or 'company'}_research_report.md",
                    mime="text/markdown",
                    use_container_width=True,
                )

            if data.get("status") == "failed":
                st.error(
                    "The research workflow could not complete."
                )


st.markdown(
    '<div class="brand">FinSight Intelligence</div>',
    unsafe_allow_html=True,
)

page = st.sidebar.radio(
    "Navigate",
    ("Financial Research", "Document Q&A"),
)

if page == "Financial Research":
    render_research()
else:
    render_qa()
