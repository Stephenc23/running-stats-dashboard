import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import { ErrorNotice } from './Notice'

export default function DeleteRun({ id }) {
  const navigate = useNavigate()
  const [asking, setAsking] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [error, setError] = useState('')

  const remove = async () => {
    setDeleting(true)
    setError('')
    try {
      await api.delete(`/api/runs/${id}`)
      navigate('/runs', { replace: true })
    } catch (err) {
      setError(err.message)
      setDeleting(false)
    }
  }

  if (!asking) {
    return <button onClick={() => setAsking(true)} className="link mt-6">Delete this run</button>
  }

  return (
    <div className="mt-6 pt-5 border-t border-ink space-y-4">
      <p className="max-w-prose">
        <strong>Delete this run for good?</strong> It comes off your totals and bests here. Garmin Connect keeps its own copy.
      </p>
      {error && <ErrorNotice>{error}</ErrorNotice>}
      <div className="flex items-center gap-6">
        <button onClick={remove} disabled={deleting} className="btn">Delete run</button>
        <button onClick={() => setAsking(false)} disabled={deleting} className="link" autoFocus>Keep it</button>
      </div>
    </div>
  )
}
