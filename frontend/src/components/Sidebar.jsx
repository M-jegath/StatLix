import { motion } from 'framer-motion'
import {
  LayoutDashboard,
  UploadCloud,
  Files,
  Table2,
  Bot,
  BarChart3,
  PanelLeftClose,
  PanelLeftOpen,
  TrendingUp,
} from 'lucide-react'

const NAV_ITEMS = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard, requiresDocs: false },
  { id: 'upload', label: 'Document Upload', icon: UploadCloud, requiresDocs: false },
  { id: 'documents', label: 'My Documents', icon: Files, requiresDocs: false },
  { id: 'transactions', label: 'Transaction Explorer', icon: Table2, requiresDocs: true },
  { id: 'assistant', label: 'AI Assistant (Locked)', icon: Bot, requiresDocs: true, locked: true },
  { id: 'analytics', label: 'Analytics', icon: BarChart3, requiresDocs: true },
]

export default function Sidebar({
  activeTab,
  onSelectTab,
  backendStatus,
  hasProcessedDocs,
  collapsed,
  onToggleCollapse,
}) {
  return (
    <motion.aside
      className={`sidebar ${collapsed ? 'collapsed' : ''}`}
      animate={{ width: collapsed ? 76 : 256 }}
      transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
    >
      <div className="sidebar-top">
        <div className="sidebar-brand">
          <div className="brand-icon">
            <TrendingUp size={20} />
          </div>
          {!collapsed && <span className="brand-name">Statlix</span>}
        </div>
        <button
          type="button"
          className="collapse-btn"
          onClick={onToggleCollapse}
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {collapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
        </button>
      </div>

      <nav className="sidebar-nav" aria-label="Main navigation">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon
          const disabled = item.locked || (item.requiresDocs && !hasProcessedDocs)
          return (
            <button
              key={item.id}
              type="button"
              disabled={disabled}
              title={
                item.locked
                  ? 'AI Assistant is currently locked for upgrades'
                  : disabled
                    ? 'Upload and process at least one PDF first'
                    : collapsed
                      ? item.label
                      : ''
              }
              className={`nav-item ${activeTab === item.id ? 'active' : ''}`}
              onClick={() => onSelectTab(item.id)}
            >
              <Icon size={18} className="nav-icon" />
              {!collapsed && <span className="nav-label">{item.label}</span>}
            </button>
          )
        })}
      </nav>

      {!collapsed && !hasProcessedDocs && (
        <div className="sidebar-hint">
          Upload a bank statement PDF to unlock Explorer, AI Assistant, and Analytics.
        </div>
      )}

      <div className="sidebar-footer">
        <div className={`api-pill ${backendStatus === 'ok' ? 'online' : 'offline'}`}>
          <span className="dot" />
          {!collapsed && (
            <span>API: {backendStatus === 'ok' ? 'Connected' : 'Disconnected'}</span>
          )}
        </div>
      </div>
    </motion.aside>
  )
}
