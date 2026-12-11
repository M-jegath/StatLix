const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export default function ReportsExports({ transactions }) {
  const handleExportCsv = () => {
    const headers = ['Date', 'Entity', 'Narration', 'Debit', 'Credit', 'Balance', 'Source PDF', 'Page']
    const rows = transactions.map((tx) => [
      tx.date,
      tx.entity || '',
      `"${(tx.narration || '').replace(/"/g, '""')}"`,
      tx.debit || 0,
      tx.credit || 0,
      tx.balance || 0,
      tx.sourceFile,
      tx.page,
    ])
    const csv = [headers.join(','), ...rows.map((r) => r.join(','))].join('\n')
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = 'findoc-transactions.csv'
    link.click()
    URL.revokeObjectURL(url)
  }

  return (
    <section className="page-section">
      <div className="section-header">
        <h2>Reports & Exports</h2>
        <p>Download structured transaction summaries and reports.</p>
      </div>

      <div className="card">
        <h3>Available Exports</h3>
        <p className="muted">
          Export {transactions.length} transactions with source document and page provenance.
        </p>
        <div className="export-actions">
          <button type="button" onClick={handleExportCsv} disabled={transactions.length === 0}>
            Export CSV
          </button>
          <a
            className="button-link"
            href={`${API_BASE_URL}/api/exports/xlsx`}
            download="findoc-transactions.xlsx"
          >
            <button type="button" className="btn-secondary">
              Export Excel (.xlsx)
            </button>
          </a>
        </div>
      </div>
    </section>
  )
}
