import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { Activity, ArrowDownRight, ArrowUpRight, BarChart3, Bot, Building2, CheckCircle2, CircleCheck, Database, Download, FileText, MessageSquareText, RefreshCw, ShieldCheck, Sparkles, XCircle } from 'lucide-react'
import remarkGfm from 'remark-gfm'
import api, { getErrorMessage } from './api'
import { EmptyState, ErrorState, LoadingState, MetricCard, PageSection, SearchForm } from './components'
import { formatCurrency, formatNumber, formatPercent, humanize } from './format'

const TrendLineChart = lazy(() => import('./Chart').then((module) => ({ default: module.TrendLineChart })))
const ReactMarkdown = lazy(() => import('react-markdown'))
const COMPANY_TICKERS = [
  'ADBE', 'ADSK', 'APPN', 'BL', 'BLKB', 'BOX', 'CRM', 'CRWD', 'DBX',
  'DOCU', 'GWRE', 'HUBS', 'HUCK', 'MDB', 'NOW', 'NTNX', 'OKTA', 'OOMA',
  'OTEX', 'PD', 'PEGA', 'QTWO', 'TDC', 'TYL', 'YEXT', 'ZS',
]

function useTickerSearch() {
  const [ticker, setTicker] = useState('')
  const [draft, setDraft] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [data, setData] = useState(null)
  const [searched, setSearched] = useState(false)

  async function submit(event) {
    event?.preventDefault()
    const normalized = draft.trim().toUpperCase()
    if (!normalized) return
    setTicker(normalized)
    setSearched(true)
    setLoading(true)
    setError('')
    setData(null)
    try {
      const [trend, anomalies, forecasts] = await Promise.all([
        api.get(`/quant/trends/${encodeURIComponent(normalized)}`),
        api.get(`/quant/anomalies/${encodeURIComponent(normalized)}`),
        api.get(`/quant/forecast/${encodeURIComponent(normalized)}`),
      ])
      setData({ trend: trend.data, anomalies: anomalies.data, forecasts: forecasts.data })
    } catch (requestError) {
      setError(getErrorMessage(requestError))
    } finally {
      setLoading(false)
    }
  }

  return { ticker, draft, setDraft, loading, error, data, searched, submit }
}

function trendChartRecords(records) {
  return records.map((record) => ({
    ...record,
    period: record.target_period_end || record.period_end || record.fiscal_period || '',
  }))
}

function trendSeries(records) {
  const keys = ['actual_revenue', 'naive_prediction', 'xgboost_prediction', 'holt_prediction']
  return keys.filter((key) => records.some((record) => record[key] !== null && record[key] !== undefined && record[key] !== '' && Number.isFinite(Number(record[key]))))
    .map((key) => ({ key, label: humanize(key) }))
}

function trendValue(value) {
  return formatCurrency(value)
}

function CompanyResults({ data, ticker }) {
  if (!data) return null
  const trend = data.trend || {}
  const anomalies = data.anomalies?.anomalies || []
  const forecasts = trendChartRecords(data.forecasts?.forecasts || [])
  const metrics = [
    { label: 'Average revenue growth', value: formatPercent(trend.average_revenue_growth_pct), detail: 'Reported by the trends dataset', icon: ArrowUpRight, tone: 'orange' },
    { label: 'Growth volatility', value: formatNumber(trend.revenue_growth_volatility, 2), detail: 'Revenue growth volatility', icon: BarChart3, tone: 'purple' },
    { label: 'Growth slope', value: `${formatNumber(trend.revenue_growth_slope_pp_per_quarter, 2)} pp`, detail: 'Per quarter', icon: ArrowUpRight, tone: 'green' },
    { label: 'Detected anomalies', value: formatNumber(data.anomalies?.anomaly_count, 0), detail: 'Flagged in the anomaly dataset', icon: Database, tone: 'blue' },
  ]
  return (
    <div className="results-stack">
      <div className="section-kicker"><span className="status-dot" /> LIVE QUANTITATIVE DATA <span className="ticker-badge">{ticker}</span></div>
      <div className="metric-grid metric-grid-four">{metrics.map((metric) => <MetricCard key={metric.label} {...metric} />)}</div>
      <div className="content-grid">
        <PageSection title="Revenue outlook" description="Historical actuals and forecast records returned by the API." className="chart-panel">
          <div className="chart-legend">{trendSeries(forecasts).map((series, index) => <span key={series.key}><i className={`legend-dot legend-${index}`} />{series.label}</span>)}</div>
          <Suspense fallback={<div className="chart-empty">Loading visualization…</div>}><TrendLineChart data={forecasts} xKey="period" series={trendSeries(forecasts)} valueFormatter={trendValue} /></Suspense>
        </PageSection>
        <PageSection title="Trend indicators" description="Trend metrics from the company trends endpoint.">
          <div className="detail-list">
            {['operating_margin_slope', 'ocf_margin_slope'].map((key) => (
              <div className="detail-row" key={key}><span>{humanize(key)}</span><strong>{formatNumber(trend[key], 3)}</strong></div>
            ))}
            <div className="detail-row"><span>Forecast records</span><strong>{formatNumber(data.forecasts?.forecast_records, 0)}</strong></div>
            <div className="detail-row"><span>Anomaly records</span><strong>{formatNumber(data.anomalies?.anomaly_count, 0)}</strong></div>
          </div>
          <p className="data-footnote">Values are displayed as returned by the connected FinSight API.</p>
        </PageSection>
      </div>
      <PageSection title="Flagged anomalies" description="Records flagged by the anomaly detection dataset.">
        {anomalies.length ? <div className="table-scroll"><table><thead><tr><th>Period</th><th>Revenue</th><th>Revenue growth</th><th>Anomaly score</th><th>Flag</th></tr></thead><tbody>
          {anomalies.map((row, index) => <tr key={`${row.period_end || row.fiscal_period || 'record'}-${index}`}><td>{row.period_end || row.fiscal_period || '—'}</td><td>{formatCurrency(row.revenue_usd)}</td><td>{formatPercent(row.revenue_yoy_growth_pct)}</td><td>{formatNumber(row.anomaly_score, 2)}</td><td><span className="flag-pill">Detected</span></td></tr>)}
        </tbody></table></div> : <EmptyState title="No flagged records" message="The API returned no anomaly records for this company." icon={CircleCheck} />}
      </PageSection>
    </div>
  )
}

