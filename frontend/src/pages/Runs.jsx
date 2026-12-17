import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { ErrorNotice, PageStatus } from '../components/Notice'
import RunList from '../components/RunList'

const PAGE = 50

const formatMonth = (iso) => new Date(iso).toLocaleDateString(undefined, { month: 'long', year: 'numeric' })

export default function Runs() {
  const [runs, setRuns] = useState(null)
  const [hasMore, setHasMore] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const load = useCallback((offset) => {
    setLoading(true)
    setError('')
    api.get(`/api/runs?limit=${PAGE}&offset=${offset}`)
      .then((page) => {
        setRuns((shown) => (offset ? [...shown, ...page] : page))
        setHasMore(page.length === PAGE)
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => load(0), [load])

  if (!runs) return <PageStatus error={error} />

  // Runs arrive newest first, so each month's runs are already together.
  const months = new Map()
  for (const run of runs) {
    const month = formatMonth(run.started_at)
    months.set(month, [...(months.get(month) || []), run])
  }

  return (
    <div className="page">
      <h1 className="title">Runs</h1>
      {runs.length === 0 && (
        <p className="mt-3 text-lg text-muted">
          Nothing here yet. <Link to="/add" className="link text-ink">Add your first runs</Link>
        </p>
      )}
      {[...months].map(([month, monthRuns]) => (
        <section key={month} className="mt-10">
          <h2 className="text-xl font-bold mb-4">{month}</h2>
          <RunList runs={monthRuns} />
        </section>
      ))}
      {error && <div className="mt-8"><ErrorNotice>{error}</ErrorNotice></div>}
      {hasMore && (
        <button onClick={() => load(runs.length)} disabled={loading} className="btn mt-8">
          {loading ? 'Loading…' : 'Show older runs'}
        </button>
      )}
    </div>
  )
}
