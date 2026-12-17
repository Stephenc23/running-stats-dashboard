import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, setToken } from '../api'
import AuthPage from '../components/AuthPage'
import Field from '../components/Field'

export default function Register() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await api.post('/api/auth/register', { email, password, full_name: fullName || null })
      const res = await api.post('/api/auth/login', { email, password })
      setToken(res.access_token)
      navigate('/')
    } catch (err) {
      setError(err.message || 'Registration failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthPage title="Create your account" error={error} onSubmit={handleSubmit}>
      <Field
        id="email"
        label="Email"
        type="email"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        required
        autoComplete="email"
      />
      <Field
        id="name"
        label="Full name (optional)"
        type="text"
        value={fullName}
        onChange={(e) => setFullName(e.target.value)}
        autoComplete="name"
      />
      <Field
        id="password"
        label="Password (8 characters or more)"
        type="password"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        required
        minLength={8}
        autoComplete="new-password"
      />
      <button type="submit" disabled={loading} className="btn w-full py-3">
        {loading ? 'Creating account…' : 'Create account'}
      </button>
      <p className="text-muted">
        Your runs show where you’ve been. <Link to="/privacy" className="link text-ink">See what we keep and who can see it</Link>.
      </p>
      <p className="text-muted">
        Already have an account? <Link to="/login" className="link text-ink">Sign in</Link>
      </p>
    </AuthPage>
  )
}
