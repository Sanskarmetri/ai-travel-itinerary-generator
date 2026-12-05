import { lazy, Suspense, useEffect, useState } from 'react'
import { useLocation, useParams } from 'react-router-dom'
import { ArrowLeft, Bookmark, Check, CloudSun, Compass, Download, ExternalLink, Lightbulb, Mail, MapPin, Share2, Sparkles, Wallet, CalendarDays, Users2, Backpack, UtensilsCrossed, Hotel, ListChecks, Route, BrainCircuit, MapPinned } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api } from '../api/client.js'
import { inr, prettyDate, titleCase } from '../utils/format.js'
import { Badge, Card, ErrorBox, Spinner } from '../components/ui.jsx'
import StatusBanner from '../components/StatusBanner.jsx'
const BudgetPanel = lazy(() => import('../components/BudgetPanel.jsx'))
import DayTimeline from '../components/DayTimeline.jsx'
import AssistantPanel from '../components/AssistantPanel.jsx'
import RecommendationPanel from '../components/RecommendationPanel.jsx'
import ReplanPanel from '../components/ReplanPanel.jsx'

const MapPanel = lazy(() => import('../components/MapPanel.jsx'))

const tabs = ['Overview', 'Map', 'Day-wise', 'Budget', 'Tips', 'Assistant']

