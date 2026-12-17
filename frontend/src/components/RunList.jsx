import { Link } from 'react-router-dom'
import { formatKm, formatPace, formatTime } from '../format'

const formatDate = (iso) =>
  new Date(iso).toLocaleDateString(undefined, { weekday: 'short', month: 'short', day: 'numeric' })

export default function RunList({ runs }) {
  return (
    <ul className="border-t border-ink">
      {runs.map((run) => (
        <li key={run.id} className="border-b border-line">
          <Link
            to={`/runs/${run.id}`}
            className="group grid grid-cols-[minmax(0,1fr)_auto] sm:grid-cols-[6.5rem_minmax(0,1fr)_5.5rem_4.5rem_5.5rem] gap-x-4 gap-y-0.5 py-3.5 items-baseline tabular-nums"
          >
            <span className="order-3 sm:order-none text-sm text-muted">{formatDate(run.started_at)}</span>
            <span className="order-1 sm:order-none font-semibold truncate group-hover:underline underline-offset-4 decoration-2 decoration-track">
              {run.title || `Run ${run.id}`}
            </span>
            <span className="order-2 sm:order-none font-semibold text-right">{formatKm(run.distance_km)}</span>
            <span className="hidden sm:block text-right text-muted">{formatTime(run.duration_seconds)}</span>
            <span className="order-4 sm:order-none text-sm sm:text-base text-right text-muted">{formatPace(run.avg_pace_min_per_km)}</span>
          </Link>
        </li>
      ))}
    </ul>
  )
}
