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
  const [opening, setOpening] = useState(false)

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

  const openDemo = async () => {
    setError('')
    setOpening(true)
    try {
      const res = await api.post('/api/auth/demo')
      setToken(res.access_token, true)
      navigate('/')
    } catch (err) {
      setError(err.message)
      setOpening(false)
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
      <button type="submit" disabled={loading || opening} className="btn w-full py-3">
        {loading ? 'Signing in…' : 'Sign in'}
      </button>
      <p><Link to="/forgot-password" className="link">Forgot your password?</Link></p>
      <p className="text-muted">
        New here? <Link to="/register" className="link text-ink">Create an account</Link>
      </p>
      <div className="pt-5 border-t border-line space-y-3">
        <p>Just looking? Open a demo with made-up runs. No account needed.</p>
        <button
          type="button"
          onClick={openDemo}
          disabled={loading || opening}
          className="btn w-full py-3 bg-white text-ink border border-[#8a9095] hover:bg-white hover:border-ink"
        >
          {opening ? 'Opening the demo…' : 'Try the demo'}
        </button>
        <p role="status" className="text-muted empty:hidden">
          {opening && 'This can take a minute if nobody has visited for a while.'}
        </p>
      </div>
    </AuthPage>
  )
}
