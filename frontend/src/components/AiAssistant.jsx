import { Lock } from 'lucide-react'

export default function AiAssistant() {
  return (
    <section className="page-section">
      <div className="section-header">
        <div>
          <h2>AI Assistant</h2>
          <p>Upgrade in progress.</p>
        </div>
      </div>

      <div className="card" style={{ textAlign: 'center', padding: '3rem 1.5rem' }}>
        <Lock size={36} style={{ color: '#635BDB', marginBottom: '0.75rem' }} />
        <h3>AI Assistant is Currently Locked</h3>
        <p className="muted" style={{ maxWidth: 460, margin: '0.5rem auto 0' }}>
          We are upgrading the AI Assistant for higher accuracy. In the meantime, you can
          use <strong>Overview</strong>, <strong>Transaction Explorer</strong>, and{' '}
          <strong>Analytics</strong>.
        </p>
      </div>
    </section>
  )
}
