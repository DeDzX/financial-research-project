
import json
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.api.quantitative import (
    router as quant_router,
    get_quantitative_context,
    is_quantitative_question,
    is_general_anomaly_question,
    resolve_ticker,
)
from src.api.research import router as research_router

from src.retrieval.reranked_hybrid import RerankedHybridRetriever
from src.generation.generator import OpenRouterGenerator
from src.generation.prompt import build_prompt


load_dotenv()

retriever = None
generator = None


# ============================================================
# QUESTION ROUTER
# ============================================================

def classify_question(query: str) -> str:
    """
    Classify a question into one of the supported FinSight routes.

    Routes:
    - conversation
    - general
    - quantitative
    - document
    - mixed
    - off_topic
    """

    q = query.lower().strip()

    # --------------------------------------------------------
    # 1. Greetings and conversational questions
    # --------------------------------------------------------

    greetings = [
        "hi",
        "hello",
        "hey",
        "good morning",
        "good afternoon",
        "good evening",
        "how are you",
        "thank you",
        "thanks",
        "bye",
        "goodbye",
    ]

    conversational_phrases = [
        "tell me about yourself",
        "who are you",
        "what can you do",
        "introduce yourself",
        "what is finsight",
        "what do you do",
        "your capabilities",
    ]

    if (
        q in greetings
        or any(phrase in q for phrase in conversational_phrases)
    ):
        return "conversation"

    # --------------------------------------------------------
    # 2. General capability and conceptual questions
    # --------------------------------------------------------

    capability_phrases = [
        "how can you help",
        "how do you help",
        "how can finsight help",
        "how does finsight help",
        "what can you help",
        "what can finsight",
        "what capabilities",
        "what features do you",
        "what analysis can you",
        "what types of analysis",
        "what kind of analysis",
        "what methods do you use",
        "what models do you support",
        "which models do you support",
        "how does anomaly detection work",
        "how does financial risk prediction work",
        "how does revenue forecasting work",
        "how does document intelligence work",
        "how does rag work",
        "explain financial risk analysis",
        "explain risk analysis",
        "explain anomaly detection",
        "explain revenue forecasting",
        "what is financial risk analysis",
        "what is anomaly detection",
        "what is revenue forecasting",
        "what is isolation forest",
        "how does isolation forest work",
    ]

    # Avoid overriding a clearly company-specific question.
    try:
        company_ticker = resolve_ticker(query)
    except Exception as exc:
        print(f"Ticker resolution error during classification: {exc}")
        company_ticker = None

    if (
        company_ticker is None
        and any(phrase in q for phrase in capability_phrases)
    ):
        return "general"

    # --------------------------------------------------------
    # 3. General anomaly dataset questions
    # --------------------------------------------------------

    # These ask for results across the complete anomaly dataset.
    # They do not require a company ticker.
    if (
        company_ticker is None
        and is_general_anomaly_question(query)
    ):
        return "quantitative"

    # --------------------------------------------------------
    # 4. Identify quantitative intent
    # --------------------------------------------------------

    quantitative_intent = is_quantitative_question(query)

    company_metrics = [
        "revenue",
        "margin",
        "cash flow",
        "growth",
        "financial performance",
        "financial metrics",
        "operating income",
        "forecast",
        "prediction",
        "anomaly",
        "anomalies",
    ]

    company_quantitative_question = (
        company_ticker is not None
        and any(metric in q for metric in company_metrics)
    )

    # --------------------------------------------------------
    # 5. Explicit document / report intent
    # --------------------------------------------------------

    document_keywords = [
        "according to",
        "in the report",
        "in this report",
        "in their report",
        "in the document",
        "in the esg report",
        "in the sustainability report",
        "annual report",
        "sustainability report",
        "esg report",
        "financial report",
        "reported",
        "reporting year",
        "fiscal year",
        "scope 1",
        "scope 2",
        "scope 3",
        "greenhouse gas",
        "carbon emissions",
        "carbon emission",
        "emissions",
        "board members",
        "employees",
        "female",
        "percentage",
        "disclosure",
        "disclosures",
        "according to the document",
        "document evidence",
    ]

    explicit_document_intent = any(
        keyword in q
        for keyword in document_keywords
    )

    # --------------------------------------------------------
    # 6. Mixed quantitative + document questions
    # --------------------------------------------------------

    if (
        (quantitative_intent or company_quantitative_question)
        and explicit_document_intent
    ):
        return "mixed"

    # --------------------------------------------------------
    # 7. Quantitative questions
    # --------------------------------------------------------

    if quantitative_intent or company_quantitative_question:
        return "quantitative"

    # --------------------------------------------------------
    # 8. Document / report research questions
    # --------------------------------------------------------

    remaining_document_keywords = [
        "revenue",
        "operating margin",
        "gross margin",
        "profit",
        "loss",
        "how much",
        "how many",
        "what was",
        "what were",
        "which company",
        "compare",
        "comparison",
        "financial performance",
        "financial results",
        "risk score",
        "risk prediction",
    ]

    if (
        explicit_document_intent
        or any(
            keyword in q
            for keyword in remaining_document_keywords
        )
    ):
        return "document"

    # --------------------------------------------------------
    # 9. FinSight-related conceptual questions
    # --------------------------------------------------------

    finsight_keywords = [
        "rag",
        "retrieval",
        "retriever",
        "reranker",
        "reranking",
        "embedding",
        "embeddings",
        "vector database",
        "qdrant",
        "bm25",
        "api",
        "fastapi",
        "openrouter",
        "llm",
        "language model",
        "machine learning",
        "artificial intelligence",
        " ai ",
        "financial risk",
        "risk analysis",
        "risk intelligence",
        "esg",
        "sustainability",
        "document intelligence",
        "hybrid search",
        "semantic search",
        "chunking",
        "prompt",
        "grounded",
        "hallucination",
        "cross encoder",
        "cross-encoder",
        "quantitative analysis",
        "financial research",
        "isolation forest",
    ]

    if any(keyword in f" {q} " for keyword in finsight_keywords):
        return "general"

    return "off_topic"


