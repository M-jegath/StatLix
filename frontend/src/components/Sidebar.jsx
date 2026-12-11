export default function Sidebar({
  activeTab,
  onSelectTab,
  backendStatus,
  hasProcessedDocs,
}) {
  const navItems = [
    { id: 'documents', label: '1. Upload Documents', requiresDocs: false },
    { id: 'dashboard', label: '2. Dashboard', requiresDocs: true },
    { id: 'assistant', label: '3. AI Assistant', requiresDocs: true },
    { id: 'transactions', label: '4. Transactions', requiresDocs: true },
  ]

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <h1>FinDoc AI</h1>
        <span className="brand-tag">Hybrid RAG + SQL</span>
      </div>

      <nav className="sidebar-nav" aria-label="Main navigation">
        {navItems.map((item) => {
          const disabled = item.requiresDocs && !hasProcessedDocs
          return (
            <button
              key={item.id}
              type="button"
              disabled={disabled}
              title={disabled ? 'Upload and process at least one PDF first' : ''}
              className={`nav-item ${activeTab === item.id ? 'active' : ''}`}
              onClick={() => onSelectTab(item.id)}
            >
              {item.label}
            </button>
          )
        })}
      </nav>

      {!hasProcessedDocs && (
        <div className="sidebar-hint">
          Upload a PDF statement to unlock Dashboard, AI Assistant, and Transactions.
        </div>
      )}

      <div className="sidebar-footer">
        <div className={`api-pill ${backendStatus === 'ok' ? 'online' : 'offline'}`}>
          <span className="dot" />
          <span>API: {backendStatus === 'ok' ? 'Connected' : 'Disconnected'}</span>
        </div>
      </div>
    </aside>
  )
}
