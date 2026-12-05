export function Card({ children, className = '' }) {
  return <div className={`card ${className}`}>{children}</div>
}

export function Badge({ children, tone = 'teal' }) {
  const tones = {
    teal: 'border-teal-200 bg-teal-50 text-teal-700 dark:border-teal-500/30 dark:bg-teal-500/10 dark:text-teal-300',
    amber: 'border-amber-200 bg-amber-50 text-amber-700 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-300',
    rose: 'border-rose-200 bg-rose-50 text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300',
    slate: 'border-slate-200 bg-slate-50 text-slate-600 dark:border-white/10 dark:bg-white/5 dark:text-slate-300',
    violet: 'border-violet-200 bg-violet-50 text-violet-700 dark:border-violet-500/30 dark:bg-violet-500/10 dark:text-violet-300',
  }
  return <span className={`chip ${tones[tone] || tones.slate}`}>{children}</span>
}

export function Spinner({ size = 'md' }) {
  const s = size === 'sm' ? 'h-4 w-4' : 'h-10 w-10'
  return <span className={`inline-block ${s} animate-spin rounded-full border-[3px] border-current border-t-transparent text-ocean`} />
}

export function ErrorBox({ title = 'Something went wrong', children }) {
  return (
    <div className="rounded-3xl border border-rose-200 bg-rose-50/80 p-5 text-rose-800 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-200">
      <p className="font-semibold">{title}</p>
      <div className="mt-1 text-sm opacity-90">{children}</div>
    </div>
  )
}

export function EmptyState({ icon, title, children, action }) {
  return (
    <div className="card flex flex-col items-center justify-center py-16 text-center">
      <div className="mb-4 grid h-16 w-16 place-items-center rounded-3xl bg-ocean/10 text-3xl">{icon}</div>
      <h3 className="text-lg font-bold">{title}</h3>
      <p className="muted mt-1 max-w-md">{children}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  )
}
