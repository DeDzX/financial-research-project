# FinSight Intelligence

FinSight Intelligence is an evidence-grounded financial research and ESG
document intelligence platform built with React, Python, FastAPI, LangGraph,
OpenRouter, Pandas, and local Qdrant storage.

## Architecture

- **Primary React UI:** `frontend/src/`
- **Optional Streamlit UI:** `streamlit_app/app.py`
- **FastAPI application:** `src/api/app.py`
- **Document Q&A:** existing `/retrieve` and `/ask` endpoints
- **Quantitative API:** `src/api/quantitative.py`
- **Agentic research:** `src/agents/research/`
- **LangGraph graph:** `src/agents/research/graph.py`
- **Research HTTP API:** `src/api/research.py`
- **Financial tools:** `src/agents/research/tools.py`
- **Document retrieval:** `src/retrieval/`
- **Local vector database:** `data/vector_db/qdrant`

The runtime path is:

`React -> FastAPI -> LangGraph -> Research tools -> CSV data / Qdrant / OpenRouter`

## Agentic workflow

The LangGraph workflow plans and executes:

1. Company identification
2. Financial data retrieval
3. Ratio calculation
4. Risk analysis
5. Revenue forecasting
6. Document retrieval
7. Comparison
8. Evidence collection
9. Verification
10. Human approval
11. Report generation

Missing anomaly coverage is reported as a warning and does not represent
zero anomalies. Verification still fails on genuine required-task or tool
execution failures.

Forecast entries in `forecast_predictions.csv` are historical test-set
predictions with actual revenue values. They are not genuine future forecasts.
MAE and RMSE results remain sourced from `forecast_evaluation.csv`.

## Environment variables

Create or update `.env` in the project root:

```text
OPENROUTER_API_KEY=your_key
FINSIGHT_API_BASE=http://127.0.0.1:8000
```

`OPENROUTER_API_KEY` is required for planner and report generation.
OpenRouter is the configured LLM provider. Do not commit API keys.

## Start the backend

From the project root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn src.api.app:app --reload
```

The API is available at `http://127.0.0.1:8000`.

## Start the React UI

From the project root:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

The React development server uses `http://localhost:5173` and proxies API
calls to `http://localhost:8000`. Set `VITE_API_BASE_URL` in
`frontend/.env.local` when a separate deployed backend URL is required.

## Start the optional Streamlit UI

In another terminal:

```powershell
.\.venv\Scripts\python.exe -m streamlit run streamlit_app/app.py
```

Use **Financial Research** for LangGraph research or **Document Q&A** for
the existing ESG document question-answering interface.

## Research API

### Start research

```http
POST /research/run
Content-Type: application/json

{
  "company": "Adobe",
  "ticker": "ADBE",
  "research_question": "Analyze Adobe's financial performance, risks, revenue trends, forecasts, and available ESG evidence."
}
```

The response contains a unique `thread_id` and current workflow status.

### Get status

```http
GET /research/status/{thread_id}
```

### Approve or reject

```http
POST /research/approval/{thread_id}
Content-Type: application/json

{
  "approved": true
}
```

Approval resumes the existing LangGraph checkpoint. Rejection follows the
existing graph rejection behavior.

### Retrieve final report

```http
GET /research/report/{thread_id}
```

If the report is not completed, the endpoint returns HTTP 202 with status
and human-approval information.

## Run workflows in the notebook

Open `notebook/05_agentic_research_workflow.ipynb`, select the project `.venv`,
and run the cells in order. Restart project kernels before live Qdrant testing
if local-storage locking is reported. Do not delete or recreate Qdrant data.

## Tests

Run the existing unit-test suite:

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_research_workflow -v
```

Tests mock external LLM/document calls where appropriate and do not modify
financial datasets or Qdrant collections.

## Limitations

- LangGraph planning and final report generation require an active OpenRouter key.
- A genuinely future forecast dataset is not currently available; current
  forecast entries are historical test-set predictions.
- Adobe anomaly coverage is unavailable in the current anomaly dataset.
- A single process should own a local Qdrant client. Use the shared
  `src/vector_db/local_client.py` lifecycle rather than opening a second
  direct local-storage client.
