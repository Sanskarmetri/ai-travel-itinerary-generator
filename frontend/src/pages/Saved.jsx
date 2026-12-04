import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client.js'
import TripCard from '../components/TripCard.jsx'
import { EmptyState, ErrorBox, Spinner } from '../components/ui.jsx'

export default function Saved() {
  const [trips, setTrips] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => { api.listTrips().then((all) => setTrips(all.filter((t) => t.saved))).catch((e) => setError(e.message)) }, [])
  if (error) return <ErrorBox>{error}</ErrorBox>
  if (!trips) return <div className="grid place-items-center py-32"><Spinner /></div>
  return (
    <div className="space-y-7">
      <div><p className="text-xs font-bold uppercase tracking-[.2em] text-coral">FAVOURITES</p><h1 className="section-title mt-2">Saved itineraries</h1><p className="muted mt-2">Your shortlist of favourite plans.</p></div>
      {trips.length === 0 ? <EmptyState icon="🔖" title="Nothing saved yet" action={<Link to="/trips" className="btn-ghost">Browse previous trips</Link>}>Open any itinerary and tap “Save” to keep it here.</EmptyState> : <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{trips.map((t) => <TripCard key={t.id} trip={t} />)}</div>}
    </div>
  )
}