# ============================================================
# PROMPTS FOR NON-DOCUMENT QUESTIONS
# ============================================================

def build_general_prompt(query: str) -> str:

    return f"""
You are FinSight Intelligence, an intelligent financial and ESG research assistant.

You help users with:
- Financial research and analysis
- ESG and sustainability analysis
- Financial risk analysis
- AI-powered document intelligence
- RAG, retrieval, embeddings, reranking and vector databases
- Machine learning and quantitative analysis
- Explaining the technology and capabilities behind FinSight

Answer the user's question using your general knowledge when appropriate.

When asked how FinSight can help with financial risk analysis, explain the
implemented capabilities accurately:
- Machine-learning-based prediction of potential operating-margin deterioration.
- Financial trend analysis using revenue growth, growth volatility and
  operating / operating-cash-flow margin trends.
- Anomaly detection using company-relative historical baselines and
  Isolation Forest to flag unusual financial observations.
- Revenue forecasting with Naive Baseline, XGBoost and Holt Exponential
  Smoothing, including comparative model evaluation.
- Financial and ESG document question answering using retrieval,
  reranking and document-page evidence.

Do not imply that the platform currently calculates VaR, CVaR, credit scores,
fraud determinations or other capabilities unless they are implemented
and supplied by the application.

RULES:
- Be helpful, natural, professional and conversational.
- Do not invent facts about FinSight's actual capabilities or implementation.
- General capability and conceptual questions do not require a company ticker.
- If the user asks about AI or technical concepts, explain them clearly.
- Do not retrieve or cite company documents for general conceptual questions.
- Keep the answer concise unless more detail is requested.

QUESTION:
{query}

ANSWER:
"""


def build_conversation_prompt(query: str) -> str:

    return f"""
You are FinSight Intelligence, an intelligent financial and ESG research assistant.

FinSight is designed to assist with financial research, ESG reporting,
document intelligence, financial risk analysis and evidence-based research.

If the user asks who you are or what you can do, introduce FinSight
naturally and explain its relevant capabilities.

RULES:
- Respond naturally and conversationally.
- Be concise.
- Do not retrieve company documents.
- Do not provide document citations or evidence.
- Do not claim capabilities that are not established.

QUESTION:
{query}

ANSWER:
"""


# ============================================================
# INTEGRATED QUANTITATIVE + DOCUMENT PROMPT
# ============================================================

