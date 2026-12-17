import { formatPace } from '../format'

export default function Splits({ splits }) {
  const speeds = splits.map((s) => (s.pace_min_per_km > 0 ? 1 / s.pace_min_per_km : 0))
  const top = speeds.reduce((a, b) => Math.max(a, b)) || 1
  // The last split is usually a part kilometre, which can't be the fastest one.
  const best = splits.reduce(
    (b, s, i) => (s.distance_km === 1 && (b < 0 || speeds[i] > speeds[b]) ? i : b),
    -1
  )

  return (
    <table className="w-full tabular-nums border-t border-ink">
      <thead className="sr-only">
        <tr>
          <th>Kilometre</th>
          <th>Speed</th>
          <th>Pace</th>
        </tr>
      </thead>
      <tbody>
        {splits.map((s, i) => (
          <tr key={s.id} className="border-b border-line">
            <td className="w-16 py-2.5 font-semibold">{s.distance_km === 1 ? s.split_index : `+${s.distance_km.toFixed(2)}`}</td>
            <td className="py-2.5">
              <div
                className={`h-3 rounded-r ${i === best ? 'bg-track' : 'bg-ink'}`}
                style={{ width: `${(speeds[i] / top) * 100}%` }}
              />
              {i === best && <span className="sr-only">Fastest</span>}
            </td>
            <td className="w-24 py-2.5 text-right font-semibold whitespace-nowrap">{formatPace(s.pace_min_per_km)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
