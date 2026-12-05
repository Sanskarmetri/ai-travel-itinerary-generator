import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { ArrowLeft, ArrowRight, CheckCircle2, LockKeyhole, Mail, Sparkles, TriangleAlert, UserRound } from 'lucide-react'
import { api } from '../api/client.js'
import { useAuth } from '../auth/AuthContext.jsx'
import { ErrorBox, Spinner } from '../components/ui.jsx'

export default function Login() {
  const navigate = useNavigate()
  const location = useLocation()
  const { user, login, register } = useAuth()
  const [mode, setMode] = useState(location.state?.mode === 'register' ? 'register' : 'login')
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [config, setConfig] = useState(null)

  useEffect(() => {
    api.config().then(setConfig).catch(() => setConfig(null))
  }, [])

  useEffect(() => {
    if (user) navigate(location.state?.from || '/dashboard', { replace: true })
  }, [user, navigate, location.state])

  const authEnabled = config?.features?.authentication

  function set(key, value) {
    setForm((current) => ({ ...current, [key]: value }))
  }

  async function submit(event) {
    event.preventDefault()
    setError('')
    setBusy(true)
    try {
      if (mode === 'register') {
        await register(form.name, form.email, form.password)
      } else {
        await login(form.email, form.password)
      }
      navigate(location.state?.from || '/dashboard', { replace: true })
    } catch (err) {
      setError(err.message || 'Authentication failed')
    } finally {
      setBusy(false)
    }
  }

  if (!config) return <div className="grid place-items-center py-32"><Spinner /></div>

  return (
    <div className="mx-auto max-w-5xl">
      <Link to="/" className="inline-flex items-center gap-2 text-sm font-semibold text-ocean hover:underline dark:text-teal-300"><ArrowLeft size={15} /> Back home</Link>
      <div className="mt-6 grid overflow-hidden rounded-[2rem] border border-slate-200 bg-white/80 shadow-float backdrop-blur dark:border-white/10 dark:bg-slate-900/60 md:grid-cols-[.9fr_1.1fr]">
        <div className="relative overflow-hidden bg-gradient-to-br from-[#073b4c] via-[#0f6e7d] to-teal-800 p-8 text-white sm:p-10">
          <div className="hero-grid absolute inset-0" />
          <div className="relative">
            <span className="grid h-12 w-12 place-items-center rounded-2xl bg-white/10 ring-1 ring-white/20"><Sparkles size={23} /></span>
            <h1 className="mt-6 text-3xl font-black leading-tight">Keep every journey in one private companion.</h1>
            <p className="mt-4 text-sm leading-relaxed text-white/70">Create an account to associate new itineraries with you. Anonymous planning still works, but account trips are isolated from anonymous visitors.</p>
            <ul className="mt-7 space-y-3 text-sm text-white/80">
              {['Your trips are scoped to your account', 'Passwords are hashed with PBKDF2-SHA256', 'Tokens expire and are stored only in this browser'].map((item) => (
                <li key={item} className="flex items-start gap-2"><CheckCircle2 size={16} className="mt-0.5 shrink-0 text-teal-300" /> {item}</li>
              ))}
            </ul>
          </div>
        </div>

        <div className="p-6 sm:p-9">
          <p className="text-xs font-bold uppercase tracking-[.2em] text-coral">ACCOUNT</p>
          <h2 className="mt-2 text-2xl font-black">{mode === 'login' ? 'Welcome back' : 'Create your account'}</h2>
          <p className="muted mt-2 text-sm">{mode === 'login' ? 'Sign in to see only your own itineraries.' : 'Use at least 8 characters for your password.'}</p>

          {!authEnabled && (
            <div className="mt-5 flex items-start gap-2 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-100">
              <TriangleAlert size={16} className="mt-0.5 shrink-0" />
              <span>Accounts are disabled because <code>AUTH_SECRET</code> is not set on the backend. The application remains usable in anonymous mode; the admin can enable accounts in <code>.env</code>.</span>
            </div>
          )}

          {error && <div className="mt-5"><ErrorBox>{error}</ErrorBox></div>}

          <form onSubmit={submit} className="mt-6 space-y-4">
            {mode === 'register' && (
              <div>
                <label className="label"><UserRound size={12} className="inline" /> Display name</label>
                <input className="input" required minLength={2} maxLength={80} value={form.name} onChange={(e) => set('name', e.target.value)} placeholder="Sanskar" />
              </div>
            )}
            <div>
              <label className="label"><Mail size={12} className="inline" /> Email</label>
              <input className="input" type="email" required value={form.email} onChange={(e) => set('email', e.target.value)} placeholder="you@example.com" />
            </div>
            <div>
              <label className="label"><LockKeyhole size={12} className="inline" /> Password</label>
              <input className="input" type="password" required minLength={mode === 'register' ? 8 : 1} maxLength={128} value={form.password} onChange={(e) => set('password', e.target.value)} placeholder="••••••••" />
            </div>
            <button type="submit" disabled={busy || !authEnabled} className="btn-primary w-full !py-3.5">{busy ? 'Please wait…' : mode === 'login' ? 'Sign in' : 'Create account'} <ArrowRight size={16} /></button>
          </form>

          <button type="button" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError('') }} className="mt-5 text-sm font-semibold text-ocean hover:underline dark:text-teal-300">
            {mode === 'login' ? 'Need an account? Create one' : 'Already have an account? Sign in'}
          </button>
          <p className="mt-6 text-[11px] text-slate-400">No password or token is ever sent to a third party. This local demo stores accounts in the configured SQLite database.</p>
        </div>
      </div>
    </div>
  )
}
