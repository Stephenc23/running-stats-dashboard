const API_BASE = (import.meta.env.VITE_API_BASE || '').replace(/\/$/, '')

export function getApiBase() {
  return API_BASE
}

function getToken() {
  return localStorage.getItem('token')
}

function setToken(token, demo = false) {
  if (token) localStorage.setItem('token', token)
  else localStorage.removeItem('token')
  if (demo) localStorage.setItem('demo', '1')
  else localStorage.removeItem('demo')
}

const isDemo = () => localStorage.getItem('demo') === '1'

async function request(method, path, body = null, formData = false) {
  const opts = {
    method,
    headers: {},
  }
  const token = getToken()
  if (token) opts.headers['Authorization'] = `Bearer ${token}`
  if (body && !formData) {
    opts.headers['Content-Type'] = 'application/json'
    opts.body = JSON.stringify(body)
  }
  if (formData) opts.body = body
  const res = await fetch(`${API_BASE}${path}`, opts).catch(() => {
    throw new Error('Can’t reach the site. Check your connection and try again.')
  })
  // A 401 from login means wrong password, not an expired session.
  if (res.status === 401 && !path.startsWith('/api/auth/')) {
    setToken(null)
    window.location.href = '/login'
    throw new Error('Unauthorized')
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({})) // a crashed server doesn't answer in JSON
    let msg = Array.isArray(err.detail)
      ? err.detail.map((d) => (d.msg != null ? d.msg : d)).join(', ')
      : err.detail || (res.status >= 500 ? 'Something went wrong on our side. Try again in a minute.' : res.statusText || 'Request failed')
    if (res.status === 404 && !API_BASE && import.meta.env.PROD) {
      msg =
        'API not found. Set VITE_API_BASE to your Render API URL in Vercel environment variables and redeploy.'
    }
    throw new Error(msg)
  }
  if (res.status === 204) return null
  return res.json()
}

export const api = {
  get: (path) => request('GET', path),
  post: (path, body) => request('POST', path, body),
  patch: (path, body) => request('PATCH', path, body),
  put: (path, body) => request('PUT', path, body),
  delete: (path) => request('DELETE', path),
  postForm: (path, formData) => request('POST', path, formData, true),
}

export { getToken, isDemo, setToken }
