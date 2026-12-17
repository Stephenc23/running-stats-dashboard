import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, setToken } from '../api'
import AuthPage from '../components/AuthPage'
import Field from '../components/Field'

export default function Login() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const res = await api.post('/api/auth/login', { email, password })
      setToken(res.access_token)
      navigate('/')
    } catch (err) {
      setError(err.message || 'Login failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthPage title="Sign in" error={error} onSubmit={handleSubmit}>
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
        id="password"
        label="Password"
        type="password"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        required
        autoComplete="current-password"
      />
      <button type="submit" disabled={loading} className="btn w-full py-3">
        {loading ? 'Signing in…' : 'Sign in'}
      </button>
      <p><Link to="/forgot-password" className="link">Forgot your password?</Link></p>
      <p className="text-muted">
        New here? <Link to="/register" className="link text-ink">Create an account</Link>
      </p>
    </AuthPage>
  )
}
