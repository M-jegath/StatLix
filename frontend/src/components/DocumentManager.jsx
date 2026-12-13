import { useState } from 'react'
import { UploadCloud, Lock, Trash2 } from 'lucide-react'

export default function DocumentManager({
  documents,
  onAddFiles,
  onSubmitPassword,
  onRemoveDocument,
}) {
  const [passwords, setPasswords] = useState({})
  const [uploadError, setUploadError] = useState(null)
  const [isDragging, setIsDragging] = useState(false)

  const processFiles = (fileList) => {
    setUploadError(null)
    const files = Array.from(fileList || [])
    if (files.length === 0) return

    const invalid = files.filter(
      (f) => f.type !== 'application/pdf' && !f.name.toLowerCase().endsWith('.pdf'),
    )
    if (invalid.length > 0) {
      setUploadError(
        `Only PDF files are allowed. Invalid: ${invalid.map((f) => f.name).join(', ')}`,
      )
      return
    }
    onAddFiles(files)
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
        <div>
          <h2>Document Upload</h2>
          <p>Drag and drop or browse multiple bank statement PDFs. Encrypted PDFs will prompt for a PIN.</p>
        </div>
      </div>

      <div className="card">
        <label
          className={`upload-dropzone ${isDragging ? 'dragging' : ''}`}
          onDragOver={(e) => {
            e.preventDefault()
            setIsDragging(true)
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={(e) => {
            e.preventDefault()
            setIsDragging(false)
            processFiles(e.dataTransfer.files)
          }}
        >
          <input
            type="file"
            accept=".pdf,application/pdf"
            multiple
            onChange={(e) => {
              processFiles(e.target.files)
              e.target.value = ''
            }}
          />
          <UploadCloud size={38} className="upload-icon" />
          <span className="upload-title">Drop PDF bank statements here, or click to browse</span>
          <span className="upload-hint">Supports text-based, scanned (OCR), and PIN-protected PDFs • Max 20 MB per PDF</span>
        </label>
        {uploadError && <p className="error-banner">{uploadError}</p>}
      </div>

      <div className="card">
        <h3>Processing Queue ({documents.length})</h3>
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
                      {doc.encrypted ? ' • PIN Protected' : ''}
                    </span>
                  </div>
                  <div className="doc-actions">
                    <span className={`badge ${doc.status}`}>{doc.status.replace('_', ' ')}</span>
                    <button
                      type="button"
                      className="btn-secondary btn-sm"
                      onClick={() => onRemoveDocument(doc.id)}
                    >
                      <Trash2 size={14} /> Remove
                    </button>
                  </div>
                </div>

                {(doc.status === 'uploading' || doc.status === 'extracting') && (
                  <div className="progress-bar">
                    <div className="progress-fill progress-animated" />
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
                      placeholder="Enter PDF PIN / password"
                      value={passwords[doc.id] || ''}
                      onChange={(e) =>
                        setPasswords((prev) => ({ ...prev, [doc.id]: e.target.value }))
                      }
                    />
                    <button type="submit" className="btn-sm">
                      <Lock size={14} /> Unlock PDF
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
