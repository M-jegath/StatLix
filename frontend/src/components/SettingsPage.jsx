import { Shield, Database, FileText, User } from 'lucide-react'

export default function SettingsPage({ documentsCount, transactionsCount }) {
  return (
    <section className="page-section">
      <div className="section-header">
        <div>
          <h2>Settings</h2>
          <p>Manage profile, security & privacy preferences, and local data overview.</p>
        </div>
      </div>

      <div className="two-col-grid">
        <div className="card">
          <h3><User size={16} /> Profile</h3>
          <p className="muted">Account Owner: <strong>JEGATH M</strong></p>
          <p className="muted">Workspace: Local FinDoc AI Session</p>
        </div>

        <div className="card">
          <h3><Shield size={16} /> Security & Privacy</h3>
          <p className="muted">PDF PINs are never stored or logged.</p>
          <p className="muted">Account numbers are masked (`****XXXX`) before LLM calls and exports.</p>
        </div>

        <div className="card">
          <h3><FileText size={16} /> Document Preferences</h3>
          <p className="muted">Auto-extract transactions on upload: <strong>Enabled</strong></p>
          <p className="muted">OCR fallback for scanned PDFs: <strong>Enabled</strong></p>
        </div>

        <div className="card">
          <h3><Database size={16} /> Data Management</h3>
          <p className="muted">Stored Documents: <strong>{documentsCount}</strong></p>
          <p className="muted">Indexed Transactions: <strong>{transactionsCount}</strong></p>
        </div>
      </div>
    </section>
  )
}
