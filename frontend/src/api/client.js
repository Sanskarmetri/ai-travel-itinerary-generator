const BASE = import.meta.env.VITE_API_BASE_URL || ''
const TOKEN_KEY = 'wanderly-token'

function authHeaders() {
  const token = localStorage.getItem(TOKEN_KEY)
  return token ? { Authorization: `Bearer ${token}` } : {}
}

async function request(path, options = {}) {
  const headers = {
    'Content-Type': 'application/json',
    ...authHeaders(),
    ...(options.headers || {}),
  }
  const response = await fetch(`${BASE}/api${path}`, { ...options, headers })
  const contentType = response.headers.get('content-type') || ''
  const body = contentType.includes('application/json') ? await response.json() : await response.text()
  if (!response.ok) {
    const raw = typeof body === 'object' ? body.detail || body.message || JSON.stringify(body) : body
    const message = typeof raw === 'string' ? raw : raw?.message || 'Request failed'
    const error = new Error(message)
    error.status = response.status
    error.body = body
    throw error
  }
  return body
}

export const api = {
  health: () => request('/health'),
  config: () => request('/config'),
  auth: {
    register: (payload) => request('/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
    login: (payload) => request('/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
    me: () => request('/auth/me'),
  },
  generate: (payload) => request('/itineraries/generate', { method: 'POST', body: JSON.stringify(payload) }),
  listTrips: () => request('/itineraries'),
  getTrip: (id) => request(`/itineraries/${id}`),
  toggleSaved: (id) => request(`/itineraries/${id}/save`, { method: 'POST' }),
  optimizeRoute: (id) => request(`/itineraries/${id}/optimize-route`, { method: 'POST' }),
  replan: (id, payload) => request(`/itineraries/${id}/replan`, { method: 'POST', body: JSON.stringify(payload) }),
  askAssistant: (id, question) => request(`/itineraries/${id}/assistant`, { method: 'POST', body: JSON.stringify({ question }) }),
  emailTrip: (id, email) => request(`/itineraries/${id}/email`, { method: 'POST', body: JSON.stringify({ email }) }),
  shareTrip: (id) => request(`/itineraries/${id}/share`, { method: 'POST' }),
  getShared: (token) => request(`/shared/${token}`),
  async downloadPdf(id) {
    const response = await fetch(`${BASE}/api/itineraries/${id}/pdf`, { headers: authHeaders() })
    if (!response.ok) throw new Error('PDF could not be generated')
    const blob = await response.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `wanderly-itinerary-${id}.pdf`
    a.click()
    URL.revokeObjectURL(url)
  },
}
