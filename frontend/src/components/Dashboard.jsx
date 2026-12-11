import { useMemo, useState } from 'react'

const MONTHS = [
  { value: '01', label: 'January' },
  { value: '02', label: 'February' },
  { value: '03', label: 'March' },
  { value: '04', label: 'April' },
  { value: '05', label: 'May' },
  { value: '06', label: 'June' },
  { value: '07', label: 'July' },
  { value: '08', label: 'August' },
  { value: '09', label: 'September' },
  { value: '10', label: 'October' },
  { value: '11', label: 'November' },
  { value: '12', label: 'December' },
]

const MONTH_MAP = {
  jan: '01', feb: '02', mar: '03', apr: '04', may: '05', jun: '06',
  jul: '07', aug: '08', sep: '09', oct: '10', nov: '11', dec: '12',
}

function normalizeDate(raw) {
  if (!raw) return ''
  const s = String(raw).trim()
  if (/^\d{4}-\d{2}-\d{2}$/.test(s)) return s

  const monMatch = s.match(/^(\d{1,2})[-\s]([A-Za-z]{3})[a-z]*[-\s](\d{2,4})$/)
  if (monMatch) {
    const day = monMatch[1].padStart(2, '0')
    const mon = MONTH_MAP[monMatch[2].toLowerCase()]
    const year = monMatch[3].length === 2 ? `20${monMatch[3]}` : monMatch[3]
    if (mon) return `${year}-${mon}-${day}`
  }

  const dmyMatch = s.match(/^(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})$/)
  if (dmyMatch) {
    const day = dmyMatch[1].padStart(2, '0')
    const mon = dmyMatch[2].padStart(2, '0')
    const year = dmyMatch[3].length === 2 ? `20${dmyMatch[3]}` : dmyMatch[3]
    return `${year}-${mon}-${day}`
  }
  return s
}

