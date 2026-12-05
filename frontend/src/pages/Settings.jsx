import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { BrainCircuit, CheckCircle2, KeyRound, MapPinned, Moon, Route, ShieldCheck, Sun, TriangleAlert, UserRound } from 'lucide-react'
import { api } from '../api/client.js'
import { useAuth } from '../auth/AuthContext.jsx'
import { Badge, Card, ErrorBox, Spinner } from '../components/ui.jsx'

function Status({ ok, label, detail }) {
  return <div className="flex items-start gap-3 rounded-2xl border border-slate-200 p-4 dark:border-white/10"><span className={ok ? 'text-teal-600' : 'text-amber-600'}>{ok ? <CheckCircle2 size={18} /> : <TriangleAlert size={18} />}</span><div><p className="text-sm font-semibold">{label}</p><p className="muted text-xs">{detail}</p></div><span className="ml-auto"><Badge tone={ok ? 'teal' : 'amber'}>{ok ? 'Ready' : 'Not configured'}</Badge></span></div>
}

export default function Settings() {
  const { user, logout } = useAuth()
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
        <Card>
          <h2 className="text-lg font-bold">Companion features</h2>
          <p className="muted mt-1 text-xs">Feature flags are reported by the backend, not hard-coded in this page.</p>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {[
              [BrainCircuit, 'ML recommendations', config.features?.ml_recommendations, config.features?.ml_model || 'content ranker'],
              [MapPinned, 'Interactive maps', config.features?.maps, config.features?.map_provider || 'Leaflet'],
              [Route, 'Route estimates', Boolean(config.features?.route_estimates), config.features?.route_estimates || 'heuristic'],
              [ShieldCheck, 'Structured AI validation', config.features?.structured_ai_validation, 'Pydantic schema'],
              [UserRound, 'Authentication', config.features?.authentication, config.features?.authentication ? 'enabled' : 'not enabled yet'],
            ].map(([Icon, label, enabled, detail]) => (
              <div key={label} className="flex items-start gap-3 rounded-2xl bg-slate-50 p-3 dark:bg-white/5">
                <Icon size={17} className={enabled ? 'text-teal-600' : 'text-slate-400'} />
                <div className="min-w-0"><p className="text-sm font-semibold">{label}</p><p className="mt-0.5 break-words text-[11px] text-slate-500">{detail}</p></div>
                <span className="ml-auto"><Badge tone={enabled ? 'teal' : 'slate'}>{enabled ? 'On' : 'Off'}</Badge></span>
              </div>
            ))}
          </div>
        </Card>
        <Card><h2 className="text-lg font-bold">Runtime information</h2><div className="muted mt-3 space-y-2 text-xs"><p>Backend: {config.backend?.name} {config.backend?.version}</p><p>Database: SQLite · {config.backend?.database}</p><p>Generation mode: {config.active_mode}</p><p>Gemini model: {config.gemini_model || 'not configured'}</p><p>Structured AI validation: {config.features?.structured_ai_validation ? 'enabled' : 'off'}</p></div></Card>
      </div>
      <div className="space-y-6">
        <Card>
          <div className="flex items-center gap-2"><UserRound className="text-coral" size={18} /><h2 className="text-lg font-bold">Account</h2></div>
          {user ? (
            <>
              <div className="mt-4 flex items-center gap-3 rounded-2xl bg-slate-50 p-3 dark:bg-white/5"><span className="grid h-11 w-11 place-items-center rounded-full bg-gradient-to-br from-ocean to-coral text-sm font-black text-white">{(user.name || user.email).slice(0, 1).toUpperCase()}</span><div className="min-w-0"><p className="truncate text-sm font-bold">{user.name}</p><p className="truncate text-xs text-slate-500">{user.email}</p></div></div>
              <button type="button" onClick={logout} className="btn-ghost mt-3 w-full">Sign out</button>
              <p className="muted mt-2 text-[11px]">New itineraries are associated with this account; anonymous visitors cannot read them.</p>
            </>
          ) : (
            <>
              <p className="muted mt-3 text-xs">Browsing anonymously. Accounts are optional but keep trip data private.</p>
              <Link to="/login" className="btn-primary mt-4 w-full !py-2.5 text-xs">Sign in / create account</Link>
              <p className="muted mt-2 text-[11px]">Registration is only available when the operator sets <code>AUTH_SECRET</code>.</p>
            </>
          )}
        </Card>
        <Card><h2 className="text-lg font-bold">Appearance</h2><button onClick={toggleDark} className="btn-ghost mt-4 w-full justify-between">{dark ? <><Moon size={16} /> Dark mode enabled</> : <><Sun size={16} /> Light mode enabled</>}<span className="text-xs text-slate-400">Toggle</span></button><p className="muted mt-3 text-xs">Preference is stored only in this browser.</p></Card>
        <Card><h2 className="text-lg font-bold">How to enable integrations</h2><ol className="muted mt-3 list-inside list-decimal space-y-2 text-xs"><li>Copy .env.example to backend/.env.</li><li>Add your GEMINI_API_KEY (Google AI Studio) and optionally GOOGLE_PLACES_API_KEY.</li><li>Set a long random AUTH_SECRET to enable accounts (for example <code>openssl rand -hex 32</code>).</li><li>Optionally start n8n via docker compose and import the workflows in n8n/.</li><li>Set N8N_WEBHOOK_URL to the workflow webhook path.</li><li>Restart the backend. This page will update automatically.</li></ol></Card>
        <Card><div className="flex items-center gap-2"><KeyRound className="text-coral" size={18} /><h2 className="font-bold">Security note</h2></div><p className="muted mt-2 text-xs">Keys are read server-side only. The frontend never receives credentials. The internal n8n→backend callback uses a shared token.</p></Card>
      </div>
    </div>
  )
}