def build_integrated_prompt(
    query: str,
    quantitative_data,
    document_chunks: list,
) -> str:

    quantitative_json = json.dumps(
        quantitative_data,
        indent=2,
        default=str,
    )

    document_evidence = []

    for chunk in document_chunks:

        document_evidence.append({
            "document_name": chunk.get("document_name"),
            "company": chunk.get("company"),
            "report_year": chunk.get("report_year"),
            "pdf_page_number": chunk.get("pdf_page_number"),
            "evidence": chunk.get("chunk_text"),
        })

    document_json = json.dumps(
        document_evidence,
        indent=2,
        default=str,
    )

    return f"""
You are FinSight Intelligence, an evidence-based financial research assistant.

Answer the user's question using the structured quantitative data
and document evidence supplied below.

USER QUESTION:
{query}


QUANTITATIVE DATA:
{quantitative_json}


DOCUMENT EVIDENCE:
{document_json}


IMPORTANT RULES:

1. Use only the supplied quantitative data and document evidence
   for company-specific factual claims.

2. Do not invent missing financial values, dates, forecasts,
   anomalies, or company information.

3. If a data field is missing or null, state that it is unavailable.

4. Clearly distinguish:
   - Historical actual financial values
   - Trend metrics
   - Detected anomalies
   - Model-generated forecasts and predictions

5. Forecast predictions are estimates, not guaranteed future results.

6. Do not describe a financial metric as an anomaly unless the
   supplied anomaly data supports that conclusion.

7. When discussing forecasts, identify the forecasting model
   associated with each prediction.

8. When discussing document evidence, mention the document name
   and PDF page number whenever available.

9. Do not claim that a document supports something unless the
   supplied document evidence actually contains that information.

10. If quantitative data is available but document evidence is
    unavailable, answer using the quantitative data and clearly
    state that no supporting document evidence was retrieved.

11. If document evidence is available but quantitative data is
    unavailable, answer using the document evidence.

12. If neither source supports the requested answer, clearly
    explain that the available data is insufficient.

13. Explain important metrics in simple language where useful.

14. Keep the response structured, clear and professional.

15. Overall forecast evaluation metrics are dataset-wide results.
    Never describe them as company-specific forecast performance.

16. General anomaly analysis describes the complete dataset.
    Clearly distinguish total observations, flagged anomalies,
    normal observations and anomaly percentages.

17. Company-wise anomaly counts must be based on the supplied
    companies_with_anomalies data.

18. Do not assume every company has anomalies.

19. An anomaly is an unusual historical observation flagged by
    the implemented detection system. It is not automatically
    evidence of fraud, financial distress or misconduct.

ANSWER:
"""


