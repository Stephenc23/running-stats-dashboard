import { Link } from 'react-router-dom'
import { PageStatus } from '../components/Notice'
import { formatDay, formatKm, formatPace, formatPaceRange, formatTime } from '../format'
import useApi from '../useApi'

function Facts({ title, rows, children }) {
  return (
    <section>
      <h2 className="text-xl font-bold mb-4">{title}</h2>
      <dl className="border-t border-ink">
        {rows.map(([label, value]) => (
          <div key={label} className="flex items-baseline justify-between gap-4 py-3.5 border-b border-line">
            <dt className="text-muted">{label}</dt>
            <dd className="font-semibold tabular-nums whitespace-nowrap">{value}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-4 text-muted">{children}</p>
    </section>
  )
}

export default function Recommendations() {
  const { data, error } = useApi('/api/recommendations')

  // Vercel can deploy before Render, so an older API may answer in the old form.
  if (!data?.next) return <PageStatus error={data ? 'Training advice is being updated. Try again in a few minutes.' : error} />

  const { next, paces } = data
  const targets = [
    ['Distance', next.distance_km && `${next.distance_km} km`],
    [next.kind === 'tempo' ? 'Tempo pace' : 'Pace', next.pace_from && formatPaceRange(next.pace_from, next.pace_to)],
    ['Time', next.minutes && `About ${next.minutes} min`],
  ].filter(([, value]) => value)

  return (
    <>
      <section className="bg-track text-white">
        <div className="wrap py-10 sm:py-14">
          <p>{next.kind === 'rest' ? 'Today' : 'Your next run'}</p>
          <h1 className="figure text-6xl sm:text-8xl mt-3">{next.title}</h1>
          {targets.length > 0 && (
            <dl className="mt-8 flex flex-wrap gap-x-12 gap-y-6">
              {targets.map(([label, value]) => (
                <div key={label}>
                  <dt>{label}</dt>
                  <dd className="figure text-3xl sm:text-4xl mt-1.5 whitespace-nowrap">{value}</dd>
                </div>
              ))}
            </dl>
          )}
          <p className="mt-8 text-lg max-w-prose">{next.detail}</p>
        </div>
      </section>

      <div className="wrap py-10 sm:py-14">
        <h2 className="text-xl font-bold">Why this</h2>
        <p className="mt-2 text-lg max-w-prose">{next.reason}</p>

        <div className="mt-12 grid md:grid-cols-2 gap-x-14 gap-y-12">
          <Facts
            title="Your recent training"
            rows={[
              ['Last 7 days', formatKm(data.week_km, 1)],
              ['Your usual week', data.usual_week_km ? formatKm(data.usual_week_km, 1) : 'Not enough runs yet'],
              ['Last long run', data.last_long_at ? formatDay(data.last_long_at) : 'None in five weeks'],
              ...(paces ? [['Last fast run', data.last_hard_at ? formatDay(data.last_hard_at) : 'None in five weeks']] : []),
            ]}
          >
            Your usual week is the average of the four weeks before this one. A long run is one longer than you normally do.
          </Facts>

          {paces ? (
            <Facts
              title="Your paces"
              rows={[
                ['Easy and long runs', formatPaceRange(paces.easy_from, paces.easy_to)],
                ['Tempo runs', formatPace(paces.tempo)],
              ]}
            >
              Worked out from your{' '}
              <Link to={`/runs/${paces.run_id}`} className="link text-ink">
                {formatTime(paces.seconds)} {paces.distance_m > 10000 ? 'half marathon' : `${paces.distance_m / 1000}K`}
              </Link>
              {paces.treadmill && ' on a treadmill'} on {formatDay(paces.started_at)}, from your last four months.
              Runs with long stops or on a treadmill are only used when there is nothing else. If you weren’t running hard
              that day, these will be on the slow side.
            </Facts>
          ) : (
            <section>
              <h2 className="text-xl font-bold mb-4">Your paces</h2>
              <p className="border-t border-ink pt-3.5 text-muted">
                Run 5 km or more with GPS and your easy and tempo paces will show up here.{' '}
                <Link to="/add" className="link text-ink">Add runs</Link>
              </p>
            </section>
          )}
        </div>

        <p className="mt-12 pt-5 border-t border-line text-muted max-w-prose">
          This is general guidance from your distances and times. It can’t tell if you’re ill, sore or short of sleep, so
          if something hurts, rest, and see a doctor if it doesn’t get better.
        </p>
      </div>
    </>
  )
}
