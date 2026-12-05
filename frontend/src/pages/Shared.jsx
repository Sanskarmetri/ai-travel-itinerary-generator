import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { Globe2 } from 'lucide-react'
import { api } from '../api/client.js'
import { ErrorBox, Spinner } from '../components/ui.jsx'
import DayTimeline from '../components/DayTimeline.jsx'
import { inr, prettyDate } from '../utils/format.js'

export default function Shared() {
  const { token } = useParams()
  const [trip, setTrip] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => { api.getShared(token).then(setTrip).catch((e) => setError(e.message)) }, [token])
  if (error) return <ErrorBox title="This shared link is not available">{error}</ErrorBox>
  if (!trip) return <div className="grid place-items-center py-32"><Spinner /></div>
  const it = trip.itinerary || {}
  return (
    <div className="space-y-6">
      <div className="rounded-3xl bg-gradient-to-br from-ocean to-teal-800 p-8 text-white"><p className="flex items-center gap-2 text-xs font-bold uppercase tracking-widest text-amber-200"><Globe2 size={14} /> Shared itinerary</p><h1 className="mt-3 text-4xl font-black">{it.destination}</h1><p className="mt-2 text-white/75">{trip.request?.duration_days} days · from {trip.request?.starting_location} · starts {prettyDate(trip.request?.travel_start_date)}</p><p className="mt-4 text-lg font-bold">Estimated {inr(it.budget_breakdown?.total)}</p></div>
      <p className="muted">Shared via Wanderly · AI Travel Companion 2.0. AI estimates only — verify prices and availability before travelling.</p>
      <DayTimeline days={it.daily_itinerary || []} destination={it.destination} />
      <Link to="/plan" className="btn-primary">Plan your own trip</Link>
    </div>
  )
}
