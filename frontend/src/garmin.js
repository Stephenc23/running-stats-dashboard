import { api } from './api'

const CHECK_EVERY = 15 * 60 * 1000
const watchers = new Set()
let running = null
let added = 0

/** Import everything new, one page at a time, until done or Garmin asks us to wait. Calls during a sync join the one already going. */
export function syncGarmin(onProgress) {
  watchers.add(onProgress)
  if (!running) {
    added = 0
    running = importPages().finally(() => {
      running = null
      watchers.clear()
    })
  }
  onProgress(added)
  return running
}

async function importPages() {
  for (let start = 0; start != null; ) {
    const page = await api.post(`/api/garmin/sync?start=${start}`)
    added += page.added
    watchers.forEach((tell) => tell(added))
    if (page.retry_at) break
    start = page.next_start
  }
  return added
}

/** Reports the Garmin connection, then syncs if that hasn't been done lately. Returns how many runs were added. */
export async function syncIfDue(onStatus, onProgress) {
  const status = await api.get('/api/garmin')
  onStatus(status)
  const { connected, synced_at, retry_at } = status
  if (!connected || new Date(retry_at) > Date.now() || (synced_at && Date.now() - new Date(synced_at) < CHECK_EVERY)) return 0
  const total = await syncGarmin(onProgress)
  onStatus(await api.get('/api/garmin'))
  return total
}
