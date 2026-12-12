import { useMemo, useState } from 'react'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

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

export default function TransactionsTable({ transactions }) {
  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [typeFilter, setTypeFilter] = useState('all')
  const [yearFilter, setYearFilter] = useState('')
  const [monthFilter, setMonthFilter] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [minAmount, setMinAmount] = useState('')
  const [maxAmount, setMaxAmount] = useState('')
  const [sourceFile, setSourceFile] = useState('')

  const sourceFiles = useMemo(
    () => Array.from(new Set(transactions.map((tx) => tx.sourceFile).filter(Boolean))),
    [transactions],
  )

  const availableYears = useMemo(() => {
    const years = new Set()
    transactions.forEach((tx) => {
      const iso = normalizeDate(tx.date)
      if (/^\d{4}-\d{2}-\d{2}$/.test(iso)) {
        years.add(iso.slice(0, 4))
      }
    })
    return Array.from(years).sort()
  }, [transactions])

  const searchSuggestions = useMemo(() => {
    const q = search.trim().toLowerCase()
    if (!q) return []
    const seen = new Set()
    const matches = []
    for (const tx of transactions) {
      const candidates = [tx.entity, tx.narration]
      for (const c of candidates) {
        const val = (c || '').trim()
        if (val && val.toLowerCase().includes(q) && !seen.has(val)) {
          seen.add(val)
          matches.push(val)
          if (matches.length >= 8) return matches
        }
      }
    }
    return matches
  }, [transactions, search])

  const filtered = useMemo(() => {
    const minAmt = minAmount !== '' ? parseFloat(minAmount) : null
    const maxAmt = maxAmount !== '' ? parseFloat(maxAmount) : null
    const query = search.trim().toLowerCase()

    return transactions.filter((tx) => {
      const matchesSearch =
        !query ||
        tx.narration.toLowerCase().includes(query) ||
        (tx.entity || '').toLowerCase().includes(query) ||
        tx.sourceFile.toLowerCase().includes(query)

      const matchesType =
        typeFilter === 'all' ||
        (typeFilter === 'credit' && (tx.credit || 0) > 0) ||
        (typeFilter === 'debit' && (tx.debit || 0) > 0)

      const matchesSource = !sourceFile || tx.sourceFile === sourceFile

      const isoDate = normalizeDate(tx.date)
      const matchesYear = !yearFilter || isoDate.startsWith(`${yearFilter}-`)
      const matchesMonth = !monthFilter || isoDate.slice(5, 7) === monthFilter
      const matchesDateFrom = !dateFrom || isoDate >= dateFrom
      const matchesDateTo = !dateTo || isoDate <= dateTo

      const txAmt = Math.max(tx.debit || 0, tx.credit || 0)
      const matchesMin = minAmt === null || Number.isNaN(minAmt) || txAmt >= minAmt
      const matchesMax = maxAmt === null || Number.isNaN(maxAmt) || txAmt <= maxAmt

      return (
        matchesSearch &&
        matchesType &&
        matchesSource &&
        matchesYear &&
        matchesMonth &&
        matchesDateFrom &&
        matchesDateTo &&
        matchesMin &&
        matchesMax
      )
    })
  }, [
    transactions,
    search,
    typeFilter,
    sourceFile,
    yearFilter,
    monthFilter,
    dateFrom,
    dateTo,
    minAmount,
    maxAmount,
  ])

  const filteredCredit = useMemo(
    () => filtered.reduce((sum, tx) => sum + (tx.credit || 0), 0),
    [filtered],
  )
  const filteredDebit = useMemo(
    () => filtered.reduce((sum, tx) => sum + (tx.debit || 0), 0),
    [filtered],
  )

  const handleDownloadPdf = async () => {
    if (filtered.length === 0) return
    const res = await fetch(`${API_BASE_URL}/api/exports/pdf`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ transactions: filtered }),
    })
    if (!res.ok) return
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = 'findoc-filtered-transactions.pdf'
    link.click()
    URL.revokeObjectURL(url)
  }

  const clearFilters = () => {
    setSearchInput('')
    setSearch('')
    setTypeFilter('all')
    setYearFilter('')
    setMonthFilter('')
    setDateFrom('')
    setDateTo('')
    setMinAmount('')
    setMaxAmount('')
    setSourceFile('')
  }

  return (
    <section className="page-section">
      <div className="section-header">
        <h2>Transactions</h2>
        <p>Filter transactions and download the filtered table as a PDF report.</p>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <span className="stat-label">Matching Rows</span>
          <strong className="stat-value">{filtered.length}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Filtered Credits</span>
          <strong className="stat-value credit">₹{filteredCredit.toLocaleString()}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Filtered Debits</span>
          <strong className="stat-value debit">₹{filteredDebit.toLocaleString()}</strong>
        </div>
      </div>

      <div className="card">
        <div className="table-controls">
          <form
            className="search-autocomplete"
            onSubmit={(e) => {
              e.preventDefault()
              setSearch(searchInput)
            }}
          >
            <input
              type="search"
              placeholder="Enter customer name, narration, or PDF..."
              value={searchInput}
              onChange={(e) => {
                setSearchInput(e.target.value)
                if (!e.target.value.trim()) setSearch('')
              }}
            />
            <button type="submit">Enter</button>
          </form>
          <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}>
            <option value="all">All Types</option>
            <option value="credit">Credits Only</option>
            <option value="debit">Debits Only</option>
          </select>
          <select value={sourceFile} onChange={(e) => setSourceFile(e.target.value)}>
            <option value="">All PDFs</option>
            {sourceFiles.map((f) => (
              <option key={f} value={f}>
                {f}
              </option>
            ))}
          </select>
        </div>

        <div className="table-controls">
          <select value={yearFilter} onChange={(e) => setYearFilter(e.target.value)}>
            <option value="">All Years</option>
            {availableYears.map((y) => (
              <option key={y} value={y}>
                {y}
              </option>
            ))}
          </select>
          <select value={monthFilter} onChange={(e) => setMonthFilter(e.target.value)}>
            <option value="">All Months</option>
            {MONTHS.map((m) => (
              <option key={m.value} value={m.value}>
                {m.label}
              </option>
            ))}
          </select>
          <input
            type="date"
            aria-label="Date from"
            value={dateFrom}
            onChange={(e) => setDateFrom(e.target.value)}
          />
          <input
            type="date"
            aria-label="Date to"
            value={dateTo}
            onChange={(e) => setDateTo(e.target.value)}
          />
          <input
            type="number"
            placeholder="Min amount"
            value={minAmount}
            onChange={(e) => setMinAmount(e.target.value)}
          />
          <input
            type="number"
            placeholder="Max amount"
            value={maxAmount}
            onChange={(e) => setMaxAmount(e.target.value)}
          />
          <button type="button" className="btn-secondary" onClick={clearFilters}>
            Clear Filters
          </button>
          <button type="button" onClick={handleDownloadPdf} disabled={filtered.length === 0}>
            Download Filtered PDF
          </button>
        </div>

        <div className="table-wrapper">
          <table className="tx-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Entity</th>
                <th>Narration</th>
                <th>Debit</th>
                <th>Credit</th>
                <th>Balance</th>
                <th>Source</th>
              </tr>
            </thead>
            <tbody>
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan="7" className="empty-cell">
                    No matching transactions found.
                  </td>
                </tr>
              ) : (
                filtered.map((tx) => (
                  <tr key={tx.id}>
                    <td>{tx.date}</td>
                    <td>{tx.entity || '—'}</td>
                    <td>{tx.narration}</td>
                    <td className="debit">{tx.debit ? `₹${tx.debit.toLocaleString()}` : '—'}</td>
                    <td className="credit">{tx.credit ? `₹${tx.credit.toLocaleString()}` : '—'}</td>
                    <td>₹{tx.balance.toLocaleString()}</td>
                    <td>
                      <span className="source-tag">
                        {tx.sourceFile} (p.{tx.page})
                      </span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  )
}
