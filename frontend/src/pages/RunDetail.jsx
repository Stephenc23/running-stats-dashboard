import { Link, useParams } from 'react-router-dom'
import DeleteRun from '../components/DeleteRun'
import { PageStatus } from '../components/Notice'
import Route from '../components/Route'
import RunTitle from '../components/RunTitle'
import Splits from '../components/Splits'
import { formatNumber, formatPace, formatTime } from '../format'
import useApi from '../useApi'

export default function RunDetail() {
  const { id } = useParams()
  const { data: run, error } = useApi(`/api/runs/${id}`)

  if (!run) return <PageStatus error={error} />

  const figures = [
    ['Time', formatTime(run.duration_seconds)],
    ['Pace', formatPace(run.avg_pace_min_per_km)],
    ['Climbing', run.elevation_gain_m == null ? '—' : `${formatNumber(run.elevation_gain_m)} m`],
  ]

  return (
    <div className="page">
      <RunTitle key={run.id} run={run} />
      <p className="mt-2 text-muted">
        {new Date(run.started_at).toLocaleString(undefined, { dateStyle: 'full', timeStyle: 'short' })}
        {run.treadmill && ', on a treadmill'}
      </p>
      <div className="mt-10 mb-10 flex flex-wrap items-end justify-between gap-x-14 gap-y-8">
        <p className="figure text-8xl sm:text-9xl tracking-tight">
          {run.distance_km == null ? '—' : run.distance_km.toFixed(2)}
          <span className="text-4xl sm:text-5xl ml-2 tracking-normal">km</span>
        </p>
        <dl className="grid grid-cols-3 gap-x-6 sm:gap-x-10 border-t border-ink pt-4 w-full sm:w-auto">
          {figures.map(([label, value]) => (
            <div key={label}>
              <dt className="text-muted">{label}</dt>
              <dd className="figure text-2xl sm:text-3xl mt-1.5 whitespace-nowrap">{value}</dd>
            </div>
          ))}
        </dl>
      </div>
      <Route points={run.points} />

      {run.splits.length > 0 && (
        <section className="mt-14">
          <h2 className="text-xl font-bold">Kilometre splits</h2>
          <p className="text-muted mt-1 mb-4">A longer bar is faster. The fastest full kilometre is in red.
            {run.treadmill && ' Treadmill distance is your watch’s estimate.'}
          </p>
          <Splits splits={run.splits} />
        </section>
      )}

      <p className="mt-8 flex flex-wrap justify-between gap-4 text-muted">
        <Link to="/runs" className="link text-ink">All runs</Link>
        {run.source_file && <span className="break-all">From {run.source_file}</span>}
      </p>
      <DeleteRun id={run.id} />
    </div>
  )
}
