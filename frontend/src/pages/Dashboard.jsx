import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ErrorNotice, Loading, PageStatus } from '../components/Notice'
import NextRun from '../components/NextRun'
import PersonalBests, { useBests } from '../components/PersonalBests'
import RunList from '../components/RunList'
import WeeklyDistance from '../components/WeeklyDistance'
import { formatKm, formatNumber, formatPace, formatWhen } from '../format'
import { syncIfDue } from '../garmin'
import useApi from '../useApi'

function formatHours(seconds) {
  const minutes = Math.round(seconds / 60)
  return minutes < 60 ? `${minutes} min` : `${Math.floor(minutes / 60)} h ${minutes % 60} min`
}

const isWaiting = (garmin) => new Date(garmin?.retry_at) > Date.now()

function garminNote(garmin, sync) {
  if (sync.busy) return sync.added ? `Importing from Garmin, ${sync.added} added so far` : 'Checking Garmin for new runs…'
  if (!garmin?.connected) return null
  if (isWaiting(garmin)) return `Garmin is limiting requests until ${formatWhen(garmin.retry_at)}`
  return garmin.synced_at && `Garmin checked ${formatWhen(garmin.synced_at)}`
}

/** Before the first run: what to do, or how the first import is going. */
function NoRuns({ garmin, sync }) {
  let title = 'No runs yet'
  let text = 'Connect your Garmin and your runs will show up here by themselves. You can also upload a file from another watch.'
  if (sync.error) {
    title = 'Your runs didn’t import'
    text = null
  } else if (sync.busy || sync.added) {
    title = 'Importing your runs'
    text = `${sync.added || 'None'} added so far. This can take a few minutes, so keep this page open.`
  } else if (isWaiting(garmin)) {
    title = 'Your import is paused'
    text = `Garmin only allows so many requests at a time. Open this page after ${formatWhen(garmin.retry_at)} to carry on.`
  } else if (garmin?.connected) {
    text = 'Garmin is connected, so your next run will show up here by itself.'
  } else if (garmin && !garmin.available) {
    text = 'Upload a GPX file from your watch or running app to see your first run here.'
  }

  return (
    <div className="page">
      <h1 className="title">{title}</h1>
      <div className="mt-3 mb-6 max-w-prose">
        {sync.error ? <ErrorNotice>{sync.error}</ErrorNotice> : <p role="status" className="text-lg text-muted">{text}</p>}
      </div>
      {!sync.busy && <Link to="/add" className="btn">{garmin?.connected ? 'Garmin settings' : 'Add your runs'}</Link>}
    </div>
  )
}

export default function Dashboard() {
  const [version, setVersion] = useState(0)
  const [garmin, setGarmin] = useState(null)
  const [sync, setSync] = useState({})
  const { data: stats, error } = useApi('/api/runs/dashboard', version)
  const recent = useApi('/api/runs?limit=6', version)
  const plan = useApi('/api/recommendations', version)
  const bests = useBests(version)

  useEffect(() => {
    syncIfDue(setGarmin, (added) => setSync({ busy: true, added }))
      .then((added) => {
        setSync({ added })
        if (added) setVersion((v) => v + 1)
      })
      .catch((err) => setSync({ error: err.message }))
  }, [])

  if (!stats) return <PageStatus error={error} />

  if (stats.total_runs === 0) {
    return garmin || sync.error ? <NoRuns garmin={garmin} sync={sync} /> : <PageStatus />
  }

  const totals = [
    ['Distance', formatKm(stats.total_distance_km, 1)],
    ['Time', formatHours(stats.total_duration_seconds)],
    ['Average pace', formatPace(stats.avg_pace_min_per_km)],
    ['Climbing', `${formatNumber(stats.total_elevation_gain_m)} m`],
    ['Runs', formatNumber(stats.total_runs)],
  ]

  // Shown together, so nothing on screen moves down when a slower part arrives.
  const ready = [recent, plan, bests].every(({ data, error }) => data || error)

  return (
    <>
      {sync.error && (
        <div className="wrap py-3">
          <ErrorNotice>
            {sync.error} <Link to="/add" className="underline underline-offset-4">Garmin settings</Link>
          </ErrorNotice>
        </div>
      )}
      {/* Vercel can deploy before Render, so an older API may not send this yet. */}
      {stats.weekly_distance && <WeeklyDistance weeks={stats.weekly_distance} runs={stats.runs_this_week} note={garminNote(garmin, sync)} />}

      {ready ? (
        <>
          <NextRun next={plan.data?.next} />
          <PersonalBests {...bests} />

          <div className="wrap py-10 sm:py-14 grid lg:grid-cols-[minmax(0,1fr)_18rem] gap-x-14 gap-y-12">
            <section>
              <div className="flex items-baseline justify-between mb-4">
                <h2 className="text-xl font-bold">Recent runs</h2>
                <Link to="/runs" className="link inline-block py-2 -my-2">All runs</Link>
              </div>
              {recent.data ? <RunList runs={recent.data} /> : <p className="text-muted">{recent.error}</p>}
              <p className="mt-4 text-muted">
                {stats.runs_this_month} {stats.runs_this_month === 1 ? 'run' : 'runs'} in the last 30 days.
              </p>
            </section>

            <section>
              <h2 className="text-xl font-bold mb-4">All time</h2>
              <dl className="border-t border-ink">
                {totals.map(([label, value]) => (
                  <div key={label} className="flex items-baseline justify-between gap-4 py-3.5 border-b border-line">
                    <dt className="text-muted">{label}</dt>
                    <dd className="font-semibold tabular-nums whitespace-nowrap">{value}</dd>
                  </div>
                ))}
              </dl>
            </section>
          </div>
        </>
      ) : (
        <div className="wrap py-10"><Loading /></div>
      )}
    </>
  )
}