# ============================================================
# API INITIALIZATION
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    global retriever, generator

    print("Initializing retriever...")
    retriever = RerankedHybridRetriever(candidate_k=20)

    print("Initializing generator...")
    generator = OpenRouterGenerator()

    print("FinSight API initialized.")

    yield

    print("FinSight API shutting down.")


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="FinSight Intelligence API",
    description=(
        "ESG Document Intelligence, Grounded Question Answering "
        "and Quantitative Analysis"
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register existing quantitative endpoints.
app.include_router(quant_router)
app.include_router(research_router)


# ============================================================
# REQUEST MODELS
# ============================================================

class RetrievalRequest(BaseModel):

    query: str = Field(min_length=3)
    top_k: int = Field(default=3, ge=1, le=10)


class AskRequest(BaseModel):

    query: str = Field(min_length=3)
    top_k: int = Field(default=3, ge=1, le=10)


# ============================================================
# BASIC ENDPOINTS
# ============================================================

@app.get("/")
def root():

    return {
        "message": "FinSight Intelligence API is running."
    }


@app.get("/health")
def health():

    return {
        "status": "healthy",
        "retriever_initialized": retriever is not None,
        "generator_initialized": generator is not None,
    }


# ============================================================
# RETRIEVAL ENDPOINT
# ============================================================

@app.post("/retrieve")
def retrieve(request: RetrievalRequest):

    if retriever is None:
        raise HTTPException(
            status_code=503,
            detail="Retriever is not initialized.",
        )

    try:

        results = retriever.search(
            request.query,
            top_k=request.top_k,
        )

        return {
            "query": request.query,
            "results": results,
        }

    except Exception as exc:

        print(f"Retrieval error: {exc}")

        raise HTTPException(
            status_code=500,
            detail="Retrieval failed.",
        )


# ============================================================
# ASK ENDPOINT
# ============================================================

@app.post("/ask")
def ask(request: AskRequest):

    if retriever is None or generator is None:

        raise HTTPException(
            status_code=503,
            detail="API services are not initialized.",
        )

    try:

        # ----------------------------------------------------
        # Classify the question
        # ----------------------------------------------------

        question_type = classify_question(request.query)

        print(f"Question type: {question_type}")

        # ----------------------------------------------------
        # 1. Conversational questions
        # ----------------------------------------------------

        if question_type == "conversation":

            prompt = build_conversation_prompt(
                request.query
            )

            answer = generator.generate(prompt)

            return {
                "question": request.query,
                "answer": answer,
                "sources": [],
                "question_type": question_type,
            }

        # ----------------------------------------------------
        # 2. General FinSight questions
        # ----------------------------------------------------

        if question_type == "general":

            prompt = build_general_prompt(
                request.query
            )

            answer = generator.generate(prompt)

            return {
                "question": request.query,
                "answer": answer,
                "sources": [],
                "question_type": question_type,
            }

        # ----------------------------------------------------
        # 3. Unrelated questions
        # ----------------------------------------------------

        if question_type == "off_topic":

            answer = (
                "I'm FinSight Intelligence, focused on financial "
                "research, ESG analysis, financial risk intelligence "
                "and AI-powered document research. I can help you "
                "explore financial data, analyze company reports, "
                "understand ESG disclosures or explain the AI "
                "technology behind this platform. "
                "Try asking me something related to these topics."
            )

            return {
                "question": request.query,
                "answer": answer,
                "sources": [],
                "question_type": question_type,
            }

        # ----------------------------------------------------
        # 4. Quantitative questions
        # ----------------------------------------------------

        if question_type == "quantitative":

            quantitative_data = get_quantitative_context(
                request.query
            )

            if (
                quantitative_data is None
                or quantitative_data.get("error")
            ):

                error_message = (
                    quantitative_data.get("error")
                    if quantitative_data
                    else "No matching quantitative data was found."
                )

                return {
                    "question": request.query,
                    "answer": (
                        f"I could not retrieve the requested "
                        f"quantitative analysis. {error_message}"
                    ),
                    "sources": [],
                    "quantitative_data": quantitative_data,
                    "question_type": question_type,
                }

            prompt = build_integrated_prompt(
                request.query,
                quantitative_data,
                [],
            )

            answer = generator.generate(prompt)

            return {
                "question": request.query,
                "answer": answer,
                "sources": [],
                "quantitative_data": quantitative_data,
                "data_sources": [
                    "trends.csv",
                    "anomalies.csv",
                    "forecast_predictions.csv",
                    "forecast_evaluation.csv",
                ],
                "question_type": question_type,
            }

        # ----------------------------------------------------
        # 5. Document questions
        # ----------------------------------------------------

        if question_type == "document":

            retrieved_chunks = retriever.search(
                request.query,
                top_k=request.top_k,
            )

            retrieved_chunks = retrieved_chunks[:3]

            prompt = build_prompt(
                request.query,
                retrieved_chunks,
            )

            answer = generator.generate(prompt)

            sources = []

            for chunk in retrieved_chunks:

                sources.append({
                    "document_name": chunk.get("document_name"),
                    "company": chunk.get("company"),
                    "report_year": chunk.get("report_year"),
                    "pdf_page_number": chunk.get("pdf_page_number"),
                    "chunk_text": chunk.get("chunk_text"),
                })

            return {
                "question": request.query,
                "answer": answer,
                "sources": sources,
                "question_type": question_type,
            }

        # ----------------------------------------------------
        # 6. Mixed quantitative + document questions
        # ----------------------------------------------------

        if question_type == "mixed":

            quantitative_data = get_quantitative_context(
                request.query
            )

            # If the query has no matching quantitative context,
            # continue with document retrieval instead of passing
            # an error object as if it were valid financial data.
            if (
                quantitative_data is not None
                and quantitative_data.get("error")
            ):
                quantitative_data = None

            retrieved_chunks = retriever.search(
                request.query,
                top_k=request.top_k,
            )

            retrieved_chunks = retrieved_chunks[:3]

            prompt = build_integrated_prompt(
                request.query,
                quantitative_data,
                retrieved_chunks,
            )

            answer = generator.generate(prompt)

            sources = []

            for chunk in retrieved_chunks:

                sources.append({
                    "document_name": chunk.get("document_name"),
                    "company": chunk.get("company"),
                    "report_year": chunk.get("report_year"),
                    "pdf_page_number": chunk.get("pdf_page_number"),
                    "chunk_text": chunk.get("chunk_text"),
                })

            return {
                "question": request.query,
                "answer": answer,
                "sources": sources,
                "quantitative_data": quantitative_data,
                "data_sources": (
                    [
                        "trends.csv",
                        "anomalies.csv",
                        "forecast_predictions.csv",
                        "forecast_evaluation.csv",
                    ]
                    if quantitative_data is not None
                    else []
                ),
                "question_type": question_type,
            }

        # ----------------------------------------------------
        # 7. Fallback
        # ----------------------------------------------------

        return {
            "question": request.query,
            "answer": (
                "I could not determine how to process this question. "
                "Please try rephrasing it."
            ),
            "sources": [],
            "question_type": question_type,
        }

    except HTTPException:
        raise

    except Exception as exc:

        print(f"Generation error: {exc}")

        raise HTTPException(
            status_code=502,
            detail="Unable to generate an answer at this time.",
        )
