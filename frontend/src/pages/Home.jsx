import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, Sparkles, Route, CalendarDays, Wallet, CloudSun, ShieldCheck, MapPin, Wand2, BrainCircuit, LayoutDashboard, MessageCircle, MapPinned } from 'lucide-react'
import { destinations } from '../data/destinations.js'
import { api } from '../api/client.js'
import { Badge } from '../components/ui.jsx'

const steps = [
  { icon: Route, title: 'Tell us your trip', text: 'Route, dates, budget, travel style and interests in one simple form.' },
  { icon: Wand2, title: 'n8n orchestrates the magic', text: 'Validation, live weather, places, Gemini AI and budget checks run automatically.' },
  { icon: CalendarDays, title: 'Get a day-wise plan', text: 'A realistic itinerary with costs, maps links, food, stays and tips.' },
]

export default function Home() {
  const navigate = useNavigate()
  const [destination, setDestination] = useState('')
  const [config, setConfig] = useState(null)
  useEffect(() => { api.config().then(setConfig).catch(() => setConfig(null)) }, [])

  const go = (name) => navigate(`/plan?destination=${encodeURIComponent(name || destination)}`)

  return (
    <div className="space-y-20">
      <section className="relative overflow-hidden rounded-[2.5rem] bg-gradient-to-br from-[#073b4c] via-[#0f6e7d] to-[#134e4a] px-6 py-16 text-white shadow-float sm:px-12 sm:py-24">
        <div className="hero-grid pointer-events-none absolute inset-0" />
        <div className="pointer-events-none absolute -right-20 -top-24 h-96 w-96 rounded-full bg-coral/30 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-40 left-10 h-96 w-96 rounded-full bg-teal-300/20 blur-3xl" />
        <div className="relative grid items-center gap-12 lg:grid-cols-[1.15fr_.85fr]">
          <div className="animate-fadeUp">
            <span className="inline-flex items-center gap-2 rounded-full border border-white/25 bg-white/10 px-4 py-2 text-xs font-semibold tracking-wide backdrop-blur"><Sparkles size={14} /> AI TRAVEL COMPANION 2.0 · n8n + GEMINI</span>
            <h1 className="mt-7 text-4xl font-black leading-[1.08] tracking-tight sm:text-6xl">
              Your whole trip,<br /><span className="bg-gradient-to-r from-amber-200 to-coral bg-clip-text text-transparent">one intelligent companion.</span>
            </h1>
            <p className="mt-6 max-w-xl text-base leading-relaxed text-white/75 sm:text-lg">Plan, understand and improve every journey. Wanderly checks live weather, respects your budget, maps your route and explains every recommendation before you commit.</p>
            <form onSubmit={(e) => { e.preventDefault(); go() }} className="glass-strong mt-9 flex max-w-xl flex-col gap-3 rounded-3xl p-3 sm:flex-row">
              <div className="flex flex-1 items-center gap-3 px-3"><MapPin size={19} className="text-coral" /><input value={destination} onChange={(e) => setDestination(e.target.value)} placeholder="Where to? Try Coorg, Goa, Mysuru..." className="w-full bg-transparent py-2 text-sm text-white placeholder:text-white/50 focus:outline-none" list="hero-destinations" /><datalist id="hero-destinations">{destinations.map((d) => <option key={d.name} value={d.name} />)}</datalist></div>
              <button className="btn-coral whitespace-nowrap">Plan my trip <ArrowRight size={16} /></button>
            </form>
            <div className="mt-7 flex flex-wrap items-center gap-3 text-xs text-white/70">
              <Badge tone="slate">{config?.services?.gemini ? 'Gemini connected' : 'Gemini not configured — honest mock mode'}</Badge>
              <Badge tone="slate">{config?.services?.weather ? 'Live weather enabled' : 'Weather unavailable'}</Badge>
              <span className="inline-flex items-center gap-1"><ShieldCheck size={14} /> Estimates clearly labelled, never invented facts</span>
            </div>
            <Link to="/dashboard" className="mt-5 inline-flex items-center gap-2 text-sm font-semibold text-white/75 transition hover:text-white"><LayoutDashboard size={15} /> Open your travel dashboard <ArrowRight size={14} /></Link>
          </div>
          <div className="relative hidden lg:block">
            <div className="glass-strong animate-float rounded-[2rem] p-5">
              <div className="flex items-center justify-between"><div><p className="text-xs text-white/60">YOUR NEXT ESCAPE</p><p className="text-2xl font-bold">Coorg, Karnataka</p></div><span className="rounded-2xl bg-coral/90 px-3 py-2 text-xs font-bold">3 DAYS</span></div>
              <div className="mt-5 space-y-3">
                {[
                  ['09:00', 'Abbey Falls', '🌿', '25 min drive'],
                  ['12:30', 'Coffee estate walk', '☕', 'Guided estimate'],
                  ['16:00', 'Raja’s Seat sunset', '🌅', '40 min drive'],
                ].map(([time, place, icon, travel]) => (
                  <div key={place} className="flex items-center gap-3 rounded-2xl bg-white/10 p-3 backdrop-blur">
                    <span className="text-xl">{icon}</span><div className="flex-1"><p className="text-sm font-semibold">{place}</p><p className="text-xs text-white/60">{travel}</p></div><span className="text-xs text-white/70">{time}</span>
                  </div>
                ))}
              </div>
              <div className="mt-5 flex items-center justify-between border-t border-white/15 pt-4"><span className="text-xs text-white/60">Estimated total (AI)</span><span className="text-lg font-bold">₹4,850 <span className="text-xs font-normal text-white/50">/ 2 travellers</span></span></div>
            </div>
            <div className="glass-strong absolute -bottom-8 -left-10 flex items-center gap-3 rounded-2xl px-4 py-3 text-sm"><CloudSun size={22} className="text-amber-300" /><div><p className="font-semibold">Weather-aware planning</p><p className="text-xs text-slate-500 dark:text-slate-400">Open-Meteo when reachable</p></div></div>
          </div>
        </div>
      </section>

      <section>
        <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
          <div><p className="text-xs font-bold uppercase tracking-[.2em] text-coral">EXPLORE</p><h2 className="section-title mt-2">Popular destinations</h2><p className="muted mt-2">Pick a favourite to pre-fill your trip.</p></div>
          <Link to="/trips" className="btn-ghost">View previous trips <ArrowRight size={15} /></Link>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {destinations.map((d) => (
            <button key={d.name} onClick={() => go(d.name)} className={`group relative overflow-hidden rounded-3xl bg-gradient-to-br ${d.gradient} p-6 text-left text-white shadow-lg transition hover:-translate-y-1 hover:shadow-xl`}>
              <span className="absolute -right-3 -top-4 text-7xl opacity-25 transition group-hover:scale-110">{d.emoji}</span>
              <p className="text-xs opacity-75">{d.state} · {d.days} days suggested</p>
              <h3 className="mt-6 text-2xl font-bold">{d.name}</h3>
              <p className="mt-1 text-sm text-white/70">{d.tag}</p>
              <span className="mt-6 inline-flex items-center gap-1 text-xs font-semibold">Plan this trip <ArrowRight size={13} /></span>
            </button>
          ))}
        </div>
      </section>

      <section className="rounded-[2rem] border border-slate-200/80 bg-white/70 p-6 shadow-glass backdrop-blur sm:p-10 dark:border-white/10 dark:bg-white/5">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div><p className="text-xs font-bold uppercase tracking-[.2em] text-coral">NEW IN 2.0</p><h2 className="section-title mt-2">More than a generated list</h2><p className="muted mt-2 max-w-2xl">Every companion feature is backed by real application logic, with its limits stated in the interface.</p></div>
          <Link to="/dashboard" className="btn-ghost">Explore dashboard <ArrowRight size={15} /></Link>
        </div>
        <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            [BrainCircuit, 'Explainable recommendations', 'A documented TF-IDF ranker returns component scores and reasons — not invented ratings.'],
            [MapPinned, 'Interactive route map', 'Numbered stops, day colours and a heuristic order you can apply and save.'],
            [LayoutDashboard, 'Travel dashboard', 'Live totals, budget health and feature coverage calculated from your own trips.'],
            [MessageCircle, 'Context-aware assistant', 'Ask about budget, food, weather or timings using this itinerary as context.'],
          ].map(([Icon, title, text]) => (
            <div key={title} className="rounded-2xl bg-slate-50/80 p-5 dark:bg-white/5">
              <span className="grid h-11 w-11 place-items-center rounded-2xl bg-ocean/10 text-ocean dark:bg-teal-500/10 dark:text-teal-300"><Icon size={20} /></span>
              <h3 className="mt-4 text-sm font-bold">{title}</h3>
              <p className="muted mt-2 text-xs">{text}</p>
            </div>
          ))}
        </div>
      </section>

      <section>
        <p className="text-center text-xs font-bold uppercase tracking-[.2em] text-ocean dark:text-teal-300">HOW IT WORKS</p>
        <h2 className="section-title mt-2 text-center">Your trip, through an intelligent pipeline</h2>
        <div className="mt-9 grid gap-4 md:grid-cols-3">
          {steps.map(({ icon: Icon, title, text }, i) => (
            <div key={title} className="card relative overflow-hidden">
              <span className="absolute right-4 top-2 text-5xl font-black text-slate-100 dark:text-white/5">{i + 1}</span>
              <span className="grid h-12 w-12 place-items-center rounded-2xl bg-ocean/10 text-ocean"><Icon size={22} /></span>
              <h3 className="mt-5 text-lg font-bold">{title}</h3>
              <p className="muted mt-2">{text}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          [Wallet, 'Budget-first', 'Every plan is checked against your budget with honest alternatives.'],
          [Route, 'Realistic timings', 'Travel time between stops is considered before scheduling activities.'],
          [CloudSun, 'Weather context', 'Live forecast from Open-Meteo when an internet connection is available.'],
          [ShieldCheck, 'Transparent data', 'AI estimates and API-verified information are always shown separately.'],
        ].map(([Icon, title, text]) => (
          <div key={title} className="glass rounded-3xl p-5"><Icon className="text-coral" size={20} /><h4 className="mt-3 font-bold">{title}</h4><p className="muted mt-1 text-xs">{text}</p></div>
        ))}
      </section>

      <section className="rounded-[2rem] bg-gradient-to-r from-ocean to-teal-800 px-8 py-12 text-center text-white shadow-float">
        <h2 className="text-3xl font-bold">Ready to go somewhere?</h2>
        <p className="mx-auto mt-3 max-w-xl text-white/75">Create your first AI-assisted itinerary in under a minute.</p>
        <button onClick={() => go('')} className="btn-coral mt-7">Start planning <ArrowRight size={16} /></button>
      </section>
    </div>
  )
}