export function OverviewPage() {
  const [state, setState] = useState({ loading: true, error: '', health: null, evaluation: null })
  useEffect(() => {
    let active = true
    Promise.all([api.get('/health'), api.get('/quant/forecast/evaluation')])
      .then(([health, evaluation]) => {
        if (active) setState({ loading: false, error: '', health: health.data, evaluation: evaluation.data })
      })
      .catch((error) => {
        if (active) setState({ loading: false, error: getErrorMessage(error), health: null, evaluation: null })
      })
    return () => { active = false }
  }, [])

  const evaluationRows = state.evaluation?.results || []
  const modelKey = evaluationRows.length ? Object.keys(evaluationRows[0]).find((key) => /model|algorithm/i.test(key)) : null
  const scoreKeys = evaluationRows.length ? Object.keys(evaluationRows[0]).filter((key) => /mae|rmse|mape|error|accuracy/i.test(key)) : []
  return (
    <div className="page-content">
      <div className="welcome-strip">
        <div><div className="welcome-eyebrow"><Sparkles size={14} /> YOUR RESEARCH DESK</div><h2>Clarity in every signal.</h2><p>Explore financial performance and source-backed research from one workspace.</p></div>
        <div className="welcome-graphic"><div className="graphic-orbit orbit-one" /><div className="graphic-orbit orbit-two" /><div className="graphic-core"><Activity size={25} /></div><span className="graphic-point point-a" /><span className="graphic-point point-b" /></div>
      </div>
      {state.loading ? <LoadingState label="Connecting to FinSight API" /> : state.error ? <ErrorState message={state.error} onRetry={() => window.location.reload()} /> : (
        <>
          <div className="metric-grid metric-grid-three">
            <MetricCard label="Retrieval service" value={state.health?.retriever_initialized ? 'Ready' : 'Unavailable'} detail="Document search status" icon={FileText} tone="orange" />
            <MetricCard label="Generation service" value={state.health?.generator_initialized ? 'Ready' : 'Unavailable'} detail="AI response status" icon={Bot} tone="purple" />
            <MetricCard label="Forecast models" value={formatNumber(state.evaluation?.models_evaluated, 0)} detail="Evaluation records returned" icon={BarChart3} tone="green" />
          </div>
          <div className="content-grid overview-grid">
            <PageSection title="Forecast model evaluation" description="Metrics returned by the existing forecast evaluation endpoint." action={<span className="live-tag"><span className="status-dot" /> API DATA</span>}>
              {evaluationRows.length && scoreKeys.length ? <div className="table-scroll"><table><thead><tr>{modelKey && <th>{humanize(modelKey)}</th>}{scoreKeys.map((key) => <th key={key}>{humanize(key)}</th>)}</tr></thead><tbody>{evaluationRows.slice(0, 8).map((row, index) => <tr key={`${row[modelKey] || 'model'}-${index}`}>{modelKey && <td className="strong-cell">{String(row[modelKey])}</td>}{scoreKeys.map((key) => <td key={key}>{formatNumber(row[key], 3)}</td>)}</tr>)}</tbody></table></div> : <EmptyState title="Evaluation data unavailable" message="The endpoint did not return model evaluation metrics to display." icon={BarChart3} />}
            </PageSection>
            <PageSection title="Service health" description="Current health response from the FinSight API." className="health-panel">
              <div className="health-main"><div className="health-icon"><CircleCheck size={19} /></div><div><strong>{state.health?.status === 'healthy' ? 'API is responding' : 'API status received'}</strong><p>Connected to the research services</p></div></div>
              <div className="detail-list compact">
                <div className="detail-row"><span>Document retrieval</span><span className={state.health?.retriever_initialized ? 'good-status' : 'muted-status'}>{state.health?.retriever_initialized ? 'Initialized' : 'Not initialized'}</span></div>
                <div className="detail-row"><span>AI generation</span><span className={state.health?.generator_initialized ? 'good-status' : 'muted-status'}>{state.health?.generator_initialized ? 'Initialized' : 'Not initialized'}</span></div>
              </div>
            </PageSection>
          </div>
        </>
      )}
      <div className="disclaimer"><Database size={15} /><span>Dashboard summaries are derived from connected endpoints. No simulated financial figures are shown.</span></div>
    </div>
  )
}

