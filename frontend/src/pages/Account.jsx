import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, setToken } from '../api'
import Field from '../components/Field'
import { ErrorNotice, PageStatus } from '../components/Notice'
import useApi from '../useApi'

export default function Account() {
  const navigate = useNavigate()
  const { data: account, error: loadError } = useApi('/api/account')
  const [asking, setAsking] = useState(false)
  const [password, setPassword] = useState('')
  const [deleting, setDeleting] = useState(false)
  const [error, setError] = useState('')

  if (!account) return <PageStatus error={loadError} />

  const remove = async (e) => {
    e.preventDefault()
    setDeleting(true)
    setError('')
    try {
      await api.post('/api/account/delete', { password })
      setToken(null)
      navigate('/register', { replace: true })
    } catch (err) {
      setError(err.message)
      setDeleting(false)
    }
  }

  return (
    <div className="page">
      <h1 className="title">Your account</h1>
      <p className="mt-3 text-lg text-muted break-words">Signed in as {account.email}</p>

      <section className="mt-12 border-t border-ink pt-5 max-w-prose">
        <h2 className="text-xl font-bold">Delete your account</h2>
        <p className="mt-2">
          This removes your account, every run and your saved Garmin key from this site. It can’t be undone. Your runs in
          Garmin Connect stay as they are.
        </p>
        {asking ? (
          <form onSubmit={remove} className="mt-5 max-w-sm space-y-5">
            <Field
              id="password"
              label="Type your password to confirm"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              autoFocus
              autoComplete="current-password"
            />
            {error && <ErrorNotice>{error}</ErrorNotice>}
            <div className="flex items-center gap-6">
              <button type="submit" disabled={deleting || !password} className="btn">Delete everything</button>
              <button type="button" onClick={() => { setAsking(false); setPassword(''); setError('') }} className="link">
                Keep my account
              </button>
            </div>
          </form>
        ) : (
          <button onClick={() => setAsking(true)} className="link mt-5">Delete my account</button>
        )}
      </section>
    </div>
  )
}
