import { useState } from 'react';
import ComplaintForm from './components/ComplaintForm/ComplaintForm';
import ChatAssistant from './components/ChatAssistant/ChatAssistant';
import RecordsView from './components/Records/RecordsView';
import Toasts from './components/common/Toasts';

/**
 * VigilRx application shell: dark sidebar rail + glass topbar + workspace.
 *   Intake  -> full AI complaint workspace (form + assistant)
 *   Records -> live list of saved complaints (reopen into Intake)
 *   others  -> intentional module placeholders (this build focuses on Intake)
 */
const NAV = [
  { key: 'intake', icon: '🗂️', label: 'Intake' },
  { key: 'records', icon: '📁', label: 'Records' },
  { key: 'analytics', icon: '📊', label: 'Analytics' },
  { key: 'capa', icon: '🧪', label: 'CAPA' },
  { key: 'compliance', icon: '🛡️', label: 'Compliance' },
];

const MODULE_INFO = {
  analytics: {
    icon: '📊',
    title: 'Analytics Module',
    text: 'Trend dashboards for complaint volume, defect categories and batch hotspots.',
  },
  capa: {
    icon: '🧪',
    title: 'CAPA Module',
    text: 'Corrective & Preventive Action tracking, investigations and effectiveness checks.',
  },
  compliance: {
    icon: '🛡️',
    title: 'Compliance Module',
    text: 'Regulatory reportability, field alerts and audit-ready documentation.',
  },
};

const MODULE_LABEL = {
  intake: 'AI Intake',
  records: 'Records',
  analytics: 'Analytics',
  capa: 'CAPA',
  compliance: 'Compliance',
};

export default function App() {
  const [active, setActive] = useState('intake');
  const placeholder = MODULE_INFO[active];

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="sidebar-logo" title="VigilRx">℞</div>
        <nav className="sidebar-nav">
          {NAV.map((n) => (
            <button
              key={n.key}
              className={`sidebar-item ${active === n.key ? 'active' : ''}`}
              title={n.label}
              onClick={() => setActive(n.key)}
            >
              <span className="sidebar-ico">{n.icon}</span>
              <span className="sidebar-label">{n.label}</span>
            </button>
          ))}
        </nav>
        <div className="sidebar-foot" title="QA Analyst">QA</div>
      </aside>

      <div className="main">
        <header className="topbar">
          <div className="brand">
            <div className="brand-mark">
              <span className="brand-dot" />
            </div>
            <div>
              <div className="brand-title">
                VigilRx <span className="brand-crumb">/ {MODULE_LABEL[active]}</span>
              </div>
              <div className="brand-sub">AI Complaint Intelligence · Pharmaceutical QMS</div>
            </div>
          </div>
          <div className="topbar-meta">
            <div className="kbd-hint hide-sm">
              <span className="tag">GMP</span>
              <span className="tag">Pharmacovigilance</span>
              <span className="tag">CAPA</span>
            </div>
            <span className="status-pill">
              <span className="dot" /> AI Assistant Active
            </span>
          </div>
        </header>

        {active === 'intake' && (
          <main className="dashboard">
            <ComplaintForm />
            <ChatAssistant />
          </main>
        )}

        {active === 'records' && (
          <main className="records-view">
            <RecordsView onOpen={() => setActive('intake')} />
          </main>
        )}

        {placeholder && (
          <main className="module-view">
            <div className="module-card">
              <div className="module-icon">{placeholder.icon}</div>
              <h2 className="module-title">{placeholder.title}</h2>
              <p className="module-text">{placeholder.text}</p>
              <span className="module-badge">Part of the VigilRx suite</span>
              <button className="btn btn-primary" onClick={() => setActive('intake')}>
                ← Back to AI Intake
              </button>
            </div>
          </main>
        )}
      </div>

      <Toasts />
    </div>
  );
}
