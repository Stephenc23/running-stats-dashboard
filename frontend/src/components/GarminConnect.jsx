import { useEffect, useState } from 'react'
import { api } from '../api'
import { formatWhen } from '../format'
import { syncGarmin } from '../garmin'
import useApi from '../useApi'
import Field from './Field'
import { ErrorNotice } from './Notice'

const runs = (n) => `${n} ${n === 1 ? 'run' : 'runs'}`

export default function GarminConnect() {
  const loaded = useApi('/api/garmin')
  const [changed, setChanged] = useState(null)
  const [key, setKey] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  const attempt = async (action) => {
    setBusy(true)
    setError('')
    setMessage('')
    try {
      await action()
    } catch (err) {
      setMessage('')
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const sync = async () => {
    const added = await syncGarmin((n) => setMessage(n ? `Importing, ${runs(n)} added so far…` : 'Looking for runs…'))
    const latest = await api.get('/api/garmin')
    setChanged(latest)
    const waiting = new Date(latest.retry_at) > Date.now()
    setMessage(added ? `${runs(added)} added.` : waiting ? '' : 'You’re up to date.')
  }

  const status = changed || loaded.data
  const retryAt = status?.connected && new Date(status.retry_at) > Date.now() ? status.retry_at : null

  // Carry on by itself once the wait is over, if this page is still open.
  useEffect(() => {
    if (!retryAt) return
    const timer = setTimeout(() => attempt(sync), new Date(retryAt) - Date.now() + 1000)
    return () => clearTimeout(timer)
  }, [retryAt])

  if (!status) return loaded.error ? <ErrorNotice>{loaded.error}</ErrorNotice> : <p className="text-muted">Loading…</p>

  if (!status.available && !status.connected) {
    return (
      <p className="max-w-prose">
        Garmin isn’t letting this site connect right now. You can still add a run: open it on{' '}
        <a href="https://connect.garmin.com/" target="_blank" rel="noreferrer" className="link">Garmin Connect</a> in a
        browser, choose Export to GPX, and upload the file below.
      </p>
    )
  }

  const connect = (e) => {
    e.preventDefault()
    attempt(async () => {
      setChanged(await api.put('/api/garmin', { api_key: key }))
      setKey('')
      await sync()
    })
  }

  const disconnect = () =>
    attempt(async () => {
      await api.delete('/api/garmin')
      setChanged({ available: true, connected: false })
    })

  return (
    <div className="space-y-5">
      {status.connected ? (
        <>
          <p className="max-w-prose">
            Garmin is connected. New runs are added each time you open the dashboard.
            {status.synced_at && <span className="text-muted"> Last checked {formatWhen(status.synced_at)}.</span>}
          </p>
          {retryAt && (
            <p className="max-w-prose">
              <strong>Garmin only allows so many requests at a time.</strong> Your runs so far are saved, and the rest can
              carry on after {formatWhen(retryAt)}. Leave this page open, or open the dashboard after that.
            </p>
          )}
          <div className="flex flex-wrap items-center gap-6">
            <button onClick={() => attempt(sync)} disabled={busy || !!retryAt} className="btn">
              {status.synced_at ? 'Check for new runs' : 'Continue import'}
            </button>
            <button onClick={disconnect} disabled={busy} className="link disabled:opacity-40">Disconnect</button>
          </div>
        </>
      ) : (
        <>
          <p className="max-w-prose">
            Your past runs are imported once, and new ones are added by themselves after that.
          </p>
          <ol className="list-decimal pl-5 space-y-2 max-w-prose">
            <li>
              Open{' '}
              <a href="https://connect.garmin.com/app/settings/personalApiToken" target="_blank" rel="noreferrer" className="link">
                Personal API Key in Garmin Connect
              </a>{' '}
              and sign in.
            </li>
            <li>Choose Create Key, and pick one year so you rarely have to do this again.</li>
            <li>Copy the key and paste it here. Garmin shows it only once.</li>
          </ol>
          <form onSubmit={connect} className="max-w-md space-y-5">
            <Field
              id="garmin-key"
              label="Garmin key"
              type="password"
              value={key}
              onChange={(e) => setKey(e.target.value)}
              required
              autoComplete="off"
            />
            <button type="submit" disabled={busy || !key.trim()} className="btn">Connect Garmin</button>
          </form>
        </>
      )}
      <p role="status" className="font-medium empty:hidden">{message}</p>
      {error && <ErrorNotice>{error}</ErrorNotice>}
    </div>
  )
}
