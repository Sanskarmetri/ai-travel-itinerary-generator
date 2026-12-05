import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  Bookmark,
  CalendarDays,
  Compass,
  MapPinned,
  Route,
  Sparkles,
  TrendingUp,
  Users2,
  Wallet,
  ShieldCheck,
} from 'lucide-react'
import { api } from '../api/client.js'
import { useAuth } from '../auth/AuthContext.jsx'
import TripCard from '../components/TripCard.jsx'
import { Badge, Card, EmptyState, ErrorBox, Spinner } from '../components/ui.jsx'
import { inr, prettyDate, titleCase, todayISO } from '../utils/format.js'

function StatCard({ icon: Icon, label, value, detail, tone = 'ocean' }) {
  const tones = {
    ocean: 'bg-ocean/10 text-ocean dark:bg-teal-500/10 dark:text-teal-300',
    coral: 'bg-coral/10 text-coral',
    amber: 'bg-amber-100 text-amber-700 dark:bg-amber-500/10 dark:text-amber-300',
    violet: 'bg-violet-100 text-violet-700 dark:bg-violet-500/10 dark:text-violet-300',
  }
  return (
    <Card className="!p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">{label}</p>
          <p className="mt-2 text-2xl font-black tracking-tight">{value}</p>
          {detail && <p className="mt-1 text-xs text-slate-400">{detail}</p>}
        </div>
        <span className={`grid h-10 w-10 shrink-0 place-items-center rounded-2xl ${tones[tone] || tones.ocean}`}><Icon size={19} /></span>
      </div>
    </Card>
  )
}

