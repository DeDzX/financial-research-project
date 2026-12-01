
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.api.quantitative import router as quant_router
from src.retrieval.reranked_hybrid import RerankedHybridRetriever
from src.generation.generator import OpenRouterGenerator
from src.generation.prompt import build_prompt

load_dotenv()

retriever = None
generator = None


# ============================================================
# QUESTION ROUTER
# ============================================================

def classify_question(query: str):
    q = query.lower().strip()

    # --------------------------------------------------------
    # 1. Greetings and conversational questions
    # --------------------------------------------------------
    greetings = [
        "hi", "hello", "hey", "good morning",
        "good afternoon", "good evening",
        "how are you", "thank you", "thanks",
        "bye", "goodbye"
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
    # 2. Document / report research questions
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
        "revenue",
        "operating margin",
        "gross margin",
        "profit",
        "loss",
        "board members",
        "employees",
        "female",
        "percentage",
        "how much",
        "how many",
        "what was",
        "what were",
        "which company",
        "compare",
        "comparison",
        "according to the document",
        "disclosure",
        "disclosures",
        "financial performance",
        "financial results",
        "risk score",
        "risk prediction",
    ]

    if any(keyword in q for keyword in document_keywords):
        return "document"

    # --------------------------------------------------------
    # 3. FinSight-related conceptual questions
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
        "ai",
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
    ]

    if any(keyword in q for keyword in finsight_keywords):
        return "general"

    # --------------------------------------------------------
    # 4. Default: redirect unrelated questions
    # --------------------------------------------------------
    return "off_topic"


# ============================================================
# PROMPTS FOR NON-DOCUMENT QUESTIONS
# ============================================================

def build_general_prompt(query: str):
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

RULES:
- Be helpful, natural, professional and conversational.
- Do not invent facts about FinSight's actual capabilities or implementation.
- If the user asks about AI or technical concepts, explain them clearly.
- Do not retrieve or cite company documents for general conceptual questions.
- Keep the answer concise unless more detail is requested.

QUESTION:
{query}

ANSWER:
"""


def build_conversation_prompt(query: str):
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
    description="ESG Document Intelligence, Grounded Question Answering and Quantitative Analysis",
    lifespan=lifespan,
)

# Register quantitative endpoints
app.include_router(quant_router)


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
            detail="Retriever is not initialized."
        )

    try:
        results = retriever.search(
            request.query,
            top_k=request.top_k
        )

        return {
            "query": request.query,
            "results": results,
        }

    except Exception as e:
        print(f"Retrieval error: {e}")

        raise HTTPException(
            status_code=500,
            detail="Retrieval failed."
        )


# ============================================================
# ASK ENDPOINT
# ============================================================

@app.post("/ask")
def ask(request: AskRequest):

    if retriever is None or generator is None:
        raise HTTPException(
            status_code=503,
            detail="API services are not initialized."
        )

    try:

        # ----------------------------------------------------
        # Classify the user's question before retrieval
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
        # 2. FinSight-related general questions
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
        # 4. Document-related questions
        # ----------------------------------------------------
        retrieved_chunks = retriever.search(
            request.query,
            top_k=request.top_k
        )

        retrieved_chunks = retrieved_chunks[:3]

        prompt = build_prompt(
            request.query,
            retrieved_chunks
        )

        answer = generator.generate(prompt)

        # ----------------------------------------------------
        # Format evidence sources
        # ----------------------------------------------------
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

    except Exception as e:

        print(f"Generation error: {e}")

        raise HTTPException(
            status_code=502,
            detail="Unable to generate an answer at this time."
        )
