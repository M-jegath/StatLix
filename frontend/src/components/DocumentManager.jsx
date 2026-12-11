import { useState } from 'react'

export default function DocumentManager({
  documents,
  onAddFiles,
  onSubmitPassword,
  onRemoveDocument,
}) {
  const [passwords, setPasswords] = useState({})
  const [uploadError, setUploadError] = useState(null)

  const handleFileChange = (event) => {
    setUploadError(null)
    const files = Array.from(event.target.files || [])
    if (files.length === 0) return

    const invalid = files.filter((f) => f.type !== 'application/pdf' && !f.name.toLowerCase().endsWith('.pdf'))
    if (invalid.length > 0) {
      setUploadError(`Only PDF files are allowed. Invalid: ${invalid.map((f) => f.name).join(', ')}`)
      return
    }

    onAddFiles(files)
    event.target.value = ''
  }

  const handlePasswordSubmit = (docId, event) => {
    event.preventDefault()
    const pwd = passwords[docId] || ''
    if (!pwd.trim()) return
    onSubmitPassword(docId, pwd)
    setPasswords((prev) => ({ ...prev, [docId]: '' }))
  }

  return (
    <section className="page-section">
      <div className="section-header">
        <h2>Document Management</h2>
        <p>Upload multiple bank statement PDFs. Encrypted PDFs will prompt for a password individually.</p>
      </div>

      <div className="card upload-card">
        <label className="upload-dropzone">
          <input
            type="file"
            accept=".pdf,application/pdf"
            multiple
            onChange={handleFileChange}
          />
          <span className="upload-title">Select one or more PDF bank statements</span>
          <span className="upload-hint">Supports text-based, scanned, and password-protected PDFs</span>
        </label>
        {uploadError && <p className="error-banner">{uploadError}</p>}
      </div>

      <div className="card">
        <h3>Uploaded Documents ({documents.length})</h3>
        {documents.length === 0 ? (
          <p className="muted">No documents uploaded yet.</p>
        ) : (
          <div className="doc-list">
            {documents.map((doc) => (
              <div key={doc.id} className="doc-item">
                <div className="doc-main">
                  <div>
                    <strong>{doc.filename}</strong>
                    <span className="doc-meta">
                      {(doc.size / 1024).toFixed(1)} KB
                      {doc.encrypted ? ' • Encrypted' : ''}
                    </span>
                  </div>
                  <div className="doc-actions">
                    <span className={`badge ${doc.status}`}>{doc.status}</span>
                    <button
                      type="button"
                      className="btn-secondary btn-sm"
                      onClick={() => onRemoveDocument(doc.id)}
                    >
                      Remove
                    </button>
                  </div>
                </div>

                {doc.status === 'uploading' && (
                  <div className="progress-bar">
                    <div className="progress-fill" style={{ width: `${doc.progress || 40}%` }} />
                  </div>
                )}

                {doc.error && <p className="error-text">{doc.error}</p>}

                {doc.status === 'password_required' && (
                  <form
                    className="password-form"
                    onSubmit={(e) => handlePasswordSubmit(doc.id, e)}
                  >
                    <input
                      type="password"
                      placeholder="Enter PDF password"
                      value={passwords[doc.id] || ''}
                      onChange={(e) =>
                        setPasswords((prev) => ({ ...prev, [doc.id]: e.target.value }))
                      }
                    />
                    <button type="submit" className="btn-sm">
                      Unlock PDF
                    </button>
                  </form>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  )
}
