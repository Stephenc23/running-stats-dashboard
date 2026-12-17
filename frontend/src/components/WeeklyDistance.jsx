import { formatDay } from '../format'

function compare(current, previous) {
  const diff = (current - previous).toFixed(1)
  if (Number(diff) === 0) return 'The same as the 7 days before.'
  return `${Math.abs(diff)} km ${diff > 0 ? 'more' : 'less'} than the 7 days before.`
}

export default function WeeklyDistance({ weeks, runs, note }) {
  const km = weeks.map((w) => w.distance_km)
  const last = weeks.length - 1
  const max = Math.max(...km)
  const maxIndex = km.indexOf(max)

  return (
    <section className="bg-track text-white">
      <div className="wrap pt-8 pb-6 sm:pt-12">
        <div className="flex flex-wrap justify-between gap-x-8 gap-y-1">
          <h1 className="font-medium">Last 7 days</h1>
          <p role="status">{note}</p>
        </div>
        <div className="flex flex-wrap items-end gap-x-8 gap-y-3 mt-2">
          <p className="figure text-8xl sm:text-9xl tracking-tight">
            {km[last].toFixed(1)}
            <span className="text-4xl sm:text-5xl ml-2 tracking-normal">km</span>
          </p>
          <p className="sm:pb-2 text-lg leading-snug">
            {runs} {runs === 1 ? 'run' : 'runs'}
            <br />
            {compare(km[last], km[last - 1])}
          </p>
        </div>

        {max === 0 ? (
          <p className="mt-8">No distance recorded in the last 12 weeks.</p>
        ) : (
          <>
            <h2 className="font-medium mt-10">Distance per week, last 12 weeks</h2>
            <ol className="flex mt-10">
              {weeks.map((w, i) => (
                <li
                  key={w.week_ending}
                  tabIndex={-1} // tapping shows the value; keyboards have the table instead of 12 stops
                  aria-label={`7 days to ${formatDay(w.week_ending)}: ${km[i].toFixed(1)} km`}
                  className="group relative flex-1 min-w-0"
                >
                  <div className="h-44 sm:h-56 flex flex-col items-center justify-end border-b-2 border-white">
                    {(i === last || i === maxIndex) && (
                      <span className="text-sm font-semibold tabular-nums mb-1">{km[i].toFixed(1)}</span>
                    )}
                    <div
                      className={`w-3/5 max-w-9 rounded-t shrink-0 group-hover:bg-white group-focus:bg-white ${
                        i === last ? 'bg-white' : 'bg-white/70'
                      }`}
                      style={{ height: `${(km[i] / max) * 87}%` }}
                    />
                  </div>
                  <div className="h-5 mt-2 flex justify-center text-sm whitespace-nowrap">
                    {(last - i) % 3 === 0 && <span>{formatDay(w.week_ending)}</span>}
                  </div>
                  <div
                    className={`absolute bottom-full mb-1 hidden group-hover:block group-focus:block z-10 px-3 py-1.5 rounded bg-white text-sm text-muted whitespace-nowrap pointer-events-none ${
                      i < 3 ? 'left-0' : i > last - 3 ? 'right-0' : 'left-1/2 -translate-x-1/2'
                    }`}
                  >
                    <span className="font-semibold text-ink">{km[i].toFixed(1)} km</span>, 7 days to{' '}
                    {formatDay(w.week_ending)}
                  </div>
                </li>
              ))}
            </ol>
            <p className="mt-4">Each bar is the 7 days ending on its date.</p>
            <details className="mt-1">
              <summary className="cursor-pointer w-fit py-2 hover:underline underline-offset-4">Show as table</summary>
              <table className="mt-3 tabular-nums">
                <thead>
                  <tr>
                    <th className="text-left font-medium pr-10 py-1">7 days to</th>
                    <th className="text-right font-medium py-1">Distance</th>
                  </tr>
                </thead>
                <tbody>
                  {weeks.map((w, i) => (
                    <tr key={w.week_ending} className="border-t border-white/40">
                      <td className="pr-10 py-1">{formatDay(w.week_ending)}</td>
                      <td className="text-right py-1">{km[i].toFixed(1)} km</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </details>
          </>
        )}
      </div>
    </section>
  )
}
