import { useState } from 'react'
import { TrendingUp, LogIn, UserPlus } from 'lucide-react'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export default function AuthPage({ onAuthSuccess }) {
  const [mode, setMode] = useState('login') // 'login' | 'register'
  const [showForgot, setShowForgot] = useState(false)
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [phone, setPhone] = useState('')
  const [password, setPassword] = useState('')
  const [resetEmail, setResetEmail] = useState('')
  const [phoneLast4, setPhoneLast4] = useState('')
  const [resetCode, setResetCode] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [otpSent, setOtpSent] = useState(false)
  const [error, setError] = useState(null)
  const [info, setInfo] = useState(null)
  const [loading, setLoading] = useState(false)

  const handleLogin = async (e) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const res = await fetch(`${API_BASE_URL}/api/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Login failed')
      onAuthSuccess(data.user)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleRegister = async (e) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const res = await fetch(`${API_BASE_URL}/api/auth/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, email, phone, password }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Registration failed')
      onAuthSuccess(data.user)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleSendOtp = async (e) => {
    e.preventDefault()
    setError(null)
    setInfo(null)
    setLoading(true)
    try {
      const res = await fetch(`${API_BASE_URL}/api/auth/forgot-password`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: resetEmail, phone_last4: phoneLast4 }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Could not send OTP')
      setOtpSent(true)
      setInfo(data.message)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleVerifyAndReset = async (e) => {
    e.preventDefault()
    setError(null)
    setInfo(null)
    setLoading(true)
    try {
      const res = await fetch(`${API_BASE_URL}/api/auth/reset-password`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: resetEmail, code: resetCode, new_password: newPassword }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'OTP verification failed')
      setInfo(data.message)
      setOtpSent(false)
      setShowForgot(false)
      setResetCode('')
      setNewPassword('')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-wrapper">
      <div className="auth-card card">
        <div className="auth-brand">
          <div className="brand-icon">
            <TrendingUp size={22} />
          </div>
          <h2>Statlix</h2>
        </div>

        {!showForgot && (
          <div className="auth-tabs" style={{ gridTemplateColumns: 'repeat(2, 1fr)' }}>
            <button
              type="button"
              className={mode === 'login' ? '' : 'btn-secondary'}
              onClick={() => { setMode('login'); setError(null); setInfo(null) }}
            >
              <LogIn size={15} /> Login
            </button>
            <button
              type="button"
              className={mode === 'register' ? '' : 'btn-secondary'}
              onClick={() => { setMode('register'); setShowForgot(false); setError(null); setInfo(null) }}
            >
              <UserPlus size={15} /> Register
            </button>
          </div>
        )}

        {error && <p className="error-banner">{error}</p>}
        {info && <p className="info-banner">{info}</p>}

        {showForgot ? (
          <div>
            {!otpSent ? (
              <form className="auth-form" onSubmit={handleSendOtp}>
                <input
                  type="email"
                  placeholder="Enter your registered email"
                  value={resetEmail}
                  onChange={(e) => setResetEmail(e.target.value)}
                  required
                />
                <input
                  type="text"
                  placeholder="Last 4 digits of mobile number"
                  maxLength={4}
                  minLength={4}
                  value={phoneLast4}
                  onChange={(e) => setPhoneLast4(e.target.value)}
                  required
                />
                <button type="submit" disabled={loading}>
                  {loading ? 'Verifying...' : 'Verify & Generate OTP'}
                </button>
              </form>
            ) : (
              <form className="auth-form" onSubmit={handleVerifyAndReset}>
                <input
                  type="text"
                  placeholder="Enter 6-digit OTP"
                  value={resetCode}
                  onChange={(e) => setResetCode(e.target.value)}
                  required
                />
                <input
                  type="password"
                  placeholder="New password (min 6 characters)"
                  minLength={6}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  required
                />
                <button type="submit" disabled={loading}>
                  {loading ? 'Verifying...' : 'Verify OTP & Change Password'}
                </button>
              </form>
            )}
            <div style={{ marginTop: '0.75rem', textAlign: 'center' }}>
              <button
                type="button"
                className="btn-secondary btn-sm"
                onClick={() => {
                  setShowForgot(false)
                  setOtpSent(false)
                  setError(null)
                  setInfo(null)
                }}
              >
                Back to Login
              </button>
            </div>
          </div>
        ) : mode === 'login' && (
          <>
            <form className="auth-form" onSubmit={handleLogin}>
              <input
                type="email"
                placeholder="Email address"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
              <input
                type="password"
                placeholder="Password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
              <button type="submit" disabled={loading}>
                {loading ? 'Signing in...' : 'Login'}
              </button>
            </form>

            <div style={{ marginTop: '0.75rem', textAlign: 'center' }}>
              <button
                type="button"
                className="btn-secondary btn-sm"
                onClick={() => {
                  setShowForgot(true)
                  setError(null)
                  setInfo(null)
                }}
              >
                Forgot Password?
              </button>
            </div>
          </>
        )}

        {mode === 'register' && (
          <form className="auth-form" onSubmit={handleRegister}>
            <input
              type="text"
              placeholder="Full Name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
            <input
              type="email"
              placeholder="Email address"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
            <input
              type="tel"
              placeholder="Mobile number"
              minLength={4}
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              required
            />
            <input
              type="password"
              placeholder="Password (min 6 characters)"
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
            <button type="submit" disabled={loading}>
              {loading ? 'Creating account...' : 'Create Account'}
            </button>
          </form>
        )}
      </div>
    </div>
  )
}
