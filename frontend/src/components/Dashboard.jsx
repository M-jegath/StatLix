import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { UploadCloud, Bot, Table2, BarChart3 } from 'lucide-react'

const MONTH_MAP = {
  jan: '01', feb: '02', mar: '03', apr: '04', may: '05', jun: '06',
  jul: '07', aug: '08', sep: '09', oct: '10', nov: '11', dec: '12',
}

function normalizeDate(raw) {
  if (!raw) return ''
  const s = String(raw).trim()
  if (/^\d{4}-\d{2}-\d{2}$/.test(s)) return s
  const m = s.match(/^(\d{1,2})[-\s]([A-Za-z]{3})[a-z]*[-\s](\d{2,4})$/)
  if (m) {
    const mon = MONTH_MAP[m[2].toLowerCase()]
    const year = m[3].length === 2 ? `20${m[3]}` : m[3]
    if (mon) return `${year}-${mon}-${m[1].padStart(2, '0')}`
  }
  return s
}

function AnimatedCounter({ value, prefix = '', suffix = '' }) {
  const [display, setDisplay] = useState(0)

  useEffect(() => {
    const target = Number(value) || 0
    if (target === 0) {
      setDisplay(0)
      return
    }
    const duration = 450
    const startTime = performance.now()
    let rafId = null

    const tick = (now) => {
      const progress = Math.min(1, (now - startTime) / duration)
      setDisplay(Math.round(target * progress))
      if (progress < 1) {
        rafId = requestAnimationFrame(tick)
      }
    }
    rafId = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(rafId)
  }, [value])

  return (
    <span>
      {prefix}
      {display.toLocaleString()}
      {suffix}
    </span>
  )
}

export default function Dashboard({ documents, transactions, onNavigate }) {
  const totalCredit = transactions.reduce((sum, tx) => sum + (tx.credit || 0), 0)
  const totalDebit = transactions.reduce((sum, tx) => sum + (tx.debit || 0), 0)
  const netCashflow = totalCredit - totalDebit
  const readyDocs = documents.filter((d) => d.status === 'processed').length

  const cards = [
    { label: 'Uploaded Documents', value: documents.length, sub: `${readyDocs} processed`, cls: '' },
    { label: 'Transactions Extracted', value: transactions.length, sub: 'With source provenance', cls: '' },
    { label: 'Total Credits', value: Math.round(totalCredit), prefix: '₹', sub: 'Inflow', cls: 'credit' },
    { label: 'Total Debits', value: Math.round(totalDebit), prefix: '₹', sub: 'Outflow', cls: 'debit' },
    {
      label: 'Net Cashflow',
      value: Math.round(Math.abs(netCashflow)),
      prefix: `${netCashflow >= 0 ? '+' : '-'}₹`,
      sub: 'Credits − Debits',
      cls: netCashflow >= 0 ? 'credit' : 'debit',
    },
  ]

  return (
    <section className="page-section">
      <div className="section-header">
        <div>
          <h2>Overview</h2>
          <p>Welcome to Statlix. Monitor your uploaded bank statements, cashflow, and recent activity.</p>
        </div>
      </div>

      <div className="stats-grid">
        {cards.map((c, idx) => (
          <motion.div
            key={c.label}
            className="stat-card"
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.25, delay: idx * 0.05 }}
          >
            <span className="stat-label">{c.label}</span>
            <strong className={`stat-value ${c.cls}`}>
              <AnimatedCounter value={c.value} prefix={c.prefix || ''} />
            </strong>
            <span className="stat-sub">{c.sub}</span>
          </motion.div>
        ))}
      </div>

      <div className="card">
        <h3>Quick Actions</h3>
        <div className="quick-actions">
          <button type="button" onClick={() => onNavigate('upload')}>
            <UploadCloud size={16} /> Upload PDF Statement
          </button>
          <button
            type="button"
            className="btn-secondary"
            disabled
            title="AI Assistant is currently under upgrade"
          >
            <Bot size={16} /> AI Assistant (Upgrade in Progress)
          </button>
          <button
            type="button"
            className="btn-secondary"
            disabled={readyDocs === 0}
            onClick={() => onNavigate('transactions')}
          >
            <Table2 size={16} /> Explore Transactions
          </button>
          <button
            type="button"
            className="btn-secondary"
            disabled={readyDocs === 0}
            onClick={() => onNavigate('analytics')}
          >
            <BarChart3 size={16} /> View Analytics
          </button>
        </div>
      </div>

      <div className="two-col-grid">
        <div className="card">
          <h3>Recent Document Activity</h3>
          {documents.length === 0 ? (
            <p className="muted">No documents uploaded yet. Click "Upload PDF Statement" to begin.</p>
          ) : (
            <ul className="activity-list">
              {documents.slice(0, 5).map((doc) => (
                <li key={doc.id} className="activity-item">
                  <span>{doc.filename}</span>
                  <span className={`badge ${doc.status}`}>{doc.status}</span>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="card">
          <h3>Recent Transaction Activity</h3>
          {transactions.length === 0 ? (
            <p className="muted">No transactions extracted yet.</p>
          ) : (
            <ul className="activity-list">
              {[...transactions]
                .sort((a, b) => (b.id || 0) - (a.id || 0))
                .slice(0, 5)
                .map((tx) => (
                <li key={tx.id} className="activity-item">
                  <div>
                    <strong>{tx.entity || tx.narration.slice(0, 28)}</strong>
                    <span className="doc-meta">{tx.date}</span>
                  </div>
                  <span className={tx.credit ? 'credit' : 'debit'}>
                    {tx.credit ? `+₹${tx.credit.toLocaleString()}` : `-₹${tx.debit.toLocaleString()}`}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </section>
  )
}