export default function Dashboard({ documents, transactions }) {
  const [yearFilter, setYearFilter] = useState('')
  const [monthFilter, setMonthFilter] = useState('')
  const [typeFilter, setTypeFilter] = useState('all')

  const availableYears = useMemo(() => {
    const years = new Set()
    transactions.forEach((tx) => {
      const iso = normalizeDate(tx.date)
      if (/^\d{4}-\d{2}-\d{2}$/.test(iso)) years.add(iso.slice(0, 4))
    })
    return Array.from(years).sort()
  }, [transactions])

  const filteredTx = useMemo(() => {
    return transactions.filter((tx) => {
      const iso = normalizeDate(tx.date)
      const matchesYear = !yearFilter || iso.startsWith(`${yearFilter}-`)
      const matchesMonth = !monthFilter || iso.slice(5, 7) === monthFilter
      const matchesType =
        typeFilter === 'all' ||
        (typeFilter === 'credit' && (tx.credit || 0) > 0) ||
        (typeFilter === 'debit' && (tx.debit || 0) > 0)
      return matchesYear && matchesMonth && matchesType
    })
  }, [transactions, yearFilter, monthFilter, typeFilter])

  const totalCredit = filteredTx.reduce((sum, tx) => sum + (tx.credit || 0), 0)
  const totalDebit = filteredTx.reduce((sum, tx) => sum + (tx.debit || 0), 0)
  const netCashflow = totalCredit - totalDebit
  const totalVolume = totalCredit + totalDebit
  const creditPct = totalVolume > 0 ? Math.round((totalCredit / totalVolume) * 100) : 0
  const debitPct = totalVolume > 0 ? 100 - creditPct : 0
  const readyDocs = documents.filter((d) => d.status === 'processed').length

  const monthlyData = useMemo(() => {
    const map = {}
    filteredTx.forEach((tx) => {
      const iso = normalizeDate(tx.date)
      const ym = /^\d{4}-\d{2}-\d{2}$/.test(iso) ? iso.slice(0, 7) : 'Unknown'
      if (!map[ym]) map[ym] = { month: ym, credit: 0, debit: 0 }
      map[ym].credit += tx.credit || 0
      map[ym].debit += tx.debit || 0
    })
    return Object.values(map).sort((a, b) => a.month.localeCompare(b.month))
  }, [filteredTx])

  const maxMonthlyVal = useMemo(
    () => Math.max(1, ...monthlyData.flatMap((m) => [m.credit, m.debit])),
    [monthlyData],
  )

  const balancePoints = useMemo(() => {
    const pts = filteredTx.filter((tx) => typeof tx.balance === 'number')
    if (pts.length === 0) return { points: '', min: 0, max: 0, count: 0 }
    const vals = pts.map((p) => p.balance)
    const min = Math.min(...vals)
    const max = Math.max(...vals)
    const span = max - min || 1
    const w = 520
    const h = 140
    const coords = pts
      .map((p, idx) => {
        const x = pts.length === 1 ? w / 2 : (idx / (pts.length - 1)) * w
        const y = h - ((p.balance - min) / span) * (h - 20) - 10
        return `${x.toFixed(1)},${y.toFixed(1)}`
      })
      .join(' ')
    return { points: coords, min, max, count: pts.length }
  }, [filteredTx])

  const topEntities = useMemo(() => {
    const map = {}
    filteredTx.forEach((tx) => {
      const name = (tx.entity || tx.narration || 'Unknown').trim()
      if (!map[name]) map[name] = { name, count: 0, credit: 0, debit: 0 }
      map[name].count += 1
      map[name].credit += tx.credit || 0
      map[name].debit += tx.debit || 0
    })
    return Object.values(map)
      .sort((a, b) => b.credit + b.debit - (a.credit + a.debit))
      .slice(0, 5)
  }, [filteredTx])

  return (
    <section className="page-section">
      <div className="section-header">
        <h2>Dashboard</h2>
        <p>Filter by year, month, or transaction type to inspect cashflow and top entities.</p>
      </div>

      <div className="card">
        <div className="table-controls" style={{ marginBottom: 0 }}>
          <select value={yearFilter} onChange={(e) => setYearFilter(e.target.value)}>
            <option value="">All Years</option>
            {availableYears.map((y) => (
              <option key={y} value={y}>{y}</option>
            ))}
          </select>
          <select value={monthFilter} onChange={(e) => setMonthFilter(e.target.value)}>
            <option value="">All Months</option>
            {MONTHS.map((m) => (
              <option key={m.value} value={m.value}>{m.label}</option>
            ))}
          </select>
          <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}>
            <option value="all">All (Credits & Debits)</option>
            <option value="credit">Credits Only</option>
            <option value="debit">Debits Only</option>
          </select>
          <button
            type="button"
            className="btn-secondary"
            onClick={() => {
              setYearFilter('')
              setMonthFilter('')
              setTypeFilter('all')
            }}
          >
            Reset
          </button>
        </div>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <span className="stat-label">Documents</span>
          <strong className="stat-value">{documents.length}</strong>
          <span className="stat-sub">{readyDocs} processed</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Transactions</span>
          <strong className="stat-value">{filteredTx.length}</strong>
          <span className="stat-sub">Matching filter</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Total Credits</span>
          <strong className="stat-value credit">₹{totalCredit.toLocaleString()}</strong>
          <span className="stat-sub">Inflow</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Total Debits</span>
          <strong className="stat-value debit">₹{totalDebit.toLocaleString()}</strong>
          <span className="stat-sub">Outflow</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Net Cashflow</span>
          <strong className={`stat-value ${netCashflow >= 0 ? 'credit' : 'debit'}`}>
            {netCashflow >= 0 ? '+' : '-'}₹{Math.abs(netCashflow).toLocaleString()}
          </strong>
          <span className="stat-sub">Credits − Debits</span>
        </div>
      </div>

      <div className="card">
        <h3>Credit vs. Debit (Donut)</h3>
        {totalVolume === 0 ? (
          <p className="muted">No transaction data for the selected filter.</p>
        ) : (
          <div className="pie-layout">
            <div
              className="pie-chart donut-chart"
              style={{
                background: `conic-gradient(#10b981 0% ${creditPct}%, #ef4444 ${creditPct}% 100%)`,
              }}
              aria-label={`Credits ${creditPct}%, Debits ${debitPct}%`}
            >
              <div className="donut-hole">
                <span>{creditPct}%</span>
                <small>Credit</small>
              </div>
            </div>
            <div className="pie-legend">
              <div className="pie-legend-item">
                <span className="legend-dot credit-bg" />
                <div>
                  <strong>Credits ({creditPct}%)</strong>
                  <div className="muted">₹{totalCredit.toLocaleString()}</div>
                </div>
              </div>
              <div className="pie-legend-item">
                <span className="legend-dot debit-bg" />
                <div>
                  <strong>Debits ({debitPct}%)</strong>
                  <div className="muted">₹{totalDebit.toLocaleString()}</div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      <div className="card">
        <h3 className="chart-title">Monthly Credit vs. Debit</h3>
        {monthlyData.length === 0 ? (
          <p className="muted">No monthly data for the selected filter.</p>
        ) : (
          <div className="vbar-wrapper">
            <div className="vbar-scroll">
              <div className="vbar-chart">
                {monthlyData.map((m) => (
                  <div key={m.month} className="vbar-group">
                    <div className="vbar-pair">
                      <div
                        className="vbar credit-bg"
                        style={{ height: `${Math.max(4, (m.credit / maxMonthlyVal) * 140)}px` }}
                        title={`Credit: ₹${m.credit.toLocaleString()}`}
                      />
                      <div
                        className="vbar debit-bg"
                        style={{ height: `${Math.max(4, (m.debit / maxMonthlyVal) * 140)}px` }}
                        title={`Debit: ₹${m.debit.toLocaleString()}`}
                      />
                    </div>
                    <span className="vbar-label">{m.month}</span>
                  </div>
                ))}
              </div>
            </div>
            <div className="chart-legend centered-legend">
              <span><i className="legend-dot credit-bg" /> Credit</span>
              <span><i className="legend-dot debit-bg" /> Debit</span>
            </div>
          </div>
        )}
      </div>
    </section>
  )
}
