import { Clock3, ExternalLink, MapPin, Wallet } from 'lucide-react'
import { inr, mapsLink } from '../utils/format.js'

export default function DayTimeline({ days, destination }) {
  return (
    <div className="space-y-5">
      {days.map((day) => (
        <div key={day.day} className="card overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4 dark:border-white/10">
            <div className="flex items-center gap-3"><span className="grid h-11 w-11 place-items-center rounded-2xl bg-gradient-to-br from-ocean to-teal-600 text-sm font-bold text-white">D{day.day}</span><div><h3 className="text-lg font-bold">{day.title || `Day ${day.day}`}</h3><p className="muted text-xs">{day.activities?.length || 0} planned stops</p></div></div>
            {day.estimated_day_cost ? <span className="chip border-slate-200 bg-slate-50 text-slate-600 dark:border-white/10 dark:bg-white/5 dark:text-slate-300"><Wallet size={12} /> ~{inr(day.estimated_day_cost)}</span> : null}
          </div>
          <div className="relative mt-4 pl-2">
            {day.activities?.map((a, i) => (
              <div key={`${a.time}-${a.place}-${i}`} className="relative flex gap-4 pb-6 last:pb-0">
                <div className="absolute left-[15px] top-9 h-[calc(100%-20px)] w-px bg-slate-200 dark:bg-white/10" />
                <span className="relative z-10 mt-1 grid h-8 w-8 shrink-0 place-items-center rounded-full border-2 border-white bg-ocean/10 text-[11px] font-bold text-ocean shadow dark:border-slate-900 dark:bg-ocean/30 dark:text-teal-200">{i + 1}</span>
                <div className="flex-1 rounded-2xl bg-slate-50/80 p-4 dark:bg-white/5">
                  <div className="flex flex-wrap items-center justify-between gap-2"><p className="text-xs font-bold uppercase tracking-wider text-coral">{a.time}</p><div className="flex flex-wrap gap-2 text-[11px] text-slate-500">{a.travel_duration && <span className="inline-flex items-center gap-1"><Clock3 size={12} /> {a.travel_duration}</span>}{a.estimated_cost > 0 && <span className="inline-flex items-center gap-1"><Wallet size={12} /> ~{inr(a.estimated_cost)}</span>}</div></div>
                  <p className="mt-1 font-semibold">{a.place}</p>
                  <p className="muted mt-1 text-xs">{a.description}</p>
                  <a href={mapsLink(a.place, destination)} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-xs font-semibold text-ocean hover:underline dark:text-teal-300">View on Google Maps <ExternalLink size={11} /></a>
                </div>
              </div>
            ))}
          </div>
          {day.alternative && <p className="mt-2 rounded-xl bg-amber-50 p-3 text-xs text-amber-800 dark:bg-amber-500/10 dark:text-amber-200"><strong>Rainy-day alternative:</strong> {day.alternative}</p>}
        </div>
      ))}
    </div>
  )
}