export function CompanyPage() {
  const search = useTickerSearch()
  return (
    <div className="page-content">
      <PageSection title="Company research" description="Look up a ticker to retrieve its available trend, forecast, and anomaly records." className="search-panel">
        <SearchForm value={search.draft} onChange={search.setDraft} onSubmit={search.submit} placeholder="Enter a company ticker (e.g. ADBE)" buttonLabel="Research company" disabled={search.loading} hint="Current dataset tickers are listed below; select one to fill this field." />
        <div className="company-ticker-list">
          <div className="ticker-list-heading"><span>AVAILABLE TICKERS</span><span>Click a ticker to fill the search field</span></div>
          <div className="ticker-marquee">
            <div className="ticker-track">
              {[0, 1].map((copy) => (
                <div className="ticker-group" key={copy} aria-hidden={copy === 1}>
                  {COMPANY_TICKERS.map((ticker, index) => (
                    <button
                      className={`ticker-option ticker-tone-${index % 6}`}
                      key={`${copy}-${ticker}`}
                      onClick={() => search.setDraft(ticker)}
                      tabIndex={copy === 1 ? -1 : undefined}
                      type="button"
                    >
                      {ticker}
                    </button>
                  ))}
                </div>
              ))}
            </div>
          </div>
          <div className="ticker-list-note">Tickers listed in the current quantitative datasets.</div>
        </div>
      </PageSection>
      {search.loading && <LoadingState label={`Loading ${search.ticker} research`} />}
      {search.error && <ErrorState message={search.error} />}
      {!search.loading && !search.error && !search.searched && <EmptyState title="Start with a company ticker" message="Company results load from the existing quantitative API when you submit a ticker." icon={Building2} />}
      {!search.loading && <CompanyResults data={search.data} ticker={search.ticker} />}
    </div>
  )
}

