# FinSight AI frontend

React, Vite, Tailwind CSS, and React Router frontend for the FinSight financial research and risk intelligence API.

## Run locally

```powershell
npm install
npm run dev
```

During local development, Vite proxies the existing API paths to `http://localhost:8000`, avoiding a browser CORS dependency. Set `VITE_API_BASE_URL` in a local `.env` file to point the proxy at a different backend, or configure it to the deployed FastAPI origin when serving the frontend separately. The frontend uses the existing `/health`, `/ask`, `/retrieve`, and `/quant/*` routes; it does not add or modify backend endpoints. Do not put credentials or API keys in frontend environment variables.

## Available views

- Overview: API service health and forecast evaluation records
- Company research: per-ticker trends, anomaly records, and forecasts
- Quantitative analysis: forecast comparisons and anomaly records
- Document intelligence: document retrieval with source page references
- AI research assistant: Markdown answers and citations from `/ask`
- Comparative analysis: side-by-side company trend metrics

Financial values are rendered only from API responses. If an endpoint is unavailable or has no records, the interface shows an error or empty state instead of sample figures.