export default function Dashboard() {
  const { user } = useAuth()
  const [trips, setTrips] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.listTrips().then(setTrips).catch((e) => setError(e.message))
  }, [])

  const stats = useMemo(() => {
    const list = trips || []
    const totalEstimated = list.reduce((sum, trip) => sum + Number(trip.estimated_total || trip.itinerary?.budget_breakdown?.total || 0), 0)
    const totalBudget = list.reduce((sum, trip) => sum + Number(trip.budget_inr || 0), 0)
    const totalDays = list.reduce((sum, trip) => sum + Number(trip.duration_days || 0), 0)
    const saved = list.filter((trip) => trip.saved)
    const fits = list.filter((trip) => trip.fits_budget)
    const upcoming = list
      .filter((trip) => (trip.request?.travel_start_date || '') >= todayISO())
      .sort((a, b) => String(a.request?.travel_start_date).localeCompare(String(b.request?.travel_start_date)))
    const destinationMap = new Map()
    list.forEach((trip) => {
      const key = trip.destination || trip.request?.destination || 'Unknown'
      const entry = destinationMap.get(key) || { name: key, trips: 0, estimated: 0 }
      entry.trips += 1
      entry.estimated += Number(trip.estimated_total || trip.itinerary?.budget_breakdown?.total || 0)
      destinationMap.set(key, entry)
    })
    const destinations = [...destinationMap.values()].sort((a, b) => b.trips - a.trips || b.estimated - a.estimated)
    const routeReady = list.filter((trip) => trip.itinerary?.route?.available).length
    const recommendationReady = list.filter((trip) => (trip.itinerary?.recommendations || []).length > 0).length
    return {
      list,
      totalEstimated,
      totalBudget,
      totalDays,
      saved,
      fits,
      upcoming,
      destinations,
      routeReady,
      recommendationReady,
      headroom: totalBudget - totalEstimated,
      avgEstimated: list.length ? totalEstimated / list.length : 0,
    }
  }, [trips])

  if (error) return <ErrorBox title="Dashboard could not be loaded">{error}</ErrorBox>
  if (!trips) return <div className="grid place-items-center py-32"><Spinner /><p className="muted mt-4">Loading your travel dashboard…</p></div>

  if (!trips.length) {
    return (
      <div className="space-y-8">
        <div>
          <p className="text-xs font-bold uppercase tracking-[.2em] text-coral">TRAVEL DASHBOARD</p>
          <h1 className="section-title mt-2">Your companion hub</h1>
          <p className="muted mt-2">Plan a trip and this dashboard will turn into a live overview of your travel history.</p>
        </div>
        <EmptyState
          icon="🧭"
          title="Your dashboard is ready"
          action={<Link to="/plan" className="btn-primary"><Sparkles size={15} /> Plan your first trip</Link>}
        >
          Itineraries, budget health, route readiness and recommendation coverage will appear here once you generate a plan. No example statistics are invented.
        </EmptyState>
      </div>
    )
  }

  const maxDestinationSpend = Math.max(1, ...stats.destinations.map((d) => d.estimated))
  const nextTrip = stats.upcoming[0] || trips[0]
  const fitPercent = trips.length ? Math.round((stats.fits.length / trips.length) * 100) : 0

  return (
    <div className="space-y-7">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-xs font-bold uppercase tracking-[.2em] text-coral">TRAVEL DASHBOARD</p>
          <h1 className="section-title mt-2">{user ? `Welcome back, ${user.name.split(' ')[0]}` : 'Your companion hub'}</h1>
          <p className="muted mt-2">Live totals calculated from your SQLite itineraries — not sample data.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/trips" className="btn-ghost">All trips <ArrowRight size={15} /></Link>
          <Link to="/plan" className="btn-primary"><Sparkles size={15} /> New trip</Link>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard icon={Compass} label="Trips planned" value={trips.length} detail={`${stats.totalDays} travel days in total`} />
        <StatCard icon={Bookmark} label="Saved itineraries" value={stats.saved.length} detail="Shortlisted for later" tone="coral" />
        <StatCard icon={Wallet} label="Estimated spend" value={inr(stats.totalEstimated)} detail={`Across ${trips.length} plan${trips.length > 1 ? 's' : ''}`} tone="amber" />
        <StatCard icon={TrendingUp} label="Budget-fit plans" value={`${fitPercent}%`} detail={`${stats.fits.length} of ${trips.length} within budget`} tone="violet" />
      </div>

      <div className="grid gap-6 lg:grid-cols-[1.35fr_.85fr]">
        <div className="space-y-6">
          {nextTrip && (
            <Card className="relative overflow-hidden !p-0">
              <div className="absolute inset-0 bg-gradient-to-br from-[#073b4c] via-[#0f6e7d] to-teal-800" />
              <div className="hero-grid absolute inset-0 opacity-70" />
              <div className="relative p-6 text-white sm:p-7">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="text-[11px] font-bold uppercase tracking-[.2em] text-amber-200">
                      {stats.upcoming.length ? 'NEXT UP' : 'MOST RECENT PLAN'}
                    </p>
                    <h2 className="mt-2 text-3xl font-black">{nextTrip.itinerary?.destination || nextTrip.destination}</h2>
                    <p className="mt-2 text-sm text-white/70">
                      {prettyDate(nextTrip.request?.travel_start_date)} · {nextTrip.duration_days} days · {nextTrip.travellers} traveller{nextTrip.travellers > 1 ? 's' : ''}
                    </p>
                  </div>
                  <Badge tone={nextTrip.fits_budget ? 'teal' : 'rose'}>{nextTrip.fits_budget ? 'Within budget' : 'Over budget'}</Badge>
                </div>
                <div className="mt-5 flex flex-wrap gap-2 text-xs">
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-white/20 bg-white/10 px-3 py-1.5"><Wallet size={12} /> ~{inr(nextTrip.estimated_total)}</span>
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-white/20 bg-white/10 px-3 py-1.5"><Route size={12} /> {nextTrip.itinerary?.route?.available ? `${Number(nextTrip.itinerary.route.total_distance_km || 0).toFixed(1)} km route` : 'Route not mapped'}</span>
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-white/20 bg-white/10 px-3 py-1.5"><Users2 size={12} /> {titleCase(nextTrip.request?.travel_type || 'Trip')}</span>
                </div>
                <Link to={`/trip/${nextTrip.id}`} className="mt-6 inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2.5 text-sm font-bold text-ocean transition hover:-translate-y-0.5">
                  Open itinerary <ArrowRight size={15} />
                </Link>
              </div>
            </Card>
          )}

          <Card>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2"><MapPinned className="text-coral" size={18} /><h2 className="text-lg font-bold">Destination footprint</h2></div>
              <span className="text-xs text-slate-400">Ranked by number of plans</span>
            </div>
            <div className="mt-5 space-y-4">
              {stats.destinations.slice(0, 6).map((destination) => (
                <div key={destination.name}>
                  <div className="flex items-center justify-between gap-3 text-sm">
                    <span className="font-semibold">{destination.name}</span>
                    <span className="text-xs text-slate-500">{destination.trips} trip{destination.trips > 1 ? 's' : ''} · {inr(destination.estimated)}</span>
                  </div>
                  <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-white/10">
                    <div className="h-full rounded-full bg-gradient-to-r from-ocean to-teal-400" style={{ width: `${Math.max(6, (destination.estimated / maxDestinationSpend) * 100)}%` }} />
                  </div>
                </div>
              ))}
            </div>
          </Card>

          <div>
            <div className="mb-4 flex items-center justify-between gap-3"><h2 className="text-xl font-bold">Recent plans</h2><Link to="/trips" className="text-sm font-semibold text-ocean hover:underline dark:text-teal-300">View all</Link></div>
            <div className="grid gap-4 sm:grid-cols-2">{stats.list.slice(0, 4).map((trip) => <TripCard key={trip.id} trip={trip} />)}</div>
          </div>
        </div>

        <div className="space-y-6">
          {!user && (
            <Card className="!border-ocean/20 !bg-ocean/5 dark:!border-teal-500/20 dark:!bg-teal-500/5">
              <div className="flex items-center gap-2"><ShieldCheck className="text-ocean dark:text-teal-300" size={18} /><h2 className="text-lg font-bold">Keep plans private</h2></div>
              <p className="muted mt-2 text-xs">You are browsing anonymous trips. Create an account to associate new itineraries with you and keep them isolated from anonymous visitors.</p>
              <Link to="/login" state={{ mode: 'register' }} className="btn-primary mt-4 w-full !py-2.5 text-xs">Create account</Link>
              <p className="mt-2 text-center text-[11px] text-slate-400">Accounts require the operator to configure <code>AUTH_SECRET</code>.</p>
            </Card>
          )}
          <Card>
            <h2 className="text-lg font-bold">Companion readiness</h2>
            <p className="muted mt-1 text-xs">Coverage across the features that make a trip actionable.</p>
            <div className="mt-5 space-y-4">
              {[
                ['Route coordinates', stats.routeReady, 'Itineraries with mapped stops'],
                ['AI recommendations', stats.recommendationReady, 'Plans with calculated suggestions'],
                ['Saved plans', stats.saved.length, 'Shortlisted itineraries'],
              ].map(([label, count, detail]) => (
                <div key={label}>
                  <div className="flex items-center justify-between text-sm"><span className="font-semibold">{label}</span><span className="text-xs text-slate-500">{count}/{trips.length}</span></div>
                  <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-white/10"><div className="h-full rounded-full bg-coral" style={{ width: `${Math.max(2, (count / trips.length) * 100)}%` }} /></div>
                  <p className="mt-1 text-[11px] text-slate-400">{detail}</p>
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <div className="flex items-center gap-2"><Wallet className="text-amber-500" size={18} /><h2 className="text-lg font-bold">Budget health</h2></div>
            <p className="mt-3 text-3xl font-black">{inr(Math.abs(stats.headroom))}</p>
            <p className="muted text-xs">{stats.headroom >= 0 ? 'estimated headroom across all stated budgets' : 'estimated overspend across all stated budgets'}</p>
            <div className="mt-4 grid grid-cols-2 gap-3 text-xs">
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-white/5"><p className="text-slate-500">Stated budgets</p><p className="mt-1 font-bold">{inr(stats.totalBudget)}</p></div>
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-white/5"><p className="text-slate-500">Average plan</p><p className="mt-1 font-bold">{inr(stats.avgEstimated)}</p></div>
            </div>
            <p className="mt-3 text-[11px] text-slate-400">Estimates from the itinerary engine. Not confirmed bookings or live prices.</p>
          </Card>

          <Card>
            <h2 className="text-lg font-bold">Quick actions</h2>
            <div className="mt-4 space-y-2">
              <Link to="/plan" className="flex items-center justify-between rounded-2xl border border-slate-200 p-3 text-sm font-semibold transition hover:border-ocean hover:bg-ocean/5 dark:border-white/10"><span className="flex items-center gap-2"><Sparkles size={15} className="text-coral" /> Build a new itinerary</span><ArrowRight size={14} /></Link>
              <Link to="/saved" className="flex items-center justify-between rounded-2xl border border-slate-200 p-3 text-sm font-semibold transition hover:border-ocean hover:bg-ocean/5 dark:border-white/10"><span className="flex items-center gap-2"><Bookmark size={15} className="text-coral" /> Open saved plans</span><ArrowRight size={14} /></Link>
              <Link to="/settings" className="flex items-center justify-between rounded-2xl border border-slate-200 p-3 text-sm font-semibold transition hover:border-ocean hover:bg-ocean/5 dark:border-white/10"><span className="flex items-center gap-2"><CalendarDays size={15} className="text-coral" /> Check integrations</span><ArrowRight size={14} /></Link>
            </div>
          </Card>
        </div>
      </div>
    </div>
  )
}