export function QuantitativePage() {
  const search = useTickerSearch()
  const data = search.data
  const records = useMemo(() => trendChartRecords(data?.forecasts?.forecasts || []), [data])
  const series = useMemo(() => trendSeries(records), [records])
  return (
    <div className="page-content">
      <PageSection title="Quantitative analysis" description="Inspect trend signals, anomaly flags, and revenue forecast comparisons returned by the API." className="search-panel">
        <SearchForm value={search.draft} onChange={search.setDraft} onSubmit={search.submit} placeholder="Enter a ticker to analyze" buttonLabel="Run analysis" disabled={search.loading} hint="Forecast charts use the actual and prediction values available in the selected ticker's records." />
      </PageSection>
      {search.loading && <LoadingState label={`Analyzing ${search.ticker}`} />}
      {search.error && <ErrorState message={search.error} />}
      {data && !search.loading && <div className="results-stack">
        <div className="section-kicker"><span className="status-dot" /> QUANTITATIVE SIGNALS <span className="ticker-badge">{search.ticker}</span></div>
        <div className="metric-grid metric-grid-three">
          <MetricCard label="Average revenue growth" value={formatPercent(data.trend?.average_revenue_growth_pct)} detail="Trend endpoint" icon={ArrowUpRight} tone="orange" />
          <MetricCard label="Growth volatility" value={formatNumber(data.trend?.revenue_growth_volatility, 2)} detail="Revenue trend metric" icon={BarChart3} tone="purple" />
          <MetricCard label="Anomaly flags" value={formatNumber(data.anomalies?.anomaly_count, 0)} detail="Returned for this ticker" icon={ArrowDownRight} tone="blue" />
        </div>
        <PageSection title="Revenue forecasting comparison" description="Actual revenue and model predictions by period." className="chart-panel">
          <div className="chart-legend">{series.map((item, index) => <span key={item.key}><i className={`legend-dot legend-${index}`} />{item.label}</span>)}</div>
          <Suspense fallback={<div className="chart-empty">Loading visualization…</div>}><TrendLineChart data={records} xKey="period" series={series} valueFormatter={trendValue} /></Suspense>
        </PageSection>
        <PageSection title="Anomaly records" description="Anomaly records returned for this ticker.">
          {(data.anomalies?.anomalies || []).length ? <div className="table-scroll"><table><thead><tr><th>Fiscal period</th><th>Revenue</th><th>YoY growth</th><th>Score</th></tr></thead><tbody>{data.anomalies.anomalies.map((record, index) => <tr key={`${record.period_end || record.fiscal_period || 'row'}-${index}`}><td>{record.period_end || record.fiscal_period || '—'}</td><td>{formatCurrency(record.revenue_usd)}</td><td>{formatPercent(record.revenue_yoy_growth_pct)}</td><td>{formatNumber(record.anomaly_score, 2)}</td></tr>)}</tbody></table></div> : <EmptyState title="No anomaly records" message="No flagged anomaly records were returned for this ticker." icon={CircleCheck} />}
        </PageSection>
      </div>}
      {!search.searched && <EmptyState title="Choose a ticker to begin" message="Analysis will appear here after the API returns company data." icon={BarChart3} />}
    </div>
  )
}

const RESEARCH_STAGES = [
  ['Company identification', 'company_lookup'],
  ['Research planning', 'planning'],
  ['Financial data retrieval', 'financial_data_tool'],
  ['Financial ratio calculation', 'ratio_calculator'],
  ['Risk and anomaly analysis', 'risk_analysis_tool'],
  ['Revenue forecasting', 'forecasting_tool'],
  ['Document retrieval', 'document_retrieval_tool'],
  ['Evidence verification', 'verification'],
  ['Human approval', 'human_approval'],
  ['Final report generation', 'report_generation'],
]

function ResearchStageStatus({ data, stage, keyName }) {
  const status = data?.status || 'running'
  const tasks = Array.isArray(data?.tasks) ? data.tasks : []
  const trace = Array.isArray(data?.execution_trace) ? data.execution_trace : []

  let state = 'pending'

  if (keyName === 'company_lookup' && data?.ticker) state = 'complete'

  if (keyName === 'planning' && tasks.length) state = 'complete'

  if (keyName === 'verification' && data?.verification_result) state = 'complete'

  if (keyName === 'human_approval') {
    if (data?.human_approval_pending) state = 'active'
    else if (status === 'completed') state = 'complete'
  }

  if (keyName === 'report_generation' && data?.final_report) state = 'complete'

  const matchingTask = tasks.find((task) => task?.tool_name === keyName)

  if (matchingTask?.status === 'completed') state = 'complete'
  if (matchingTask?.status === 'running') state = 'active'
  if (matchingTask?.status === 'skipped' || matchingTask?.status === 'failed') state = 'pending'

  if (trace.some((entry) => entry?.node_name === keyName && entry?.status === 'completed')) {
    state = 'complete'
  }
  if (trace.some((entry) => entry?.node_name === keyName && entry?.status === 'started')) {
    state = 'active'
  }

  if (status === 'running' && stage === 'Research planning' && tasks.length === 0) state = 'active'

  const icon = state === 'complete'
    ? <CheckCircle2 size={15} />
    : state === 'active'
      ? <RefreshCw className="spin" size={15} />
      : <span className="stage-pending-dot" />

  return (
    <div className={`research-stage research-stage-${state}`}>
      <div className="research-stage-icon">{icon}</div>
      <div>
        <strong>{stage}</strong>
        <span>{state === 'complete' ? 'Completed' : state === 'active' ? 'In progress' : 'Pending'}</span>
      </div>
    </div>
  )
}

