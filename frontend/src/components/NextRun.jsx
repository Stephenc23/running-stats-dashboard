import { Link } from 'react-router-dom'
import { formatKm, formatPaceRange } from '../format'

/** One line of training advice. The Training page explains it. */
export default function NextRun({ next }) {
  if (!next) return null
  const targets = [
    next.distance_km && formatKm(next.distance_km, next.distance_km % 1 ? 1 : 0),
    next.pace_from && formatPaceRange(next.pace_from, next.pace_to),
    next.minutes && `about ${next.minutes} min`,
  ].filter(Boolean)

  return (
    <section className="wrap pt-10 sm:pt-14">
      <div className="flex items-baseline justify-between">
        <h2 className="text-xl font-bold">{next.kind === 'rest' ? 'Today' : 'Your next run'}</h2>
        <Link to="/recommendations" className="link inline-block py-2 -my-2">See why</Link>
      </div>
      <div className="mt-4 pt-5 border-t border-ink flex flex-wrap items-baseline gap-x-6 gap-y-2">
        <p className="figure text-4xl sm:text-5xl">{next.title}</p>
        <p className="text-lg">{targets.join(', ') || next.detail}</p>
      </div>
    </section>
  )
}
