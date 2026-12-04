import { useEffect, useState } from 'react'
import { CheckCircle2, KeyRound, Mail, Moon, Server, Sun, TriangleAlert, Database } from 'lucide-react'
import { api } from '../api/client.js'
import { Badge, Card, ErrorBox, Spinner } from '../components/ui.jsx'

function Status({ ok, label, detail }) {
  return <div className="flex items-start gap-3 rounded-2xl border border-slate-200 p-4 dark:border-white/10"><span className={ok ? 'text-teal-600' : 'text-amber-600'}>{ok ? <CheckCircle2 size={18} /> : <TriangleAlert size={18} />}</span><div><p className="text-sm font-semibold">{label}</p><p className="muted text-xs">{detail}</p></div><span className="ml-auto"><Badge tone={ok ? 'teal' : 'amber'}>{ok ? 'Ready' : 'Not configured'}</Badge></span></div>
}

export default function Settings() {
  const [config, setConfig] = useState(null)
  const [error, setError] = useState('')
  const [dark, setDark] = useState(() => document.documentElement.classList.contains('dark'))
  useEffect(() => { api.config().then(setConfig).catch((e) => setError(e.message)) }, [])
  if (error) return <ErrorBox>{error}</ErrorBox>
  if (!config) return <div className="grid place-items-center py-32"><Spinner /></div>

  function toggleDark() {
    const root = document.documentElement
    const next = root.classList.toggle('dark')
    localStorage.setItem('wanderly-theme', next ? 'dark' : 'light')
    setDark(next)
  }

  const s = config.services || {}
  return (
    <div className="grid gap-6 lg:grid-cols-[1.1fr_.8fr]">
      <div className="space-y-6">
        <div><p className="text-xs font-bold uppercase tracking-[.2em] text-coral">SETTINGS</p><h1 className="section-title mt-2">Integrations & preferences</h1><p className="muted mt-2">Configuration is read from backend environment variables. No API keys are exposed to the browser.</p></div>
        <Card><h2 className="text-lg font-bold">Service status</h2><div className="mt-4 space-y-3">
          <Status ok={s.n8n} label="n8n workflow webhook" detail={s.n8n ? 'The backend will delegate generation to your n8n workflow.' : 'Using local fallback. Import the workflow and set N8N_WEBHOOK_URL to enable it.'} />
          <Status ok={s.gemini} label="Google Gemini API" detail={s.gemini ? 'AI generation is available.' : 'No GEMINI_API_KEY found. The local estimation engine produces clearly-labelled mock itineraries.'} />
          <Status ok={s.weather} label="Open-Meteo weather" detail={s.weather ? 'Live forecasts are available without an API key.' : 'Weather service unreachable; itineraries will note this explicitly.'} />
          <Status ok={s.places} label="Google Places API" detail={s.places ? 'Place enrichment is enabled in n8n.' : 'Optional. Set GOOGLE_PLACES_API_KEY in n8n to enrich results.'} />
          <Status ok={s.email} label="Email delivery (SMTP)" detail={s.email ? 'SMTP configured; PDF itineraries can be emailed.' : 'Optional. Set SMTP_* variables in backend/.env to enable delivery.'} />
        </div></Card>
        <Card><h2 className="text-lg font-bold">Runtime information</h2><div className="muted mt-3 space-y-2 text-xs"><p>Backend: {config.backend?.name} {config.backend?.version}</p><p>Database: SQLite · {config.backend?.database}</p><p>Generation mode: {config.active_mode}</p><p>Gemini model: {config.gemini_model || 'not configured'}</p><p>Structured AI validation: {config.features?.structured_ai_validation ? 'enabled' : 'off'}</p></div></Card>
      </div>
      <div className="space-y-6">
        <Card><h2 className="text-lg font-bold">Appearance</h2><button onClick={toggleDark} className="btn-ghost mt-4 w-full justify-between">{dark ? <><Moon size={16} /> Dark mode enabled</> : <><Sun size={16} /> Light mode enabled</>}<span className="text-xs text-slate-400">Toggle</span></button><p className="muted mt-3 text-xs">Preference is stored only in this browser.</p></Card>
        <Card><h2 className="text-lg font-bold">How to enable AI</h2><ol className="muted mt-3 list-inside list-decimal space-y-2 text-xs"><li>Copy .env.example to backend/.env.</li><li>Add your GEMINI_API_KEY (Google AI Studio).</li><li>Optionally start n8n via docker compose and import n8n/travel_itinerary_workflow.json.</li><li>Set N8N_WEBHOOK_URL to the workflow webhook path.</li><li>Restart the backend. This page will update automatically.</li></ol></Card>
        <Card><div className="flex items-center gap-2"><KeyRound className="text-coral" size={18} /><h2 className="font-bold">Security note</h2></div><p className="muted mt-2 text-xs">Keys are read server-side only. The frontend never receives credentials. The internal n8n→backend callback uses a shared token.</p></Card>
      </div>
    </div>
  )
}
