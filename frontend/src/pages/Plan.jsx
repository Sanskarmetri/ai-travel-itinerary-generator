import { useMemo, useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { ArrowRight, CalendarDays, Check, Info, MapPin, Minus, Plus, Sparkles, Users, Wallet } from 'lucide-react'
import { api } from '../api/client.js'
import { destinations, interests, transportOptions, travelTypes, accommodations } from '../data/destinations.js'
import { inr, prettyDate, todayISO } from '../utils/format.js'
import { ErrorBox } from '../components/ui.jsx'

const defaultForm = {
  starting_location: 'Bengaluru',
  destination: '',
  travel_start_date: todayISO(),
  duration_days: 3,
  travellers: 2,
  budget_inr: 8000,
  travel_type: 'Friends',
  transportation: 'Bike',
  interests: ['Nature', 'Food'],
  accommodation: 'Mid-range',
  additional_requirements: '',
  send_email: false,
  email: '',
}

const plannerPresets = [
  { label: 'Weekend in nature', destination: 'Coorg', days: 2, budget: 7000, interests: ['Nature', 'Food'], transport: 'Bike', stay: 'Mid-range' },
  { label: 'Heritage & food', destination: 'Mysuru', days: 2, budget: 6000, interests: ['Historical Places', 'Food'], transport: 'Bus', stay: 'Budget' },
  { label: 'Beach reset', destination: 'Goa', days: 4, budget: 18000, interests: ['Nature', 'Food'], transport: 'Train', stay: 'Mid-range' },
]

function Counter({ label, icon: Icon, value, onChange, min, max, suffix }) {
  return (
    <div>
      <label className="label flex items-center gap-2"><Icon size={13} /> {label}</label>
      <div className="flex items-center justify-between rounded-2xl border border-slate-200 bg-white/80 p-2 dark:border-white/10 dark:bg-slate-800/60">
        <button type="button" onClick={() => onChange(Math.max(min, value - 1))} className="grid h-9 w-9 place-items-center rounded-xl bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-white/10 dark:text-white"><Minus size={15} /></button>
        <span className="text-lg font-bold">{value} <span className="text-xs font-normal text-slate-500">{suffix}</span></span>
        <button type="button" onClick={() => onChange(Math.min(max, value + 1))} className="grid h-9 w-9 place-items-center rounded-xl bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-white/10 dark:text-white"><Plus size={15} /></button>
      </div>
    </div>
  )
}

export default function Plan() {
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const [form, setForm] = useState(() => ({ ...defaultForm, destination: params.get('destination') || '' }))
  const [errors, setErrors] = useState([])
  const [busy, setBusy] = useState(false)
  const [step, setStep] = useState(0)

  useEffect(() => {
    const t = setInterval(() => setStep((s) => (s + 1) % 4), 900)
    return () => clearInterval(t)
  }, [busy])

  const set = (key, value) => setForm((f) => ({ ...f, [key]: value }))
  const toggleInterest = (id) => setForm((f) => ({ ...f, interests: f.interests.includes(id) ? f.interests.filter((i) => i !== id) : [...f.interests, id] }))
  const applyPreset = (preset) => setForm((f) => ({
    ...f,
    destination: preset.destination,
    duration_days: preset.days,
    budget_inr: preset.budget,
    interests: preset.interests,
    transportation: preset.transport,
    accommodation: preset.stay,
  }))
  const summary = useMemo(() => {
    const budget = Number(form.budget_inr) || 0
    const travellers = Math.max(1, Number(form.travellers) || 1)
    const days = Math.max(1, Number(form.duration_days) || 1)
    return {
      perPerson: budget / travellers,
      perDay: budget / days,
      perPersonPerDay: budget / (travellers * days),
    }
  }, [form.budget_inr, form.travellers, form.duration_days])

  async function submit(e) {
    e.preventDefault()
    const problems = []
    if (!form.starting_location.trim()) problems.push('Starting location is required.')
    if (!form.destination.trim()) problems.push('Destination is required.')
    if (!form.travel_start_date) problems.push('Travel start date is required.')
    else if (form.travel_start_date < todayISO()) problems.push('Travel start date cannot be in the past.')
    if (!form.duration_days || form.duration_days < 1 || form.duration_days > 15) problems.push('Duration must be between 1 and 15 days.')
    if (!form.travellers || form.travellers < 1 || form.travellers > 20) problems.push('Travellers must be between 1 and 20.')
    if (!form.budget_inr || form.budget_inr < 500) problems.push('Budget must be at least ₹500.')
    if (!form.interests.length) problems.push('Select at least one interest.')
    if (form.send_email && !/^\S+@\S+\.\S+$/.test(form.email)) problems.push('Enter a valid email address for delivery.')
    setErrors(problems)
    if (problems.length) return

    setBusy(true)
    try {
      const result = await api.generate({
        ...form,
        budget_inr: Number(form.budget_inr),
        duration_days: Number(form.duration_days),
        travellers: Number(form.travellers),
        email: form.send_email ? form.email : null,
      })
      navigate(`/trip/${result.id}`, { state: { fresh: result } })
    } catch (err) {
      setErrors([err.message || 'Could not generate the itinerary. Please try again.'])
      setBusy(false)
    }
  }

  const loadingMessages = [
    'Validating your trip details…',
    'Checking route, dates and weather…',
    'Asking Gemini to design your days…',
    'Optimizing the budget honestly…',
  ]

  if (busy) {
    return (
      <div className="mx-auto max-w-2xl py-20 text-center">
        <div className="relative mx-auto h-28 w-28"><div className="absolute inset-0 animate-ping rounded-full bg-ocean/20" /><div className="absolute inset-4 grid place-items-center rounded-full bg-gradient-to-br from-ocean to-coral text-white shadow-lg"><Sparkles size={32} /></div></div>
        <h2 className="section-title mt-8">Building your itinerary</h2>
        <p className="muted mt-3">{loadingMessages[step]}</p>
        <div className="mx-auto mt-6 h-1.5 max-w-sm overflow-hidden rounded-full bg-slate-200 dark:bg-white/10"><div className="h-full rounded-full bg-gradient-to-r from-ocean to-coral transition-all duration-700" style={{ width: `${(step + 1) * 25}%` }} /></div>
        <p className="mt-6 text-xs text-slate-400">This may take a few seconds with a live AI provider. Fallback mode is instant.</p>
      </div>
    )
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div><p className="text-xs font-bold uppercase tracking-[.2em] text-coral">TRIP BUILDER</p><h1 className="section-title mt-2">Plan your perfect getaway</h1><p className="muted mt-2">Every field helps the AI build a more realistic plan.</p></div>
        <div className="chip border-ocean/20 bg-ocean/5 text-ocean"><Info size={14} /> All costs are estimates, not live quotes</div>
      </div>

      {errors.length > 0 && <ErrorBox title="Please fix the following">{errors.map((e) => <p key={e}>• {e}</p>)}</ErrorBox>}

      <form onSubmit={submit} className="grid gap-6 lg:grid-cols-[1.5fr_.9fr]">
        <div className="space-y-6">
          <section className="card">
            <h2 className="text-lg font-bold">1. Where and when?</h2>
            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              <div><label className="label">Starting location</label><div className="relative"><MapPin className="absolute left-3.5 top-3.5 text-slate-400" size={17} /><input className="input pl-10" value={form.starting_location} onChange={(e) => set('starting_location', e.target.value)} placeholder="e.g. Bengaluru" /></div></div>
              <div><label className="label">Destination</label><div className="relative"><MapPin className="absolute left-3.5 top-3.5 text-coral" size={17} /><input className="input pl-10" value={form.destination} onChange={(e) => set('destination', e.target.value)} placeholder="e.g. Coorg" list="dest-list" /><datalist id="dest-list">{destinations.map((d) => <option key={d.name} value={d.name} />)}</datalist></div></div>
              <div><label className="label">Travel start date</label><div className="relative"><CalendarDays className="absolute left-3.5 top-3.5 text-slate-400" size={17} /><input type="date" min={todayISO()} className="input pl-10" value={form.travel_start_date} onChange={(e) => set('travel_start_date', e.target.value)} /></div></div>
              <div><label className="label">Approximate budget (INR)</label><div className="relative"><Wallet className="absolute left-3.5 top-3.5 text-slate-400" size={17} /><input type="number" min="500" step="500" className="input pl-10" value={form.budget_inr} onChange={(e) => set('budget_inr', e.target.value)} /></div></div>
              <Counter label="Travel days" icon={CalendarDays} value={form.duration_days} onChange={(v) => set('duration_days', v)} min={1} max={15} suffix="days" />
              <Counter label="Travellers" icon={Users} value={form.travellers} onChange={(v) => set('travellers', v)} min={1} max={20} suffix="people" />
            </div>
            <div className="mt-5">
              <p className="label">Start from a thoughtful preset</p>
              <div className="flex flex-wrap gap-2">{plannerPresets.map((preset) => <button type="button" key={preset.label} onClick={() => applyPreset(preset)} className="chip border-coral/20 bg-coral/5 text-coral transition hover:bg-coral/10">{preset.label}</button>)}</div>
            </div>
            <div className="mt-4 flex flex-wrap gap-2">{destinations.slice(0, 5).map((d) => <button type="button" key={d.name} onClick={() => set('destination', d.name)} className={`chip transition ${form.destination === d.name ? 'border-ocean bg-ocean text-white' : 'border-slate-200 bg-white text-slate-600 hover:border-ocean dark:border-white/10 dark:bg-white/5 dark:text-slate-300'}`}>{d.emoji} {d.name}</button>)}</div>
          </section>

          <section className="card">
            <h2 className="text-lg font-bold">2. How do you like to travel?</h2>
            <div className="mt-5">
              <label className="label">Travel type</label>
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">{travelTypes.map((t) => <button type="button" key={t} onClick={() => set('travel_type', t)} className={`rounded-2xl border px-3 py-3 text-sm font-medium transition ${form.travel_type === t ? 'border-ocean bg-ocean/10 text-ocean dark:bg-ocean/20 dark:text-white' : 'border-slate-200 text-slate-600 hover:border-ocean/50 dark:border-white/10 dark:text-slate-300'}`}>{t}</button>)}</div>
            </div>
            <div className="mt-5">
              <label className="label">Transportation</label>
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">{transportOptions.map((t) => <button type="button" key={t.id} onClick={() => set('transportation', t.id)} className={`rounded-2xl border p-3 text-left transition ${form.transportation === t.id ? 'border-ocean bg-ocean/10 dark:bg-ocean/20' : 'border-slate-200 hover:border-ocean/50 dark:border-white/10'}`}><span className="text-xl">{t.icon}</span><p className="mt-1 text-xs font-semibold">{t.id}</p><p className="text-[10px] text-slate-500">{t.hint}</p></button>)}</div>
            </div>
            <div className="mt-5">
              <label className="label">Accommodation preference</label>
              <div className="grid grid-cols-3 gap-2">{accommodations.map((a) => <button type="button" key={a.id} onClick={() => set('accommodation', a.id)} className={`rounded-2xl border p-3 text-sm font-medium transition ${form.accommodation === a.id ? 'border-ocean bg-ocean/10 text-ocean dark:bg-ocean/20 dark:text-white' : 'border-slate-200 text-slate-600 dark:border-white/10 dark:text-slate-300'}`}>{a.id}<span className="block text-[10px] font-normal text-slate-500">{a.hint}</span></button>)}</div>
            </div>
          </section>
        </div>

        <div className="space-y-6">
          <section className="card">
            <h2 className="text-lg font-bold">3. What do you enjoy?</h2>
            <p className="muted mt-1">Select one or more interests.</p>
            <div className="mt-4 space-y-2">{interests.map((i) => {
              const active = form.interests.includes(i.id)
              return <button type="button" key={i.id} onClick={() => toggleInterest(i.id)} className={`flex w-full items-center gap-3 rounded-2xl border p-3 text-left transition ${active ? 'border-ocean bg-ocean/10 dark:bg-ocean/20' : 'border-slate-200 hover:border-ocean/50 dark:border-white/10'}`}><span className="text-xl">{i.icon}</span><span className="flex-1"><span className="block text-sm font-semibold">{i.id}</span><span className="block text-[11px] text-slate-500">{i.hint}</span></span><span className={`grid h-5 w-5 place-items-center rounded-full border ${active ? 'border-ocean bg-ocean text-white' : 'border-slate-300'}`}>{active && <Check size={12} />}</span></button>
            })}</div>
          </section>

          <section className="card">
            <h2 className="text-lg font-bold">4. Anything else?</h2>
            <textarea rows="4" className="input mt-4 resize-none" placeholder="e.g. avoid early mornings, vegetarian food, kid-friendly places, no trekking…" value={form.additional_requirements} onChange={(e) => set('additional_requirements', e.target.value)} />
            <label className="mt-4 flex items-center gap-2 text-sm"><input type="checkbox" checked={form.send_email} onChange={(e) => set('send_email', e.target.checked)} className="accent-ocean" /> Email me a copy</label>
            {form.send_email && <input type="email" className="input mt-3" placeholder="you@example.com" value={form.email} onChange={(e) => set('email', e.target.value)} />}
            <button type="submit" className="btn-primary mt-6 w-full !py-4 text-base">Generate my itinerary <ArrowRight size={17} /></button>
            <p className="mt-3 text-center text-[11px] text-slate-400">Uses n8n webhook → Gemini when configured, otherwise a clearly-labelled local fallback.</p>
          </section>

          <section className="card lg:sticky lg:top-24">
            <div className="flex items-center justify-between gap-3"><h2 className="text-lg font-bold">Trip summary</h2><span className="chip border-teal-200 bg-teal-50 text-[10px] text-teal-700 dark:border-teal-500/30 dark:bg-teal-500/10 dark:text-teal-300">Live</span></div>
            <div className="mt-4 rounded-2xl bg-gradient-to-br from-ocean to-teal-800 p-4 text-white">
              <p className="text-[11px] uppercase tracking-wider text-white/60">{form.starting_location || 'From'} → {form.destination || 'Choose a destination'}</p>
              <p className="mt-1 text-xl font-black">{prettyDate(form.travel_start_date)}</p>
              <p className="mt-1 text-xs text-white/70">{form.duration_days} days · {form.travellers} traveller{Number(form.travellers) > 1 ? 's' : ''} · {form.travel_type}</p>
            </div>
            <div className="mt-3 grid grid-cols-2 gap-3 text-xs">
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-white/5"><p className="text-slate-500">Budget / person</p><p className="mt-1 font-bold">{inr(summary.perPerson)}</p></div>
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-white/5"><p className="text-slate-500">Budget / day</p><p className="mt-1 font-bold">{inr(summary.perDay)}</p></div>
              <div className="col-span-2 rounded-xl bg-slate-50 p-3 dark:bg-white/5"><p className="text-slate-500">Per person / day</p><p className="mt-1 font-bold">{inr(summary.perPersonPerDay)}</p></div>
            </div>
            <div className="mt-4 space-y-2 text-xs">
              <p className="flex items-center justify-between"><span className="text-slate-500">Interests selected</span><span className="font-semibold">{form.interests.length}</span></p>
              <p className="flex items-center justify-between"><span className="text-slate-500">Transport</span><span className="font-semibold">{form.transportation}</span></p>
              <p className="flex items-center justify-between"><span className="text-slate-500">Stay</span><span className="font-semibold">{form.accommodation}</span></p>
            </div>
            <p className="mt-3 text-[11px] text-slate-400">The final estimate is produced by the itinerary engine. This is your input budget, not a quote.</p>
          </section>
        </div>
      </form>
    </div>
  )
}
