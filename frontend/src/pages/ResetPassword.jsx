import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, setToken } from '../api'
import AuthPage from '../components/AuthPage'
import Field from '../components/Field'

export default function ResetPassword() {
  const [token] = useState(() => window.location.hash.slice(1))
  const [password, setPassword] = useState('')
  const [done, setDone] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await api.post('/api/auth/reset-password', { token, password })
      setToken(null) // the old session ended with the old password
      setDone(true)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  if (done) {
    return (
      <AuthPage title="Password changed">
        <p role="status">You’ve been signed out everywhere. Sign in with your new password.</p>
        <Link to="/login" className="btn w-full py-3">Sign in</Link>
      </AuthPage>
    )
  }

  return (
    <AuthPage title="Choose a new password" error={error} onSubmit={handleSubmit}>
      <Field
        id="password"
        label="New password (8 characters or more)"
        type="password"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        required
        minLength={8}
        autoComplete="new-password"
      />
      <button type="submit" disabled={loading} className="btn w-full py-3">
        {loading ? 'Saving…' : 'Save password'}
      </button>
      <p><Link to="/forgot-password" className="link">Ask for a new link</Link></p>
    </AuthPage>
  )
}
