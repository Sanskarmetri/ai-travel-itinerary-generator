import { useState } from 'react'
import { CheckCircle2, Info, MapPinned, Route, Sparkles, TriangleAlert } from 'lucide-react'
import { api } from '../api/client.js'
import { Card } from './ui.jsx'
import TripMap from './TripMap.jsx'

function Stat({ label, value, detail }) {
  return (
    <div className="rounded-2xl bg-slate-50 p-4 dark:bg-white/5">
      <p className="text-[11px] uppercase tracking-wide text-slate-500 dark:text-slate-400">{label}</p>
      <p className="mt-1 text-lg font-black">{value}</p>
      {detail && <p className="mt-1 text-[11px] text-slate-400">{detail}</p>}
    </div>
  )
}

export default function MapPanel({ trip, onOptimized }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const itinerary = trip.itinerary || {}
  const route = itinerary.route || {}
  const hasRoute = Boolean(route.available)

  async function optimize() {
    setBusy(true)
    setError('')
    try {
      const result = await api.optimizeRoute(trip.id)
      onOptimized?.(result.trip)
    } catch (err) {
      setError(err.message || 'Route optimization failed')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-5">
      <Card>
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-2"><MapPinned className="text-coral" size={18} /><h2 className="text-lg font-bold">Interactive route map</h2></div>
            <p className="muted mt-1 text-xs">Markers come from Google Places when configured, otherwise from the documented curated coordinates. Unknown stops are not plotted.</p>
          </div>
          <button
            type="button"
            onClick={optimize}
            disabled={busy || !hasRoute || route.applied}
            className="btn-primary !px-4 !py-2.5 text-xs disabled:cursor-not-allowed disabled:opacity-60"
          >
            <Sparkles size={14} /> {route.applied ? 'Route already optimised' : busy ? 'Optimising…' : 'Optimise stop order'}
          </button>
        </div>

        {error && <div className="mt-4 flex items-start gap-2 rounded-2xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-200"><TriangleAlert size={15} /> {error}</div>}

        {hasRoute ? (
          <>
            <div className="mt-4 grid gap-3 sm:grid-cols-3">
              <Stat label="Estimated route" value={`${Number(route.total_distance_km || 0).toFixed(1)} km`} detail="Current displayed order" />
              <Stat label="Heuristic travel time" value={`${Math.round(route.estimated_minutes || 0)} min`} detail={`Local mode: ${route.mode || 'Car'}`} />
              <Stat
                label={route.applied ? 'Applied heuristic saving' : 'Potential saving'}
                value={`${Number(route.applied_savings_km ?? route.savings_km ?? 0).toFixed(1)} km`}
                detail={route.applied ? 'This order is now saved' : 'Compared with the original order'}
              />
            </div>
            <div className="mt-4 flex flex-wrap items-center gap-2 text-[11px] text-slate-500 dark:text-slate-400">
              <span className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-2.5 py-1 font-semibold text-teal-700 dark:bg-teal-500/10 dark:text-teal-300"><CheckCircle2 size={12} /> {route.applied ? 'Optimised order saved' : 'Route preview available'}</span>
              <span className="inline-flex items-center gap-1"><Info size={12} /> {route.method}</span>
            </div>
          </>
        ) : (
          <p className="mt-4 rounded-2xl bg-amber-50 p-3 text-xs text-amber-900 dark:bg-amber-500/10 dark:text-amber-100">{route.note || 'No route could be estimated for this itinerary.'}</p>
        )}
      </Card>

      <Card>
        <div className="mb-4 flex items-center gap-2"><Route className="text-ocean" size={18} /><h2 className="text-lg font-bold">Stops and route</h2></div>
        <TripMap itinerary={itinerary} showOptimized={!route.applied} />
        <p className="mt-3 text-[11px] text-slate-400">{route.note || 'Distances are estimates only.'} OpenStreetMap tiles require an internet connection.</p>
      </Card>
    </div>
  )
}