export default function Result() {
  const { id } = useParams()
  const location = useLocation()
  const [trip, setTrip] = useState(location.state?.fresh || null)
  const [error, setError] = useState('')
  const [tab, setTab] = useState('Overview')
  const [toast, setToast] = useState('')
  const [email, setEmail] = useState('')
  const [emailOpen, setEmailOpen] = useState(false)

  useEffect(() => {
    if (trip) return
    api.getTrip(id).then(setTrip).catch((e) => setError(e.message))
  }, [id])

  const notify = (msg) => { setToast(msg); setTimeout(() => setToast(''), 3500) }

  async function toggleSave() {
    try { const r = await api.toggleSaved(id); setTrip((t) => ({ ...t, saved: r.saved })); notify(r.saved ? 'Saved to your trips' : 'Removed from saved trips') } catch (e) { notify(e.message) }
  }
  async function download() {
    try { await api.downloadPdf(id); notify('PDF downloaded') } catch (e) { notify(e.message) }
  }
  async function share() {
    try { const r = await api.shareTrip(id); const url = `${window.location.origin}/shared/${r.share_token}`; await navigator.clipboard?.writeText(url); notify(`Share link: ${url}`) } catch (e) { notify(e.message) }
  }
  async function sendEmail(e) {
    e.preventDefault()
    try { const r = await api.emailTrip(id, email); notify(r.message || 'Itinerary emailed'); setEmailOpen(false) } catch (err) { notify(err.message) }
  }

  if (error) return <ErrorBox title="Itinerary could not be loaded">{error}. <Link className="underline" to="/trips">Browse your trips</Link></ErrorBox>
  if (!trip) return <div className="grid place-items-center py-32"><Spinner /><p className="muted mt-4">Loading itinerary…</p></div>

  const it = trip.itinerary || {}
  const req = trip.request || {}
  const weather = trip.weather || {}
  const fits = it.budget_verdict?.fits_budget ?? (it.budget_breakdown?.total <= req.budget_inr)

  return (
    <div className="space-y-6">
      {toast && <div className="fixed bottom-6 right-6 z-50 max-w-sm rounded-2xl bg-ink px-5 py-3 text-sm text-white shadow-float">{toast}</div>}
      <Link to="/plan" className="inline-flex items-center gap-2 text-sm font-semibold text-ocean hover:underline"><ArrowLeft size={15} /> Plan another trip</Link>

      <section className="relative overflow-hidden rounded-[2rem] bg-gradient-to-br from-[#073b4c] via-[#0f6e7d] to-teal-800 p-6 text-white shadow-float sm:p-9">
        <div className="hero-grid absolute inset-0" />
        <div className="relative flex flex-wrap items-start justify-between gap-5">
          <div><p className="text-xs font-bold uppercase tracking-[.2em] text-amber-200">{req.transportation} · {titleCase(req.travel_type)} · {req.accommodation} stay</p><h1 className="mt-3 text-3xl font-black sm:text-5xl">{it.destination || req.destination}</h1><p className="mt-2 max-w-2xl text-sm text-white/75">{it.overview}</p>
            <div className="mt-5 flex flex-wrap gap-2">
              <Badge tone="slate"><CalendarDays size={12} /> {prettyDate(req.travel_start_date)} · {req.duration_days} days</Badge>
              <Badge tone="slate"><Users2 size={12} /> {req.travellers} traveller{req.travellers > 1 ? 's' : ''}</Badge>
              <Badge tone={fits ? 'teal' : 'rose'}><Wallet size={12} /> ~{inr(it.budget_breakdown?.total)} estimated</Badge>
              <Badge tone="slate"><Compass size={12} /> from {req.starting_location}</Badge>
              {it.replanned_from && <Link to={`/trip/${it.replanned_from}`}><Badge tone="violet"><Sparkles size={12} /> Revised plan · view original</Badge></Link>}
            </div>
          </div>
          <div className="flex flex-wrap gap-2">{[
            [Bookmark, trip.saved ? 'Saved' : 'Save', toggleSave],
            [Download, 'PDF', download],
            [Share2, 'Share', share],
            [Mail, 'Email', () => setEmailOpen(!emailOpen)],
          ].map(([Icon, label, fn]) => <button key={label} onClick={fn} className="inline-flex items-center gap-1.5 rounded-xl border border-white/25 bg-white/10 px-3 py-2 text-xs font-semibold backdrop-blur hover:bg-white/20"><Icon size={14} /> {label}</button>)}</div>
        </div>
        {emailOpen && <form onSubmit={sendEmail} className="relative mt-5 flex max-w-md gap-2 rounded-2xl bg-black/20 p-3"><input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="recipient@example.com" className="flex-1 rounded-xl bg-white/90 px-3 py-2 text-sm text-slate-800 focus:outline-none" /><button className="btn-coral !py-2">Send</button></form>}
      </section>

      <StatusBanner trip={trip} />

      <div className="no-print flex gap-2 overflow-x-auto rounded-2xl border border-slate-200 bg-white/70 p-1.5 dark:border-white/10 dark:bg-white/5">{tabs.map((t) => <button key={t} onClick={() => setTab(t)} className={`whitespace-nowrap rounded-xl px-4 py-2.5 text-sm font-semibold transition ${tab === t ? 'bg-ocean text-white shadow' : 'text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-white/10'}`}>{t}</button>)}</div>

      {tab === 'Overview' && (
        <div className="grid gap-5 lg:grid-cols-[1.4fr_.8fr]">
          <div className="space-y-5">
            <Card><div className="flex items-center gap-2"><Sparkles className="text-coral" size={18} /><h2 className="text-lg font-bold">Trip at a glance</h2></div><p className="muted mt-3 leading-relaxed">{it.overview}</p><div className="mt-5 grid gap-3 sm:grid-cols-3">
              <div className="rounded-2xl bg-slate-50 p-4 dark:bg-white/5"><p className="text-xs text-slate-500">Duration</p><p className="text-lg font-bold">{req.duration_days} days</p></div>
              <div className="rounded-2xl bg-slate-50 p-4 dark:bg-white/5"><p className="text-xs text-slate-500">Days planned</p><p className="text-lg font-bold">{it.daily_itinerary?.length || 0}</p></div>
              <div className="rounded-2xl bg-slate-50 p-4 dark:bg-white/5"><p className="text-xs text-slate-500">Est. cost / person</p><p className="text-lg font-bold">{inr((it.budget_breakdown?.total || 0) / Math.max(1, req.travellers))}</p></div>
            </div></Card>
            <Card>
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div><div className="flex items-center gap-2"><Route className="text-coral" size={18} /><h2 className="text-lg font-bold">Companion signals</h2></div><p className="muted mt-1 text-xs">What this plan can actually support, based on generated data.</p></div>
                <button type="button" onClick={() => setTab('Map')} className="btn-ghost !px-3 !py-2 text-xs">Open map <MapPinned size={14} /></button>
              </div>
              <div className="mt-4 grid gap-3 sm:grid-cols-3">
                <button type="button" onClick={() => setTab('Map')} className="rounded-2xl bg-slate-50 p-4 text-left transition hover:bg-slate-100 dark:bg-white/5 dark:hover:bg-white/10">
                  <p className="text-[11px] uppercase tracking-wide text-slate-500">Route</p>
                  <p className="mt-1 text-lg font-black">{it.route?.available ? `${Number(it.route.total_distance_km || 0).toFixed(1)} km` : 'Not mapped'}</p>
                  <p className="mt-1 text-[11px] text-slate-400">{it.route?.available ? `${Math.round(it.route.estimated_minutes || 0)} min heuristic · ${it.route.applied ? 'optimised' : 'preview'}` : it.route?.note || 'No coordinates available'}</p>
                </button>
                <div className="rounded-2xl bg-slate-50 p-4 dark:bg-white/5">
                  <p className="flex items-center gap-1 text-[11px] uppercase tracking-wide text-slate-500"><BrainCircuit size={12} /> Recommendations</p>
                  <p className="mt-1 text-lg font-black">{(it.recommendations || []).length}</p>
                  <p className="mt-1 text-[11px] text-slate-400">{it.recommendation_model?.version || 'content-tfidf-v1'} · calculated matches</p>
                </div>
                <div className="rounded-2xl bg-slate-50 p-4 dark:bg-white/5">
                  <p className="text-[11px] uppercase tracking-wide text-slate-500">Data sources</p>
                  <p className="mt-1 text-lg font-black">{weather.available ? 'Live weather' : 'Weather unavailable'}</p>
                  <p className="mt-1 text-[11px] text-slate-400">{trip.places?.length ? `${trip.places.length} Places results` : 'Places not configured'} · {trip.mode} mode</p>
                </div>
              </div>
            </Card>
            <Card><div className="flex items-center gap-2"><MapPin className="text-coral" size={18} /><h2 className="text-lg font-bold">Places to visit</h2></div><div className="mt-4 flex flex-wrap gap-2">{(it.places_to_visit || it.daily_itinerary?.flatMap((d) => d.activities?.map((a) => a.place)) || []).slice(0, 20).map((p, i) => <a key={`${p}-${i}`} href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${p}, ${it.destination}`)}`} target="_blank" rel="noreferrer" className="chip border-ocean/20 bg-ocean/5 text-ocean hover:bg-ocean/10 dark:text-teal-300"><ExternalLink size={11} /> {p}</a>)}</div></Card>
            <RecommendationPanel itinerary={it} />
            <ReplanPanel tripId={trip.id} currentBudget={req.budget_inr} />
            <Card><div className="flex items-center gap-2"><UtensilsCrossed className="text-coral" size={18} /><h2 className="text-lg font-bold">Food & stay suggestions</h2></div><div className="mt-4 grid gap-4 sm:grid-cols-2"><div><p className="label">Food recommendations</p><ul className="muted list-inside list-disc space-y-1">{(it.food_recommendations || []).map((f) => <li key={f}>{f}</li>)}</ul></div><div><p className="label">Accommodation</p><ul className="muted list-inside list-disc space-y-1">{(it.accommodation_suggestions || []).map((f) => <li key={f}>{f}</li>)}</ul></div></div><p className="mt-4 text-[11px] text-slate-400">Suggestions are AI-generated and are not verified availability or bookings.</p></Card>
          </div>
          <div className="space-y-5">
            <Card><div className="flex items-center gap-2"><CloudSun className="text-amber-500" size={18} /><h2 className="text-lg font-bold">Weather</h2></div>{weather.available ? <div className="mt-4"><p className="text-3xl font-bold">{Math.round(weather.temperature_2m)}°C</p><p className="muted mt-1">{weather.summary || 'Current conditions'} · {weather.location || it.destination}</p><div className="mt-4 space-y-2">{weather.daily?.slice(0, req.duration_days).map((d) => <div key={d.date} className="flex items-center justify-between text-xs"><span className="text-slate-500">{prettyDate(d.date)}</span><span>{d.min}° – {d.max}° · {d.rain_chance}% rain</span></div>)}</div><p className="mt-3 text-[11px] text-slate-400">Source: Open-Meteo (live API)</p>{weather.note && <p className="mt-2 rounded-xl bg-amber-50 p-2 text-[11px] text-amber-800 dark:bg-amber-500/10 dark:text-amber-200">{weather.note}</p>}</div> : <p className="muted mt-3">{weather.note || 'Weather data is unavailable in this environment.'}</p>}</Card>
            {trip.places?.length > 0 && <Card><h2 className="text-lg font-bold">Places API results</h2><div className="mt-3 space-y-2">{trip.places.map((p, i) => <div key={i} className="rounded-xl bg-slate-50 p-3 text-sm dark:bg-white/5"><p className="font-semibold">{p.name}</p><p className="muted text-xs">{p.rating ? `Rating ${p.rating} · ` : ''}Google Places API</p></div>)}</div></Card>}
            <Card><h2 className="text-lg font-bold">Interesting facts</h2><p className="muted mt-2 text-xs">This plan was generated in “{trip.mode}” mode. Data quality: weather = {trip.data_quality?.weather || 'unavailable'}, places = {trip.data_quality?.places || 'unavailable'}.</p></Card>
          </div>
        </div>
      )}

      {tab === 'Map' && (
        <Suspense fallback={<div className="grid place-items-center rounded-3xl border border-slate-200 py-24 dark:border-white/10"><Spinner /><p className="muted mt-4">Loading interactive map…</p></div>}>
          <MapPanel trip={trip} onOptimized={setTrip} />
        </Suspense>
      )}
      {tab === 'Day-wise' && <DayTimeline days={it.daily_itinerary || []} destination={it.destination || req.destination} />}
      {tab === 'Budget' && (
        <Suspense fallback={<div className="grid place-items-center rounded-3xl border border-slate-200 py-24 dark:border-white/10"><Spinner /><p className="muted mt-4">Loading budget analysis…</p></div>}>
          <BudgetPanel itinerary={it} budget={req.budget_inr} travellers={req.travellers} />
        </Suspense>
      )}
      {tab === 'Tips' && (
        <div className="grid gap-5 md:grid-cols-2">
          <Card><div className="flex items-center gap-2"><Lightbulb className="text-amber-500" size={18} /><h2 className="text-lg font-bold">Travel tips</h2></div><ul className="muted mt-4 list-inside list-disc space-y-2">{(it.travel_tips || []).map((t) => <li key={t}>{t}</li>)}</ul></Card>
          <Card><div className="flex items-center gap-2"><Backpack className="text-ocean" size={18} /><h2 className="text-lg font-bold">Packing suggestions</h2></div><ul className="muted mt-4 list-inside list-disc space-y-2">{(it.packing_suggestions || []).map((t) => <li key={t}>{t}</li>)}</ul></Card>
          <Card><div className="flex items-center gap-2"><ListChecks className="text-coral" size={18} /><h2 className="text-lg font-bold">Alternative activities</h2></div><ul className="muted mt-4 list-inside list-disc space-y-2">{(it.alternative_activities || []).map((t) => <li key={t}>{t}</li>)}</ul></Card>
          <Card><div className="flex items-center gap-2"><Hotel className="text-ocean" size={18} /><h2 className="text-lg font-bold">Important disclaimer</h2></div><p className="muted mt-3">Prices, travel durations and availability shown in this itinerary are AI estimates. Verify current prices, weather, opening hours and bookings before travelling. No hotel or ticket has been reserved by this application.</p></Card>
        </div>
      )}
      {tab === 'Assistant' && <AssistantPanel tripId={id} />}
    </div>
  )
}
