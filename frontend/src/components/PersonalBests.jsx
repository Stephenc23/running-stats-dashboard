import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { formatKm, formatTime } from '../format'

const NAMES = { 1000: '1K', 5000: '5K', 10000: '10K', 21097.5: 'Half marathon' }
const formatDate = (iso) => new Date(iso).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })

const isNew = (iso) => Date.now() - new Date(iso) < 7 * 24 * 60 * 60 * 1000
const New = () => <span className="ml-2 font-semibold text-track">New</span>

/** Older runs are measured a few at a time, so this can keep improving after the first answer. */
export function useBests(version) {
  const [state, setState] = useState({})

  useEffect(() => {
    let stale = false
    const load = async () => {
      let data
      do {
        data = await api.get('/api/runs/bests')
        if (stale) return
        setState({ data })
      } while (data.waiting > 0)
    }
    load().catch((err) => !stale && setState({ error: err.message }))
    return () => { stale = true }
  }, [version])

  return state
}

export default function PersonalBests({ data, error }) {
  if (error) return <p className="wrap pt-10 text-muted">Couldn’t load your personal bests. {error}</p>
  if (!data?.longest) return null

  // Outdoor times come first. A treadmill time sits under them, as its distance is only an estimate.
  const items = [...new Set(data.bests.map((b) => b.distance_m))].map((distance) => {
    const [best, indoor] = data.bests.filter((b) => b.distance_m === distance)
    return {
      name: best.treadmill ? `${NAMES[distance]}, treadmill` : NAMES[distance],
      value: formatTime(best.seconds),
      run: best.run_id,
      date: best.started_at,
      indoor,
    }
  })
  items.push({
    name: 'Longest run',
    value: formatKm(data.longest.distance_km, 1),
    run: data.longest.id,
    date: data.longest.started_at,
  })

  return (
    <section className="wrap pt-10 sm:pt-14">
      <h2 className="text-xl font-bold">Personal bests</h2>
      <p className="text-muted mt-1 mb-4">Your fastest stretch inside any run. Time paused on your watch isn’t counted.
        {items.some((item) => isNew(item.date)) && ' The ones in red are from the last 7 days.'}
      </p>
      <ul className="border-t border-ink pt-5 flex flex-wrap gap-x-12 gap-y-8 sm:justify-between">
        {items.map((item) => (
          <li key={item.name}>
            <Link to={`/runs/${item.run}`} className="group block">
              <span className="text-muted">{item.name}</span>
              {isNew(item.date) && <New />}
              <span className={`block figure text-4xl sm:text-5xl my-2 ${isNew(item.date) ? 'text-track' : ''}`}>{item.value}</span>
              <span className="link text-sm group-hover:decoration-ink">{formatDate(item.date)}</span>
            </Link>
            {item.indoor && (
              <p className="mt-1 text-sm text-muted">
                Treadmill{' '}
                <Link
                  to={`/runs/${item.indoor.run_id}`}
                  title={formatDate(item.indoor.started_at)}
                  className="link inline-block py-2 text-ink tabular-nums"
                >
                  {formatTime(item.indoor.seconds)}
                </Link>
                {isNew(item.indoor.started_at) && <New />}
              </p>
            )}
          </li>
        ))}
      </ul>
      {data.waiting > 0 && (
        <p role="status" className="mt-5 text-muted">Still checking {data.waiting} older runs, so these may improve.</p>
      )}
    </section>
  )
}
