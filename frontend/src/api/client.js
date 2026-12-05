const BASE = import.meta.env.VITE_API_BASE_URL || ''

async function request(path, options = {}) {
  const response = await fetch(`${BASE}/api${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  })
  const contentType = response.headers.get('content-type') || ''
  const body = contentType.includes('application/json') ? await response.json() : await response.text()
  if (!response.ok) {
    const message = typeof body === 'object' ? body.detail || body.message || JSON.stringify(body) : body
    const error = new Error(typeof message === 'string' ? message : 'Request failed')
    error.status = response.status
    error.body = body
    throw error
  }
  return body
}

export const api = {
  health: () => request('/health'),
  config: () => request('/config'),
  generate: (payload) => request('/itineraries/generate', { method: 'POST', body: JSON.stringify(payload) }),
  listTrips: () => request('/itineraries'),
  getTrip: (id) => request(`/itineraries/${id}`),
  toggleSaved: (id) => request(`/itineraries/${id}/save`, { method: 'POST' }),
  optimizeRoute: (id) => request(`/itineraries/${id}/optimize-route`, { method: 'POST' }),
  askAssistant: (id, question) => request(`/itineraries/${id}/assistant`, { method: 'POST', body: JSON.stringify({ question }) }),
  emailTrip: (id, email) => request(`/itineraries/${id}/email`, { method: 'POST', body: JSON.stringify({ email }) }),
  shareTrip: (id) => request(`/itineraries/${id}/share`, { method: 'POST' }),
  getShared: (token) => request(`/shared/${token}`),
  async downloadPdf(id) {
    const response = await fetch(`${BASE}/api/itineraries/${id}/pdf`)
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
