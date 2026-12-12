import { useMemo, useState } from 'react'
import { Trash2 } from 'lucide-react'

export default function MyDocuments({ documents, transactions, onRemoveDocument }) {
  const [search, setSearch] = useState('')

  const txCountByDoc = useMemo(() => {
    const map = {}
    transactions.forEach((tx) => {
      const key = tx.sourceFile
      map[key] = (map[key] || 0) + 1
    })
    return map
  }, [transactions])

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase()
    return documents.filter((d) => !q || d.filename.toLowerCase().includes(q))
  }, [documents, search])

  return (
    <section className="page-section">
      <div className="section-header">
        <div>
          <h2>My Documents</h2>
          <p>Manage uploaded bank statement PDFs, check extraction counts, or remove files.</p>
        </div>
      </div>

      <div className="card">
        <div className="table-controls">
          <input
            type="search"
            placeholder="Search by PDF filename..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        <div className="table-wrapper">
          <table className="tx-table">
            <thead>
              <tr>
                <th>Filename</th>
                <th>Size</th>
                <th>Status</th>
                <th>Extracted Rows</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan="5" className="empty-cell">
                    No documents found.
                  </td>
                </tr>
              ) : (
                filtered.map((doc) => (
                  <tr key={doc.id}>
                    <td><strong>{doc.filename}</strong></td>
                    <td>{(doc.size / 1024).toFixed(1)} KB</td>
                    <td><span className={`badge ${doc.status}`}>{doc.status.replace('_', ' ')}</span></td>
                    <td>{txCountByDoc[doc.filename] || 0}</td>
                    <td>
                      <button
                        type="button"
                        className="btn-secondary btn-sm"
                        onClick={() => onRemoveDocument(doc.id)}
                      >
                        <Trash2 size={14} /> Delete
                      </button>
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