export function ResearchPage() {
  const [company, setCompany] = useState('Adobe Inc.')
  const [ticker, setTicker] = useState('ADBE')
  const [question, setQuestion] = useState(
    "Analyze the company's financial performance, financial ratios, historical trends, risk indicators, revenue forecasts, and available ESG evidence. Identify important limitations and provide an evidence-backed research report.",
  )
  const [threadId, setThreadId] = useState(() => sessionStorage.getItem('finsight-research-thread') || '')
  const [status, setStatus] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [actionLoading, setActionLoading] = useState(false)

  async function refreshStatus(id = threadId) {
    if (!id) return

    try {
      const response = await api.get(`/research/status/${encodeURIComponent(id)}`)
      setStatus(response.data)
      setError('')
    } catch (requestError) {
      setError(getErrorMessage(requestError))
    }
  }

  useEffect(() => {
    if (!threadId) return

    refreshStatus(threadId)

    const currentStatus = status?.status
    if (currentStatus === 'completed' || currentStatus === 'failed' || currentStatus === 'awaiting_approval') {
      return
    }

    const interval = window.setInterval(() => {
      refreshStatus(threadId)
    }, 3000)

    return () => window.clearInterval(interval)
  }, [threadId])

  async function startResearch(event) {
    event.preventDefault()

    if (!company.trim() || !ticker.trim() || question.trim().length < 10) {
      setError('Enter a company, ticker, and research question.')
      return
    }

    if (loading) return

    setLoading(true)
    setError('')
    setStatus(null)

    try {
      const response = await api.post('/research/run', {
        company: company.trim(),
        ticker: ticker.trim().toUpperCase(),
        research_question: question.trim(),
      }, { timeout: 30000 })

      const id = response.data?.thread_id
      if (!id) throw new Error('The API did not return a research thread ID.')

      sessionStorage.setItem('finsight-research-thread', id)
      setThreadId(id)
      setStatus(response.data)
    } catch (requestError) {
      setError(getErrorMessage(requestError))
    } finally {
      setLoading(false)
    }
  }

  async function submitApproval(approved) {
    if (!threadId || actionLoading) return

    setActionLoading(true)
    setError('')

    try {
      const response = await api.post(
        `/research/approval/${encodeURIComponent(threadId)}`,
        { approved },
        { timeout: 180000 },
      )
      setStatus(response.data)
    } catch (requestError) {
      setError(getErrorMessage(requestError))
    } finally {
      setActionLoading(false)
    }
  }

  function downloadReport() {
    const report = status?.final_report
    if (!report) return

    const blob = new Blob([report], { type: 'text/markdown;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `${ticker.trim().toUpperCase() || 'company'}_research_report.md`
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
  }

  const verification = status?.verification_result
  const verificationChecks = Array.isArray(verification?.checks) ? verification.checks : []

  return (
    <div className="page-content research-page">
      <PageSection
        title="Agentic financial research"
        description="Run the existing LangGraph workflow and review evidence before generating the final report."
        className="search-panel"
      >
        <form className="research-form" onSubmit={startResearch}>
          <div className="research-company-grid">
            <label>
              <span>Company name</span>
              <input value={company} onChange={(event) => setCompany(event.target.value)} placeholder="Adobe Inc." />
            </label>
            <label>
              <span>Ticker symbol</span>
              <input value={ticker} onChange={(event) => setTicker(event.target.value.toUpperCase())} placeholder="ADBE" />
            </label>
          </div>
          <label className="research-question">
            <span>Research question</span>
            <textarea value={question} onChange={(event) => setQuestion(event.target.value)} rows={5} />
          </label>
          <button className="button-primary research-submit" type="submit" disabled={loading}>
            {loading ? <RefreshCw className="spin" size={16} /> : <Sparkles size={16} />}
            {loading ? 'Starting research…' : 'Generate research'}
          </button>
        </form>
      </PageSection>

      {error && <ErrorState message={error} onRetry={threadId ? () => refreshStatus(threadId) : undefined} />}

      {threadId && (
        <PageSection
          title="Research workflow"
          description="Execution progress is derived from LangGraph tasks and trace entries."
          action={<button className="text-button" type="button" onClick={() => refreshStatus(threadId)}><RefreshCw size={13} /> Refresh status</button>}
        >
          <div className="research-thread">
            <span>Thread</span>
            <code>{threadId}</code>
            <span className={`research-status status-${status?.status || 'running'}`}>{status?.status || 'running'}</span>
          </div>
          <div className="research-stage-grid">
            {RESEARCH_STAGES.map(([stage, keyName]) => (
              <ResearchStageStatus key={keyName} data={status} stage={stage} keyName={keyName} />
            ))}
          </div>
        </PageSection>
      )}

      {verification && (
        <PageSection
          title="Evidence verification"
          description={status?.verification_passed ? 'All blocking verification checks passed.' : 'Verification identified blocking issues.'}
        >
          <div className="verification-summary">
            {status?.verification_passed
              ? <span className="verification-pass"><ShieldCheck size={17} /> Verification passed</span>
              : <span className="verification-fail"><XCircle size={17} /> Verification failed</span>}
          </div>
          <div className="verification-checks">
            {verificationChecks.map((check, index) => (
              <div className={`verification-check ${check.passed ? 'passed' : 'failed'}`} key={`${check.check_name}-${index}`}>
                {check.passed ? <CheckCircle2 size={15} /> : <XCircle size={15} />}
                <div>
                  <strong>{humanize(check.check_name)}</strong>
                  <p>{check.details || 'No details returned.'}</p>
                  {check.severity && <span>{check.severity} severity</span>}
                </div>
              </div>
            ))}
          </div>
        </PageSection>
      )}

      {status?.human_approval_pending && (
        <PageSection title="Human approval" description="Review the workflow result before final report generation.">
          {status.draft_report && (
            <div className="research-draft">
              <Suspense fallback={<span>Formatting draft report…</span>}>
                <ReactMarkdown remarkPlugins={[remarkGfm]}>{status.draft_report}</ReactMarkdown>
              </Suspense>
            </div>
          )}
          <div className="approval-actions">
            <button className="button-primary" type="button" disabled={actionLoading} onClick={() => submitApproval(true)}>
              <CheckCircle2 size={16} /> Approve research
            </button>
            <button className="button-secondary" type="button" disabled={actionLoading} onClick={() => submitApproval(false)}>
              <XCircle size={16} /> Reject research
            </button>
          </div>
        </PageSection>
      )}

      {status?.status === 'completed' && status.final_report && (
        <PageSection
          title="Final research report"
          description="Generated only after approval and retained for this thread."
          action={
            <button className="button-secondary" type="button" onClick={downloadReport}>
              <Download size={15} /> Download Markdown
            </button>
          }
        >
          <div className="research-report">
            <Suspense fallback={<span>Formatting final report…</span>}>
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{status.final_report}</ReactMarkdown>
            </Suspense>
          </div>
        </PageSection>
      )}

      {status?.status === 'failed' && (
        <div className="error-box"><XCircle size={18} /><div><strong>Research workflow failed</strong><p>Review the execution status and verification results. No final report was generated.</p></div></div>
      )}
    </div>
  )
}

export function DocumentsPage() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)
  const [searched, setSearched] = useState(false)
  const [error, setError] = useState('')

  async function submit(event) {
    event.preventDefault()
    const text = query.trim()
    if (text.length < 3) {
      setError('Enter at least 3 characters to search the document index.')
      return
    }
    setLoading(true)
    setError('')
    setSearched(true)
    setResults([])
    try {
      const response = await api.post('/retrieve', { query: text, top_k: 5 })
      setResults(Array.isArray(response.data?.results) ? response.data.results : [])
    } catch (requestError) {
      setError(getErrorMessage(requestError))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page-content">
      <div className="document-banner"><div className="banner-icon"><FileText size={22} /></div><div><div className="eyebrow">SOURCE-GROUNDED EXPLORATION</div><h2>Find the evidence behind the signal.</h2><p>Search indexed ESG and financial documents and inspect the source passages with their page references.</p></div></div>
      <PageSection title="Search documents" description="Search the connected document index using a topic, company, or disclosure question." className="search-panel">
        <form className="search-form" onSubmit={submit}>
          <div className="search-input-wrap"><FileText size={17} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="e.g. climate risk disclosures or emissions targets" aria-label="Search documents" /></div>
          <button className="button-primary" type="submit" disabled={loading}>{loading ? 'Searching…' : 'Search evidence'}</button>
          <div className="form-hint">Results are returned by the existing /retrieve endpoint. Minimum query length: 3 characters.</div>
        </form>
      </PageSection>
      {loading && <LoadingState label="Searching indexed documents" />}
      {error && <ErrorState message={error} />}
      {!loading && searched && !error && !results.length && <EmptyState title="No matching passages" message="The API returned no document passages for this search. Try another query." icon={FileText} />}
      {!loading && results.length > 0 && <div className="source-list">{results.map((result, index) => <article className="source-card" key={`${result.document_name || 'source'}-${result.pdf_page_number || index}-${index}`}>
        <div className="source-meta"><span className="source-index">SOURCE {String(index + 1).padStart(2, '0')}</span><span>{result.company || 'Company not specified'}</span>{result.report_year && <span>{result.report_year}</span>}<span className="page-reference">Page {result.pdf_page_number ?? '—'}</span></div>
        <h3>{result.document_name || 'Retrieved document'}</h3>
        <p>{result.chunk_text || result.text || 'The API returned a matching document record without passage text.'}</p>
      </article>)}</div>}
      {!searched && <div className="disclaimer"><FileText size={15} /><span>Document names, organizations, passages, and pages will be shown only when provided by the API.</span></div>}
    </div>
  )
}

function SourceCards({ sources }) {
  if (!sources?.length) return null
  return <div className="answer-sources"><div className="source-heading">SOURCES <span>{sources.length}</span></div>{sources.map((source, index) => <div className="answer-source" key={`${source.document_name || 'source'}-${source.pdf_page_number || index}-${index}`}><FileText size={14} /><div><strong>{source.document_name || 'Source document'}</strong><span>{[source.company, source.report_year, source.pdf_page_number != null ? `Page ${source.pdf_page_number}` : null].filter(Boolean).join(' · ') || 'Reference details not provided'}</span>{source.chunk_text && <p>{source.chunk_text}</p>}</div></div>)}</div>
}

export function AssistantPage() {
  const [messages, setMessages] = useState([])
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const suggestions = ['Summarize revenue trends for a company ticker', 'What are the key ESG risks in the reports?', 'Compare the revenue forecasting models']

  async function ask(question) {
    const text = question.trim()
    if (text.length < 3 || loading) return
    setMessages((existing) => [...existing, { role: 'user', text }])
    setQuery('')
    setLoading(true)
    setError('')
    try {
      const response = await api.post('/ask', { query: text, top_k: 3 })
      const result = response.data || {}
      setMessages((existing) => [...existing, {
        role: 'assistant',
        text: result.answer || 'The API returned no answer text.',
        sources: Array.isArray(result.sources) ? result.sources : [],
        questionType: result.question_type,
        dataSources: result.data_sources,
      }])
    } catch (requestError) {
      setError(getErrorMessage(requestError))
    } finally {
      setLoading(false)
    }
  }

  function submit(event) {
    event.preventDefault()
    ask(query)
  }

  return (
    <div className="assistant-layout">
      <div className="assistant-main">
        <div className="assistant-toolbar"><div className="assistant-agent-icon"><Sparkles size={17} /></div><div><strong>FinSight Research Assistant</strong><span>Grounded answers from your connected research data</span></div><span className="beta-chip">AI</span></div>
        <div className="chat-scroll">
          {!messages.length && <div className="chat-welcome"><div className="chat-orb"><MessageSquareText size={24} /></div><div className="eyebrow">ASK FINSIGHT</div><h2>What would you like to research?</h2><p>Ask about financial trends, ESG disclosures, forecasts, or company risk. Answers come from the connected research API.</p><div className="suggestion-list">{suggestions.map((suggestion) => <button key={suggestion} onClick={() => ask(suggestion)}>{suggestion}<ArrowUpRight size={14} /></button>)}</div></div>}
          {messages.map((message, index) => <article className={`chat-message ${message.role}`} key={`${message.role}-${index}`}>
            <div className={`message-avatar ${message.role === 'assistant' ? 'ai' : ''}`}>{message.role === 'assistant' ? <Sparkles size={15} /> : 'Y'}</div>
            <div className="message-body">
              <div className="message-author">{message.role === 'assistant' ? 'FinSight AI' : 'You'}{message.questionType && <span>{humanize(message.questionType)}</span>}</div>
              {message.role === 'assistant' ? <div className="markdown-answer"><Suspense fallback={<span>Formatting response…</span>}><ReactMarkdown remarkPlugins={[remarkGfm]}>{message.text}</ReactMarkdown></Suspense></div> : <p className="user-text">{message.text}</p>}
              {message.dataSources?.length > 0 && <div className="data-source-note"><Database size={13} /> Data context: {message.dataSources.join(', ')}</div>}
              <SourceCards sources={message.sources} />
            </div>
          </article>)}
          {loading && <div className="chat-message assistant"><div className="message-avatar ai"><Sparkles size={15} /></div><div className="message-body"><div className="message-author">FinSight AI</div><div className="thinking"><span /><span /><span /> Searching research context</div></div></div>}
          {error && <div className="chat-error">{error}</div>}
        </div>
        <form className="chat-composer" onSubmit={submit}>
          <textarea value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Ask a financial or ESG research question…" aria-label="Ask FinSight AI" rows={2} onKeyDown={(event) => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); submit(event) } }} />
          <div className="composer-bottom"><span>Responses are grounded in available API data and source documents.</span><button className="button-primary" type="submit" disabled={loading || query.trim().length < 3}>{loading ? 'Thinking…' : 'Ask FinSight'}<ArrowUpRight size={15} /></button></div>
        </form>
      </div>
      <aside className="assistant-aside">
        <div className="aside-card"><div className="aside-icon"><Bot size={17} /></div><h3>Research-aware AI</h3><p>Questions are sent to FinSight’s existing /ask endpoint. Document answers can include page-level citations.</p></div>
        <div className="aside-card"><div className="aside-icon green"><Database size={17} /></div><h3>Connected context</h3><p>The API classifies questions and returns the relevant answer, quantitative data, and document sources when available.</p></div>
        <div className="aside-note">Always verify critical decisions against the original filings and source documents.</div>
      </aside>
    </div>
  )
}

export function ComparePage() {
  const [draft, setDraft] = useState('')
  const [rows, setRows] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [searched, setSearched] = useState(false)
  async function submit(event) {
    event.preventDefault()
    const tickers = [...new Set(draft.split(/[,\s]+/).map((item) => item.trim().toUpperCase()).filter(Boolean))]
    if (tickers.length < 2) {
      setError('Enter at least two ticker symbols, separated by commas or spaces.')
      return
    }
    if (tickers.length > 6) {
      setError('Compare up to six tickers at a time.')
      return
    }
    setLoading(true)
    setError('')
    setSearched(true)
    try {
      const responses = await Promise.all(tickers.map(async (ticker) => {
        try {
          const response = await api.get(`/quant/trends/${encodeURIComponent(ticker)}`)
          return { ticker, data: response.data, error: '' }
        } catch (requestError) {
          return { ticker, data: null, error: getErrorMessage(requestError) }
        }
      }))
      setRows(responses)
    } catch (requestError) {
      setError(getErrorMessage(requestError))
    } finally {
      setLoading(false)
    }
  }
  const available = rows.filter((row) => row.data)
  const chartData = available.map(({ ticker, data }) => ({ ticker, ...data }))
  const comparisonSeries = [
    { key: 'average_revenue_growth_pct', label: 'Average revenue growth' },
    { key: 'revenue_growth_volatility', label: 'Revenue growth volatility' },
    { key: 'revenue_growth_slope_pp_per_quarter', label: 'Growth slope (pp / quarter)' },
  ].filter((series) => chartData.some((record) => Number.isFinite(Number(record[series.key]))))

  return (
    <div className="page-content">
      <PageSection title="Compare companies" description="Enter two or more tickers to compare the trend metrics available from the FinSight API." className="search-panel">
        <SearchForm value={draft} onChange={setDraft} onSubmit={submit} placeholder="Enter tickers, e.g. ADBE CRM" buttonLabel="Compare" disabled={loading} hint="Use comma- or space-separated ticker symbols. Only companies with returned data are charted." />
      </PageSection>
      {loading && <LoadingState label="Loading company comparisons" />}
      {error && <ErrorState message={error} />}
      {!loading && searched && available.length === 0 && !error && <EmptyState title="No comparison data returned" message="None of the submitted tickers returned trend data from the API." icon={Building2} />}
      {!loading && available.length > 0 && <>
        <div className="section-kicker"><span className="status-dot" /> COMPARISON DATA <span className="ticker-badge">{available.length} COMPANIES</span></div>
        <PageSection title="Trend metric comparison" description="A direct comparison of returned values; units are provided by the respective API fields." className="chart-panel">
          <div className="chart-legend">{comparisonSeries.map((series, index) => <span key={series.key}><i className={`legend-dot legend-${index}`} />{series.label}</span>)}</div>
          <Suspense fallback={<div className="chart-empty">Loading visualization…</div>}><TrendLineChart data={chartData} xKey="ticker" series={comparisonSeries} valueFormatter={(value) => formatNumber(value, 2)} /></Suspense>
        </PageSection>
        <PageSection title="Company metrics" description="Raw company trend metrics returned by the API.">
          <div className="table-scroll"><table><thead><tr><th>Ticker</th><th>Average revenue growth</th><th>Growth volatility</th><th>Revenue growth slope</th><th>Operating margin slope</th><th>OCF margin slope</th></tr></thead><tbody>{available.map(({ ticker, data }) => <tr key={ticker}><td className="strong-cell">{ticker}</td><td>{formatPercent(data.average_revenue_growth_pct)}</td><td>{formatNumber(data.revenue_growth_volatility, 3)}</td><td>{formatNumber(data.revenue_growth_slope_pp_per_quarter, 3)}</td><td>{formatNumber(data.operating_margin_slope, 3)}</td><td>{formatNumber(data.ocf_margin_slope, 3)}</td></tr>)}</tbody></table></div>
          {rows.some((row) => row.error) && <div className="partial-note">No data returned for: {rows.filter((row) => row.error).map((row) => row.ticker).join(', ')}.</div>}
        </PageSection>
      </>}
      {!searched && <EmptyState title="Build a company comparison" message="Provide at least two tickers to load available trend data and compare their financial signals." icon={Building2} />}
    </div>
  )
}
