import { useState } from 'react'
import { ChevronDown, ExternalLink, Info, MapPin, Sparkles, Star } from 'lucide-react'
import { Card } from './ui.jsx'
import { inr, titleCase } from '../utils/format.js'

function ScoreBar({ value }) {
  return (
    <div className="mt-3">
      <div className="flex items-center justify-between text-[11px] text-slate-500 dark:text-slate-400">
        <span>Calculated match</span><span className="font-bold text-ocean dark:text-teal-300">{value.toFixed(1)} / 100</span>
      </div>
      <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-slate-100 dark:bg-white/10">
        <div className="h-full rounded-full bg-gradient-to-r from-teal-500 to-coral" style={{ width: `${Math.max(2, Math.min(100, value))}%` }} />
      </div>
    </div>
  )
}

export default function RecommendationPanel({ itinerary }) {
  const [openId, setOpenId] = useState('')
  const recs = itinerary.recommendations || []
  const model = itinerary.recommendation_model || {}

  if (!recs.length) {
    return (
      <Card>
        <div className="flex items-center gap-2"><Sparkles className="text-coral" size={18} /><h2 className="text-lg font-bold">Personalised recommendations</h2></div>
        <p className="muted mt-3 text-sm">{itinerary.recommendation_note || 'No recommendations are available for this destination yet. The engine does not invent places outside its documented dataset.'}</p>
        <p className="mt-3 text-[11px] text-slate-400">Model: {model.version || 'content-tfidf-v1'} · content-based ranking</p>
      </Card>
    )
  }

  return (
    <Card>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2"><Sparkles className="text-coral" size={18} /><h2 className="text-lg font-bold">Personalised recommendations</h2></div>
          <p className="muted mt-1 text-xs">Ranked by a transparent TF-IDF content model plus budget, weather, audience and proximity features.</p>
        </div>
        <span className="chip border-ocean/20 bg-ocean/5 text-[10px] text-ocean dark:text-teal-300">MODEL {model.version || 'content-tfidf-v1'}</span>
      </div>

      <div className="mt-4 grid gap-3">
        {recs.slice(0, 4).map((place) => (
          <div key={place.id} className="rounded-2xl border border-slate-200 p-4 dark:border-white/10">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="text-xs font-bold uppercase tracking-wide text-coral">{titleCase(place.category || 'place')}</p>
                <h3 className="mt-1 font-bold">{place.name}</h3>
                <p className="muted mt-1 text-xs">{place.description}</p>
                <div className="mt-2 flex flex-wrap gap-2 text-[11px] text-slate-500 dark:text-slate-400">
                  <span>Est. entry {inr(place.estimated_cost_inr || 0)}</span>
                  {place.distance_from_center_km != null && <span>· {place.distance_from_center_km} km from centre</span>}
                  <span>· Editorial prior {Number(place.editorial_popularity || 0).toFixed(2)} (not a rating)</span>
                </div>
              </div>
              <div className="text-right">
                <span className="inline-flex items-center gap-1 rounded-xl bg-teal-50 px-2.5 py-1 text-sm font-black text-teal-700 dark:bg-teal-500/10 dark:text-teal-300"><Star size={13} /> {Number(place.score || 0).toFixed(1)}</span>
                <a href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${place.name}, ${place.destination || itinerary.destination}`)}`} target="_blank" rel="noreferrer" className="mt-2 flex items-center justify-end gap-1 text-[11px] font-semibold text-ocean hover:underline dark:text-teal-300"><MapPin size={11} /> Map <ExternalLink size={10} /></a>
              </div>
            </div>
            <ScoreBar value={Number(place.score || 0)} />
            <button type="button" onClick={() => setOpenId(openId === place.id ? '' : place.id)} className="mt-3 inline-flex items-center gap-1 text-[11px] font-semibold text-slate-500 hover:text-ocean dark:text-slate-400">
              <Info size={12} /> Why this recommendation? <ChevronDown size={12} className={openId === place.id ? 'rotate-180 transition' : 'transition'} />
            </button>
            {openId === place.id && (
              <div className="mt-3 rounded-xl bg-slate-50 p-3 text-xs dark:bg-white/5">
                <ul className="list-inside list-disc space-y-1.5 text-slate-600 dark:text-slate-300">
                  {(place.reasons || []).map((reason, index) => <li key={`${place.id}-${index}`}>{reason}</li>)}
                </ul>
                <p className="mt-3 text-[10px] text-slate-400">{place.score_explanation}</p>
              </div>
            )}
          </div>
        ))}
      </div>
      <p className="mt-4 text-[11px] text-slate-400">{itinerary.recommendation_note || 'Recommendations are calculated from a documented editorial dataset and your stated preferences. They are not live ratings, reviews, availability, or prices.'}</p>
    </Card>
  )
}
