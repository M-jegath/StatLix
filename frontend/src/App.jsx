import { useCallback, useEffect, useState } from 'react'
import Sidebar from './components/Sidebar'
import Dashboard from './components/Dashboard'
import DocumentManager from './components/DocumentManager'
import AiAssistant from './components/AiAssistant'
import TransactionsTable from './components/TransactionsTable'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

function App() {
  const [activeTab, setActiveTab] = useState('documents')
  const [backendStatus, setBackendStatus] = useState('checking')
  const [documents, setDocuments] = useState([])
  const [transactions, setTransactions] = useState([])
  const [messages, setMessages] = useState([
    {
      id: 'm-1',
      role: 'assistant',
      content:
        'Welcome to FinDoc AI! Upload your bank statement PDFs in Document Management, then ask me any question about your transactions.',
      sources: [],
    },
  ])
  const [isThinking, setIsThinking] = useState(false)

  const refreshTransactions = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/transactions?limit=500`)
      if (!res.ok) return
      const data = await res.json()
      const mapped = (data.transactions || []).map((tx) => ({
        ...tx,
        sourceFile: tx.source_file,
      }))
      setTransactions(mapped)
    } catch {
      // Backend may be starting up
    }
  }, [])

  useEffect(() => {
    fetch(`${API_BASE_URL}/health`)
      .then((res) => (res.ok ? res.json() : Promise.reject()))
      .then((data) => setBackendStatus(data.status === 'ok' ? 'ok' : 'error'))
      .catch(() => setBackendStatus('error'))

    fetch(`${API_BASE_URL}/api/documents`)
      .then((res) => (res.ok ? res.json() : Promise.reject()))
      .then((data) => setDocuments(data.documents || []))
      .catch(() => {})

    refreshTransactions()
  }, [refreshTransactions])

  const extractDocument = async (docId, password = null) => {
    setDocuments((prev) =>
      prev.map((d) => (d.id === docId ? { ...d, status: 'extracting', error: null } : d)),
    )
    try {
      const res = await fetch(`${API_BASE_URL}/api/documents/${docId}/extract`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(password ? { password } : {}),
      })
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.detail || 'Extraction failed')
      }
      setDocuments((prev) =>
        prev.map((d) => (d.id === docId ? { ...d, status: 'processed', error: null } : d)),
      )
      await refreshTransactions()
    } catch (err) {
      setDocuments((prev) =>
        prev.map((d) => (d.id === docId ? { ...d, status: 'error', error: err.message } : d)),
      )
    }
  }

  const handleAddFiles = async (files) => {
    const formData = new FormData()
    files.forEach((file) => formData.append('files', file))

    try {
      const res = await fetch(`${API_BASE_URL}/api/documents/upload`, {
        method: 'POST',
        body: formData,
      })
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.detail || 'Upload failed')
      }
      if (data.uploaded && data.uploaded.length > 0) {
        setDocuments((prev) => [...data.uploaded, ...prev])
        for (const doc of data.uploaded) {
          if (!doc.encrypted) {
            await extractDocument(doc.id)
          }
        }
      }
    } catch (err) {
      const errorDoc = {
        id: `err-${Date.now()}`,
        filename: files.map((f) => f.name).join(', '),
        size: files.reduce((s, f) => s + f.size, 0),
        encrypted: false,
        status: 'error',
        error: err.message || 'Upload failed',
      }
      setDocuments((prev) => [errorDoc, ...prev])
    }
  }

  const handleSubmitPassword = async (docId, password) => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/documents/${docId}/unlock`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ password }),
      })
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.detail || 'Incorrect password.')
      }
      setDocuments((prev) =>
        prev.map((doc) => (doc.id === docId ? data.document : doc)),
      )
      await extractDocument(docId, password)
    } catch (err) {
      setDocuments((prev) =>
        prev.map((doc) =>
          doc.id === docId ? { ...doc, error: err.message } : doc,
        ),
      )
    }
  }

  const handleRemoveDocument = async (docId) => {
    try {
      await fetch(`${API_BASE_URL}/api/documents/${docId}`, { method: 'DELETE' })
    } catch {
      // Remove locally even if it was a client-side error card
    }
    setDocuments((prev) => prev.filter((doc) => doc.id !== docId))
    await refreshTransactions()
  }

  const handleSendMessage = async (text) => {
    const userMsg = { id: `m-${Date.now()}`, role: 'user', content: text }
    setMessages((prev) => [...prev, userMsg])
    setIsThinking(true)

    try {
      const res = await fetch(`${API_BASE_URL}/api/qa/ask`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: text }),
      })
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.detail || 'Failed to get answer')
      }
      const reply = {
        id: `m-${Date.now() + 1}`,
        role: 'assistant',
        content: data.answer,
        sources: data.sources || [],
      }
      setMessages((prev) => [...prev, reply])
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `m-${Date.now() + 1}`,
          role: 'assistant',
          content: `Error: ${err.message}`,
          sources: [],
        },
      ])
    } finally {
      setIsThinking(false)
    }
  }

  const hasProcessedDocs = documents.some((d) => d.status === 'processed')

  return (
    <div className="app-shell">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        backendStatus={backendStatus}
        hasProcessedDocs={hasProcessedDocs}
      />
      <main className="main-content">
        {activeTab === 'dashboard' && (
          <Dashboard documents={documents} transactions={transactions} />
        )}
        {activeTab === 'documents' && (
          <DocumentManager
            documents={documents}
            onAddFiles={handleAddFiles}
            onSubmitPassword={handleSubmitPassword}
            onRemoveDocument={handleRemoveDocument}
          />
        )}
        {activeTab === 'assistant' && (
          <AiAssistant
            messages={messages}
            onSendMessage={handleSendMessage}
            isThinking={isThinking}
          />
        )}
        {activeTab === 'transactions' && (
          <TransactionsTable transactions={transactions} />
        )}
      </main>
    </div>
  )
}

export default App
