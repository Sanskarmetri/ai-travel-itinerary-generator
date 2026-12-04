import { Link } from 'react-router-dom'
import { ArrowUpRight, CalendarDays, MapPin, Users2, Wallet, Bookmark } from 'lucide-react'
import { inr, prettyDate, titleCase } from '../utils/format.js'
import { Badge } from './ui.jsx'

export default function TripCard({ trip }) {
  const req = trip.request || {}
  const it = trip.itinerary || {}
  return (
    <Link to={`/trip/${trip.id}`} className="group card block transition hover:-translate-y-1 hover:shadow-lg">
      <div className="flex items-start justify-between gap-2"><div><p className="text-xs font-bold uppercase tracking-wider text-coral">{titleCase(req.transportation || 'trip')}</p><h3 className="mt-1 text-xl font-bold">{it.destination || req.destination}</h3><p className="muted mt-1 text-xs">From {req.starting_location || '—'}</p></div><span className="grid h-10 w-10 place-items-center rounded-xl bg-ocean/10 text-ocean transition group-hover:bg-ocean group-hover:text-white"><ArrowUpRight size={18} /></span></div>
      <div className="mt-5 flex flex-wrap gap-2">
        <Badge tone="slate"><CalendarDays size={11} /> {prettyDate(req.travel_start_date)}</Badge>
        <Badge tone="slate"><Users2 size={11} /> {req.travellers}</Badge>
        <Badge tone="slate"><Wallet size={11} /> {inr(it.budget_breakdown?.total)}</Badge>
        {trip.saved && <Badge tone="teal"><Bookmark size={11} /> Saved</Badge>}
      </div>
      <p className="mt-4 text-xs text-slate-400">Generated {new Date(trip.created_at).toLocaleString('en-IN')} · {trip.mode} mode</p>
    </Link>
  )
}
