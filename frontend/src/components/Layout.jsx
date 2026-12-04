import { useState } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import { Compass, Menu, X, Moon, Sun, Sparkles } from 'lucide-react'

const links = [
  ['/', 'Home'],
  ['/plan', 'Plan a trip'],
  ['/trips', 'Previous trips'],
  ['/saved', 'Saved'],
  ['/about', 'About'],
  ['/settings', 'Settings'],
]

function toggleTheme() {
  const root = document.documentElement
  const dark = root.classList.toggle('dark')
  localStorage.setItem('wanderly-theme', dark ? 'dark' : 'light')
}

export default function Layout({ children }) {
  const [open, setOpen] = useState(false)
  const [dark, setDark] = useState(() => document.documentElement.classList.contains('dark'))
  const location = useLocation()

  return (
    <div className="min-h-screen bg-[radial-gradient(ellipse_at_top_right,rgba(15,110,125,.12),transparent_45%),radial-gradient(ellipse_at_bottom_left,rgba(255,122,89,.10),transparent_40%)]">
      <nav className="sticky top-0 z-40 border-b border-white/50 bg-white/70 backdrop-blur-xl dark:border-white/10 dark:bg-slate-950/70">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
          <Link to="/" className="flex items-center gap-2.5">
            <span className="grid h-10 w-10 place-items-center rounded-2xl bg-gradient-to-br from-ocean to-coral text-white shadow-lg shadow-ocean/25"><Compass size={21} /></span>
            <span className="text-lg font-extrabold tracking-tight">Wanderly<span className="text-coral">.</span></span>
          </Link>
          <div className="hidden items-center gap-1 md:flex">
            {links.map(([to, label]) => (
              <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) => `rounded-full px-4 py-2 text-sm font-medium transition ${isActive ? 'bg-ocean/10 text-ocean dark:bg-white/10 dark:text-white' : 'text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-white/10'}`}>{label}</NavLink>
            ))}
          </div>
          <div className="flex items-center gap-2">
            <button onClick={() => { toggleTheme(); setDark(!dark) }} className="grid h-10 w-10 place-items-center rounded-full border border-slate-200 bg-white/70 text-slate-600 hover:bg-white dark:border-white/10 dark:bg-white/5 dark:text-slate-200" aria-label="Toggle dark mode">
              {dark ? <Sun size={17} /> : <Moon size={17} />}
            </button>
            <Link to="/plan" className="btn-primary hidden !px-4 !py-2.5 sm:inline-flex"><Sparkles size={15} /> Generate trip</Link>
            <button onClick={() => setOpen(!open)} className="grid h-10 w-10 place-items-center rounded-full border border-slate-200 bg-white/70 md:hidden dark:border-white/10 dark:bg-white/5" aria-label="Toggle menu">{open ? <X size={18} /> : <Menu size={18} />}</button>
          </div>
        </div>
        {open && (
          <div className="border-t border-slate-100 bg-white/95 px-4 py-3 md:hidden dark:border-white/10 dark:bg-slate-950/95">
            {links.map(([to, label]) => (
              <NavLink key={to} to={to} onClick={() => setOpen(false)} className={({ isActive }) => `block rounded-xl px-4 py-3 text-sm ${isActive ? 'bg-ocean/10 text-ocean' : 'text-slate-600 dark:text-slate-300'}`}>{label}</NavLink>
            ))}
          </div>
        )}
      </nav>
      <main key={location.pathname} className="mx-auto max-w-7xl px-4 pb-20 pt-8 sm:px-6 lg:px-8">{children}</main>
      <footer className="border-t border-slate-200/70 py-8 text-center text-xs text-slate-500 dark:border-white/10">
        Wanderly · AI-based travel itinerary generator using n8n & Gemini · Built for engineering project demonstration. All prices shown are AI estimates, not verified quotes.
      </footer>
    </div>
  )
}
