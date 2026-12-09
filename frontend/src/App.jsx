import { useState } from 'react'
import { BrowserRouter, NavLink, Route, Routes, useLocation } from 'react-router-dom'
import {
  Activity,
  BarChart3,
  Building2,
  ChevronRight,
  FileSearch2,
  LayoutDashboard,
  Menu,
  MessageSquareText,
  Scale,
  X,
  FlaskConical,
} from 'lucide-react'
import { AssistantPage, ComparePage, CompanyPage, DocumentsPage, OverviewPage, QuantitativePage, ResearchPage } from './pages'
import './App.css'

const navigation = [
  { label: 'Overview', path: '/', icon: LayoutDashboard },
  { label: 'Company research', path: '/company', icon: Building2 },
  { label: 'Quantitative analysis', path: '/quantitative', icon: BarChart3 },
  { label: 'Document intelligence', path: '/documents', icon: FileSearch2 },
  { label: 'Agentic research', path: '/research', icon: FlaskConical },
  { label: 'AI research assistant', path: '/assistant', icon: MessageSquareText },
  { label: 'Comparative analysis', path: '/compare', icon: Scale },
]

function Sidebar({ open, onClose }) {
  return (
    <>
      {open && <button className="sidebar-backdrop" aria-label="Close navigation" onClick={onClose} />}
      <aside className={`sidebar ${open ? 'sidebar-open' : ''}`}>
        <div className="brand">
          <div className="brand-mark"><Activity size={19} strokeWidth={2.2} /></div>
          <div>
            <div className="brand-name">FinSight<span>AI</span></div>
            <div className="brand-caption">RESEARCH INTELLIGENCE</div>
          </div>
          <button className="icon-button sidebar-close" aria-label="Close navigation" onClick={onClose}><X size={18} /></button>
        </div>
        <div className="nav-label">WORKSPACE</div>
        <nav className="nav-list" aria-label="Main navigation">
          {navigation.map(({ label, path, icon: Icon }) => (
            <NavLink key={path} to={path} end={path === '/'} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`} onClick={onClose}>
              <Icon size={17} strokeWidth={1.8} />
              <span>{label}</span>
              {path === '/' && <ChevronRight className="nav-chevron" size={14} />}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-note">
            <div className="note-icon"><Activity size={16} /></div>
            <div><strong>Research, with context.</strong><p>Answers grounded in your financial data and source documents.</p></div>
          </div>
          <div className="sidebar-foot"><span className="status-dot" /> Connected workspace</div>
        </div>
      </aside>
    </>
  )
}

function Workspace() {
  const [menuOpen, setMenuOpen] = useState(false)
  const location = useLocation()
  const current = navigation.find((item) => item.path === location.pathname) || navigation[0]
  const title = current.label
  const subtitle = location.pathname === '/' ? 'A grounded view of financial research and risk.' : 'Explore financial signals, filings, and intelligence.'

  return (
    <div className="app-shell min-h-screen">
      <Sidebar open={menuOpen} onClose={() => setMenuOpen(false)} />
      <main className="main-shell">
        <header className="topbar">
          <button className="icon-button menu-button" aria-label="Open navigation" onClick={() => setMenuOpen(true)}><Menu size={19} /></button>
          <div className="breadcrumb"><span>Workspace</span><ChevronRight size={14} /><strong>{title}</strong></div>
          <div className="topbar-right">
            <span className="live-indicator"><span className="status-dot" /> Intelligence workspace</span>
            <div className="avatar" aria-label="FinSight AI">F</div>
          </div>
        </header>
        <div className="page-wrap">
          <div className="page-intro">
            <div>
              <div className="eyebrow">FINSIGHT AI <span>/</span> RESEARCH</div>
              <h1>{title}</h1>
              <p>{subtitle}</p>
            </div>
            <div className="intro-mark"><Activity size={16} /> Financial intelligence</div>
          </div>
          <Routes>
            <Route path="/" element={<OverviewPage />} />
            <Route path="/company" element={<CompanyPage />} />
            <Route path="/quantitative" element={<QuantitativePage />} />
            <Route path="/documents" element={<DocumentsPage />} />
            <Route path="/research" element={<ResearchPage />} />
            <Route path="/assistant" element={<AssistantPage />} />
            <Route path="/compare" element={<ComparePage />} />
            <Route path="*" element={<OverviewPage />} />
          </Routes>
          <footer className="page-footer"><span>FINSIGHT AI</span><span>Research grounded in connected data sources</span></footer>
        </div>
      </main>
    </div>
  )
}

export default function App() {
  return <BrowserRouter><Workspace /></BrowserRouter>
}
