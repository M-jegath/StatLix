import { useState } from 'react'

const SUGGESTED_QUESTIONS = [
  'What are the total credit and debit amounts?',
  'Show transactions above 50,000',
  'Summarize my recent transactions',
]

function renderInline(text) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g)
  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return <strong key={idx}>{part.slice(2, -2)}</strong>
    }
    return <span key={idx}>{part}</span>
  })
}

function FormattedMessage({ content }) {
  const lines = (content || '').split('\n')
  const blocks = []
  let i = 0

  while (i < lines.length) {
    const line = lines[i].trim()
    if (!line) {
      i++
      continue
    }

    // Markdown table block
    if (line.startsWith('|') && line.endsWith('|')) {
      const tableLines = []
      while (i < lines.length && lines[i].trim().startsWith('|')) {
        tableLines.push(lines[i].trim())
        i++
      }
      const rows = tableLines
        .filter((l) => !/^\|[\s\-:|]+\|$/.test(l))
        .map((l) =>
          l
            .slice(1, -1)
            .split('|')
            .map((cell) => cell.trim()),
        )

      if (rows.length > 0) {
        blocks.push({ type: 'table', headers: rows[0], rows: rows.slice(1) })
      }
      continue
    }

    // Bullet list block
    if (line.startsWith('- ') || line.startsWith('* ')) {
      const items = []
      while (
        i < lines.length &&
        (lines[i].trim().startsWith('- ') || lines[i].trim().startsWith('* '))
      ) {
        items.push(lines[i].trim().slice(2))
        i++
      }
      blocks.push({ type: 'list', items })
      continue
    }

    blocks.push({ type: 'paragraph', text: line })
    i++
  }

  return (
    <div className="chat-formatted">
      {blocks.map((block, idx) => {
        if (block.type === 'table') {
          return (
            <div key={idx} className="table-wrapper">
              <table className="chat-table">
                <thead>
                  <tr>
                    {block.headers.map((h, hIdx) => (
                      <th key={hIdx}>{renderInline(h)}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {block.rows.map((row, rIdx) => (
                    <tr key={rIdx}>
                      {row.map((cell, cIdx) => (
                        <td key={cIdx}>{renderInline(cell)}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        }
        if (block.type === 'list') {
          return (
            <ul key={idx} className="chat-list">
              {block.items.map((item, lIdx) => (
                <li key={lIdx}>{renderInline(item)}</li>
              ))}
            </ul>
          )
        }
        return (
          <p key={idx} className="chat-paragraph">
            {renderInline(block.text)}
          </p>
        )
      })}
    </div>
  )
}

export default function AiAssistant({ messages, onSendMessage, isThinking }) {
  const [input, setInput] = useState('')

  const handleSubmit = (event) => {
    event.preventDefault()
    const trimmed = input.trim()
    if (!trimmed || isThinking) return
    onSendMessage(trimmed)
    setInput('')
  }

  return (
    <section className="page-section">
      <div className="section-header">
        <h2>AI Assistant</h2>
        <p>Ask natural-language questions across your uploaded bank statements.</p>
      </div>

      <div className="card chat-card">
        <div className="chat-messages">
          {messages.map((msg) => (
            <div key={msg.id} className={`chat-bubble ${msg.role}`}>
              <div className="chat-role">{msg.role === 'user' ? 'You' : 'FinDoc AI'}</div>
              {msg.role === 'user' ? (
                <p>{msg.content}</p>
              ) : (
                <FormattedMessage content={msg.content} />
              )}
            </div>
          ))}
          {isThinking && (
            <div className="chat-bubble assistant">
              <div className="chat-role">FinDoc AI</div>
              <p className="muted">Analyzing statements...</p>
            </div>
          )}
        </div>

        <form className="chat-form" onSubmit={handleSubmit}>
          <input
            type="text"
            placeholder="e.g., How much money was transferred to Rajesh?"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={isThinking}
          />
          <button type="submit" disabled={isThinking || !input.trim()}>
            Send
          </button>
        </form>
        <div className="export-actions" style={{ marginTop: '0.6rem' }}>
          {SUGGESTED_QUESTIONS.map((q) => (
            <button
              key={q}
              type="button"
              className="btn-secondary btn-sm"
              disabled={isThinking}
              onClick={() => onSendMessage(q)}
            >
              {q}
            </button>
          ))}
        </div>
      </div>
    </section>
  )
}
