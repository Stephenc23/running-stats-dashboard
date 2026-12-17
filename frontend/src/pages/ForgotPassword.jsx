import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import AuthPage from '../components/AuthPage'
import Field from '../components/Field'

export default function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [sent, setSent] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await api.post('/api/auth/forgot-password', { email })
      setSent(true)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthPage title={sent ? 'Check your email' : 'Forgot your password?'} error={error} onSubmit={handleSubmit}>
      {sent ? (
        <p role="status">
          If {email} has an account, a link to choose a new password is on its way. It works for one hour. Look in your
          spam folder if you can’t see it.
        </p>
      ) : (
        <>
          <p className="text-muted">We’ll email you a link to choose a new one.</p>
          <Field
            id="email"
            label="Email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            autoComplete="email"
          />
          <button type="submit" disabled={loading} className="btn w-full py-3">
            {loading ? 'Sending…' : 'Email me a link'}
          </button>
        </>
      )}
      <p><Link to="/login" className="link">Back to sign in</Link></p>
    </AuthPage>
  )
}
