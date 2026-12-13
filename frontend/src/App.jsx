import { useCallback, useEffect, useState } from 'react'
import { AnimatePresence, motion, MotionConfig } from 'framer-motion'
import { Sun, Moon, LogOut, TrendingUp } from 'lucide-react'
import AuthPage from './components/AuthPage'
import Sidebar from './components/Sidebar'
import Dashboard from './components/Dashboard'
import DocumentManager from './components/DocumentManager'
import MyDocuments from './components/MyDocuments'
import AiAssistant from './components/AiAssistant'
import TransactionsTable from './components/TransactionsTable'
import Analytics from './components/Analytics'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

function App() {
  const [showSplash, setShowSplash] = useState(true)
  const [user, setUser] = useState(null)
  const [activeTab, setActiveTab] = useState('upload')
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [theme, setTheme] = useState(() => localStorage.getItem('statlix-theme') || 'light')
  const [backendStatus, setBackendStatus] = useState('checking')
  const [documents, setDocuments] = useState([])
  const [transactions, setTransactions] = useState([])
  const [messages, setMessages] = useState([
    {
      id: 'm-1',
      role: 'assistant',
      content:
        'Welcome to FinDoc AI! Upload your bank statement PDFs in Document Upload, then ask me any question about your transactions.',
      sources: [],
    },
  ])
  const [isThinking, setIsThinking] = useState(false)

  const userHeaders = user ? { 'X-User-Id': user.id } : {}

  const refreshTransactions = useCallback(async () => {
    if (!user) return
    try {
      const res = await fetch(`${API_BASE_URL}/api/transactions`, {
        headers: { 'X-User-Id': user.id },
      })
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
  }, [user])

  useEffect(() => {
    const timer = setTimeout(() => setShowSplash(false), 3000)
    return () => clearTimeout(timer)
  }, [])

  useEffect(() => {
    fetch(`${API_BASE_URL}/health`)
      .then((res) => (res.ok ? res.json() : Promise.reject()))
      .then((data) => setBackendStatus(data.status === 'ok' ? 'ok' : 'error'))
      .catch(() => setBackendStatus('error'))

    if (!user) return

    fetch(`${API_BASE_URL}/api/documents`, { headers: { 'X-User-Id': user.id } })
      .then((res) => (res.ok ? res.json() : Promise.reject()))
      .then((data) => {
        const docs = data.documents || []
        setDocuments(docs)
        if (docs.some((d) => d.status === 'processed')) {
          setActiveTab('overview')
        }
      })
      .catch(() => {})

    refreshTransactions()
  }, [refreshTransactions, user])

  const extractDocument = async (docId, password = null) => {
    setDocuments((prev) =>
      prev.map((d) => (d.id === docId ? { ...d, status: 'extracting', error: null } : d)),
    )
    try {
      const res = await fetch(`${API_BASE_URL}/api/documents/${docId}/extract`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', ...userHeaders },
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
        headers: userHeaders,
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
        headers: { 'Content-Type': 'application/json', ...userHeaders },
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

  const toggleTheme = () => {
    setTheme((prev) => {
      const next = prev === 'light' ? 'dark' : 'light'
      localStorage.setItem('statlix-theme', next)
      return next
    })
  }

  const handleAuthSuccess = (loggedInUser) => {
    setUser(loggedInUser)
    setDocuments([])
    setTransactions([])
  }

  const handleLogout = () => {
    setUser(null)
    setDocuments([])
    setTransactions([])
    setActiveTab('upload')
  }

  if (showSplash) {
    return (
      <MotionConfig reducedMotion="user">
        <div className="splash-screen">
          <motion.div
            className="splash-content"
            initial={{ opacity: 0, scale: 0.85 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
          >
            <motion.div
              className="splash-logo"
              initial={{ rotate: -15, scale: 0.7 }}
              animate={{ rotate: 0, scale: 1 }}
              transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
            >
              <TrendingUp size={38} />
            </motion.div>
            <motion.h1
              className="splash-title"
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2, duration: 0.45 }}
            >
              Statlix
            </motion.h1>
            <motion.div
              className="splash-bar"
              initial={{ scaleX: 0 }}
              animate={{ scaleX: 1 }}
              transition={{ delay: 0.35, duration: 2.4, ease: 'easeInOut' }}
            />
          </motion.div>
        </div>
      </MotionConfig>
    )
  }

  if (!user) {
    return <AuthPage onAuthSuccess={handleAuthSuccess} />
  }

  return (
    <MotionConfig reducedMotion="user">
      <div className="app-shell" data-theme={theme}>
        <Sidebar
          activeTab={activeTab}
          onSelectTab={setActiveTab}
          backendStatus={backendStatus}
          hasProcessedDocs={hasProcessedDocs}
          collapsed={sidebarCollapsed}
          onToggleCollapse={() => setSidebarCollapsed((c) => !c)}
        />
        <main className="main-content">
          <div className="top-bar" style={{ gap: '0.6rem', alignItems: 'center' }}>
            <span className="muted" style={{ fontSize: '0.85rem', marginRight: 'auto' }}>
              Signed in as <strong>{user.name}</strong>
            </span>
            <button
              type="button"
              className="theme-toggle-btn"
              onClick={toggleTheme}
              aria-label="Toggle dark/light theme"
            >
              {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
              <span>{theme === 'dark' ? 'Light Mode' : 'Dark Mode'}</span>
            </button>
            <button
              type="button"
              className="theme-toggle-btn"
              onClick={handleLogout}
              aria-label="Logout"
            >
              <LogOut size={16} />
              <span>Logout</span>
            </button>
          </div>
          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -6 }}
              transition={{ duration: 0.18 }}
            >
              {activeTab === 'overview' && (
                <Dashboard
                  documents={documents}
                  transactions={transactions}
                  onNavigate={setActiveTab}
                />
              )}
              {activeTab === 'upload' && (
                <DocumentManager
                  documents={documents}
                  onAddFiles={handleAddFiles}
                  onSubmitPassword={handleSubmitPassword}
                  onRemoveDocument={handleRemoveDocument}
                />
              )}
              {activeTab === 'documents' && (
                <MyDocuments
                  documents={documents}
                  transactions={transactions}
                  onRemoveDocument={handleRemoveDocument}
                  onViewTransactions={() => setActiveTab('transactions')}
                />
              )}
              {activeTab === 'transactions' && (
                <TransactionsTable transactions={transactions} />
              )}
              {activeTab === 'assistant' && (
                <AiAssistant
                  messages={messages}
                  onSendMessage={handleSendMessage}
                  isThinking={isThinking}
                />
              )}
              {activeTab === 'analytics' && (
                <Analytics transactions={transactions} />
              )}
            </motion.div>
          </AnimatePresence>
          <footer className="watermark-footer">JEGATH M • 2026</footer>
        </main>
      </div>
    </MotionConfig>
  )
}

export default App
