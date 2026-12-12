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

export default function Analytics({ transactions }) {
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
  const totalVolume = totalCredit + totalDebit
  const creditPct = totalVolume > 0 ? Math.round((totalCredit / totalVolume) * 100) : 0
  const debitPct = totalVolume > 0 ? 100 - creditPct : 0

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
    const w = 640
    const h = 150
    const coords = pts
      .map((p, idx) => {
        const x = pts.length === 1 ? w / 2 : (idx / (pts.length - 1)) * w
        const y = h - ((p.balance - min) / span) * (h - 24) - 12
        return `${x.toFixed(1)},${y.toFixed(1)}`
      })
      .join(' ')
    return { points: coords, min, max, count: pts.length }
  }, [filteredTx])

  const weekdayData = useMemo(() => {
    const days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
    const counts = [0, 0, 0, 0, 0, 0, 0]
    filteredTx.forEach((tx) => {
      const iso = normalizeDate(tx.date)
      if (/^\d{4}-\d{2}-\d{2}$/.test(iso)) {
        const d = new Date(`${iso}T00:00:00`)
        if (!Number.isNaN(d.getTime())) counts[d.getDay()] += 1
      }
    })
    return days.map((day, idx) => ({ day, count: counts[idx] }))
  }, [filteredTx])

  const maxWeekday = useMemo(
    () => Math.max(1, ...weekdayData.map((w) => w.count)),
    [weekdayData],
  )

  return (
    <section className="page-section">
      <div className="section-header">
        <div>
          <h2>Analytics</h2>
          <p>Filter by year, month, or transaction type to inspect cashflow trends.</p>
        </div>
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

      <div className="card">
        <h3 className="chart-title">Credit vs. Debit Distribution</h3>
        {totalVolume === 0 ? (
          <p className="muted">No transaction data for the selected filter.</p>
        ) : (
          <div className="pie-layout">
            <div
              className="pie-chart"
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

      <div className="two-col-grid">
        <div className="card">
          <h3 className="chart-title">Account Balance Trend</h3>
          {balancePoints.count === 0 ? (
            <p className="muted">No balance data for the selected filter.</p>
          ) : (
            <div>
              <svg viewBox="0 0 640 150" style={{ width: '100%', height: 155, background: '#f8fafc', borderRadius: 10, border: '1px solid #e2e8f0' }} role="img" aria-label="Account balance trend">
                <polyline
                  fill="none"
                  stroke="#2563eb"
                  strokeWidth="2.5"
                  points={balancePoints.points}
                />
              </svg>
              <div className="chart-legend centered-legend">
                <span>Min: ₹{balancePoints.min.toLocaleString()}</span>
                <span>Max: ₹{balancePoints.max.toLocaleString()}</span>
              </div>
            </div>
          )}
        </div>

        <div className="card">
          <h3 className="chart-title">Activity by Day of Week</h3>
          <div className="vbar-wrapper">
            <div className="vbar-chart" style={{ height: 155 }}>
              {weekdayData.map((w) => (
                <div key={w.day} className="vbar-group">
                  <div className="vbar-pair" style={{ height: 125 }}>
                    <div
                      className="vbar"
                      style={{
                        height: `${Math.max(4, (w.count / maxWeekday) * 120)}px`,
                        backgroundColor: '#2563eb',
                        width: 22,
                      }}
                      title={`${w.day}: ${w.count} transactions`}
                    />
                  </div>
                  <span className="vbar-label">{w.day}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
