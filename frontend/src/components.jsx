import { AlertCircle, ArrowUpRight, LoaderCircle, Search } from 'lucide-react'

export function PageSection({ title, description, action, children, className = '' }) {
  return (
    <section className={`panel ${className}`}>
      {(title || action) && <div className="panel-heading">
        <div>{title && <h2>{title}</h2>}{description && <p>{description}</p>}</div>
        {action}
      </div>}
      {children}
    </section>
  )
}

export function MetricCard({ label, value, detail, icon: Icon, tone = 'orange' }) {
  return (
    <article className="metric-card">
      <div className="metric-top"><span>{label}</span><div className={`metric-icon ${tone}`}>{Icon && <Icon size={17} />}</div></div>
      <div className="metric-value">{value}</div>
      {detail && <div className="metric-detail">{detail}</div>}
    </article>
  )
}

export function LoadingState({ label = 'Loading data' }) {
  return <div className="state-box"><LoaderCircle className="spin" size={20} /><span>{label}…</span></div>
}

export function ErrorState({ message, onRetry }) {
  return <div className="error-box"><AlertCircle size={18} /><div><strong>Unable to load this data</strong><p>{message}</p>{onRetry && <button className="text-button" onClick={onRetry}>Try again <ArrowUpRight size={14} /></button>}</div></div>
}

export function EmptyState({ title, message, icon: Icon = Search }) {
  return <div className="empty-state"><div className="empty-icon"><Icon size={20} /></div><strong>{title}</strong><p>{message}</p></div>
}

export function SearchForm({ value, onChange, onSubmit, placeholder, buttonLabel = 'Explore', disabled = false, hint }) {
  return (
    <form className="search-form" onSubmit={onSubmit}>
      <div className="search-input-wrap"><Search size={17} /><input value={value} onChange={(event) => onChange(event.target.value)} placeholder={placeholder} aria-label={placeholder} /></div>
      <button className="button-primary" type="submit" disabled={disabled}>{disabled ? <LoaderCircle className="spin" size={16} /> : null}{buttonLabel}</button>
      {hint && <div className="form-hint">{hint}</div>}
    </form>
  )
}

