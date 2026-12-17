const pad = (n) => String(n).padStart(2, '0')

// Round to whole seconds before splitting, so 4.999 min reads 5:00 and not 4:60.
export function formatPace(minPerKm) {
  if (minPerKm == null) return '—'
  const s = Math.round(minPerKm * 60)
  return `${Math.floor(s / 60)}:${pad(s % 60)} /km`
}

export function formatTime(seconds) {
  if (seconds == null) return '—'
  const s = Math.round(seconds)
  const h = Math.floor(s / 3600)
  const m = Math.floor(s / 60) % 60
  return h > 0 ? `${h}:${pad(m)}:${pad(s % 60)}` : `${m}:${pad(s % 60)}`
}

export function formatNumber(n, digits = 0) {
  return n.toLocaleString('en', { minimumFractionDigits: digits, maximumFractionDigits: digits })
}

export function formatKm(km, digits = 2) {
  return km == null ? '—' : `${formatNumber(km, digits)} km`
}

export function formatPaceRange(from, to) {
  return formatPace(from) === formatPace(to) ? formatPace(from) : `${formatPace(from).replace(' /km', '')}–${formatPace(to)}`
}

/** Just the time if it's today. */
export function formatWhen(iso) {
  const when = new Date(iso)
  const today = when.toDateString() === new Date().toDateString()
  return when.toLocaleString(undefined, { dateStyle: today ? undefined : 'medium', timeStyle: 'short' })
}

export function formatDay(iso) {
  return new Date(iso).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
}
