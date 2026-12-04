import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Sparkles } from 'lucide-react'
import { api } from '../api/client.js'
import TripCard from '../components/TripCard.jsx'
import { EmptyState, ErrorBox, Spinner } from '../components/ui.jsx'

export default function Trips() {
  const [trips, setTrips] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => { api.listTrips().then(setTrips).catch((e) => setError(e.message)) }, [])
  if (error) return <ErrorBox>{error}</ErrorBox>
  if (!trips) return <div className="grid place-items-center py-32"><Spinner /></div>
  return (
    <div className="space-y-7">
      <div className="flex flex-wrap items-end justify-between gap-3"><div><p className="text-xs font-bold uppercase tracking-[.2em] text-coral">HISTORY</p><h1 className="section-title mt-2">Previous trips</h1><p className="muted mt-2">Every itinerary you have generated, stored in SQLite.</p></div><Link to="/plan" className="btn-primary"><Sparkles size={15} /> New trip</Link></div>
      {trips.length === 0 ? <EmptyState icon="🧳" title="No trips yet" action={<Link to="/plan" className="btn-primary">Plan your first trip</Link>}>Your generated itineraries will appear here so you can revisit them anytime.</EmptyState> : <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{trips.map((t) => <TripCard key={t.id} trip={t} />)}</div>}
    </div>
  )
}
