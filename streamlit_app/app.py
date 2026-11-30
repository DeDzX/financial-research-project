
import requests
import streamlit as st


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

API_BASE = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="FinSight Intelligence",
    page_icon="📊",
    layout="centered",
)


# --------------------------------------------------
# CUSTOM CSS
# --------------------------------------------------

st.markdown(
    """
    <style>
    .stApp {
        background-color: #0B1120;
        color: #E5E7EB;
    }

    .block-container {
        max-width: 850px;
        padding-top: 3rem;
        padding-bottom: 3rem;
    }

    h1, h2, h3 {
        color: #F8FAFC;
    }

    .brand {
        color: #5EEAD4;
        font-size: 14px;
        font-weight: 600;
        letter-spacing: 2px;
        text-transform: uppercase;
    }

    .subtitle {
        color: #94A3B8;
        font-size: 16px;
        line-height: 1.7;
    }

    .answer-box {
        background: #111827;
        border: 1px solid #263247;
        border-radius: 16px;
        padding: 24px;
        margin-top: 20px;
        margin-bottom: 20px;
    }

    .answer-label {
        color: #5EEAD4;
        font-size: 12px;
        font-weight: 600;
        letter-spacing: 1.5px;
        text-transform: uppercase;
        margin-bottom: 12px;
    }

    div[data-testid="stForm"] {
        background: #111827;
        border: 1px solid #263247;
        border-radius: 16px;
        padding: 20px;
    }

    div[data-testid="stTextArea"] textarea {
        background-color: #0B1120;
        color: #F8FAFC;
        border: 1px solid #334155;
        border-radius: 10px;
    }

    div[data-testid="stFormSubmitButton"] button {
        background-color: #5EEAD4;
        color: #0B1120;
        border: none;
        border-radius: 10px;
        font-weight: 600;
        transition: 0.2s ease;
    }

    div[data-testid="stFormSubmitButton"] button:hover {
        background-color: #99F6E4;
        color: #0B1120;
    }

    div[data-testid="stExpander"] {
        background-color: #111827;
        border: 1px solid #263247;
        border-radius: 12px;
    }

    div[data-testid="stButton"] button {
        background-color: #111827;
        color: #CBD5E1;
        border: 1px solid #334155;
        border-radius: 12px;
        min-height: 55px;
        transition: 0.2s ease;
    }

    div[data-testid="stButton"] button:hover {
        border-color: #5EEAD4;
        color: #5EEAD4;
        background-color: #162233;
    }

    hr {
        border-color: #263247;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown(
    '<div class="brand">FinSight Intelligence</div>',
    unsafe_allow_html=True,
)

st.title("ESG Document Intelligence")

st.markdown(
    """
    <p class="subtitle">
    Explore sustainability reports and ESG documents.
    Ask questions and receive evidence-backed answers
    grounded in your document collection.
    </p>
    """,
    unsafe_allow_html=True,
)

st.divider()


# --------------------------------------------------
# SUGGESTED QUESTIONS
# --------------------------------------------------

st.markdown("#### Suggested questions")

suggested_questions = [
    "What were Tongaat Hulett's Scope 1 emissions in 2021?",
    "How many female Board members did Tongaat Hulett have in 2021?",
    "What were Tongaat Hulett's Scope 2 emissions in 2021?",
    "What climate change initiatives did Tongaat Hulett report?",
]


def set_question(question):
    st.session_state["question_input"] = question


row1 = st.columns(2)
row2 = st.columns(2)

for i, column in enumerate(row1):
    with column:
        st.button(
            suggested_questions[i],
            key=f"suggested_question_{i}",
            use_container_width=True,
            on_click=set_question,
            args=(suggested_questions[i],),
        )

for i, column in enumerate(row2):
    with column:
        st.button(
            suggested_questions[i + 2],
            key=f"suggested_question_{i + 2}",
            use_container_width=True,
            on_click=set_question,
            args=(suggested_questions[i + 2],),
        )


# --------------------------------------------------
# QUESTION INPUT
# --------------------------------------------------

with st.form("question_form"):

    question = st.text_area(
        "Ask a question",
        placeholder="Ask about your ESG documents...",
        height=120,
        key="question_input",
    )

    submitted = st.form_submit_button(
        "Ask FinSight",
        use_container_width=True,
    )


# --------------------------------------------------
# QUESTION ANSWERING
# --------------------------------------------------

if submitted:

    if not question.strip():

        st.warning("Please enter a question.")

    else:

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

                    data = response.json()

                    # Answer
                    st.markdown(
                        """
                        <div class="answer-box">
                            <div class="answer-label">
                                AI Research Answer
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    st.markdown(
                        data.get("answer", "No answer returned.")
                    )

                    # Sources
                    sources = data.get("sources", [])

                    if sources:

                        st.divider()

                        st.markdown("### Supporting Evidence")

                        for i, source in enumerate(sources, start=1):

                            document_name = source.get(
                                "document_name",
                                "Unknown document",
                            )

                            company = source.get(
                                "company",
                                "Unknown company",
                            )

                            # API uses pdf_page_number
                            page = source.get(
                                "pdf_page_number",
                                source.get("page", "Unknown"),
                            )

                            report_year = source.get(
                                "report_year",
                                "Unknown",
                            )

                            # API uses chunk_text
                            evidence = source.get(
                                "chunk_text",
                                source.get(
                                    "evidence",
                                    source.get("text", ""),
                                ),
                            )

                            if not evidence:
                                evidence = (
                                    "No evidence text was returned "
                                    "by the API for this source."
                                )

                            with st.expander(
                                f"{i}. {company} · "
                                f"{document_name} · Page {page}"
                            ):

                                st.markdown(
                                    f"""
                                    **Company:** {company}

                                    **Document:** {document_name}

                                    **Report year:** {report_year}

                                    **PDF page:** {page}
                                    """
                                )

                                st.markdown("**Evidence excerpt**")

                                st.markdown(evidence)

                    else:

                        st.warning(
                            "The API returned an answer but no source "
                            "objects. The answer may not be verifiable."
                        )

                elif response.status_code == 503:

                    try:
                        error_detail = response.json().get(
                            "detail",
                            "The AI generation service is temporarily unavailable.",
                        )
                    except ValueError:
                        error_detail = (
                            "The AI generation service is temporarily unavailable."
                        )

                    st.warning(error_detail)

                else:

                    st.error(
                        f"API error ({response.status_code}): "
                        f"{response.text[:1000]}"
                    )

            except requests.exceptions.ConnectionError:

                st.error(
                    "Unable to connect to FinSight API. "
                    "Please ensure the API server is running."
                )

            except requests.exceptions.Timeout:

                st.error(
                    "The request timed out. Please try again."
                )

            except requests.exceptions.RequestException as e:

                st.error(f"Request failed: {e}")


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.markdown(
    """
    <div style="text-align:center; color:#64748B; font-size:12px;">
        FinSight Intelligence · ESG Document Intelligence
        <br>
        Grounded research powered by retrieval and AI
    </div>
    """,
    unsafe_allow_html=True,
)
