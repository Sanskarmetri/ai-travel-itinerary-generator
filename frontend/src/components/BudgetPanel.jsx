import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import { inr } from '../utils/format.js'
import { Badge } from './ui.jsx'

const colors = ['#0f6e7d', '#ff7a59', '#f5b544', '#8b7cf6', '#94a3b8']

export default function BudgetPanel({ itinerary, budget }) {
  const breakdown = itinerary?.budget_breakdown || {}
  const estimate = Number(breakdown.total || 0)
  const fits = itinerary?.budget_verdict?.fits_budget ?? estimate <= budget
  const data = Object.entries(breakdown)
    .filter(([key]) => key !== 'total' && typeof breakdown[key] === 'number')
    .map(([name, value]) => ({ name: name.replace(/_/g, ' '), value }))

  return (
    <div className="grid gap-4 lg:grid-cols-[.9fr_1.1fr]">
      <div className="card">
        <div className="flex items-start justify-between gap-3"><div><h3 className="text-lg font-bold">Budget breakdown</h3><p className="muted mt-1">AI estimates in Indian Rupees</p></div><Badge tone={fits ? 'teal' : 'rose'}>{fits ? 'Within budget' : 'Over budget'}</Badge></div>
        <div className="mt-2 h-52">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart><Pie data={data} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={55} outerRadius={80} paddingAngle={3}>{data.map((_, i) => <Cell key={i} fill={colors[i % colors.length]} />)}</Pie><Tooltip formatter={(v) => inr(v)} /></PieChart>
          </ResponsiveContainer>
        </div>
        <div className="mt-2 space-y-2">
          {data.map((d, i) => <div key={d.name} className="flex items-center justify-between text-sm"><span className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full" style={{ background: colors[i % colors.length] }} />{d.name}</span><span className="font-semibold">{inr(d.value)}</span></div>)}
          <div className="flex items-center justify-between border-t border-slate-200 pt-3 text-base font-bold dark:border-white/10"><span>Estimated total</span><span>{inr(estimate)}</span></div>
          <div className="flex items-center justify-between text-sm text-slate-500"><span>Your budget</span><span>{inr(budget)}</span></div>
        </div>
      </div>
      <div className="space-y-4">
        <div className={`rounded-3xl border p-5 ${fits ? 'border-teal-200 bg-teal-50/70 dark:border-teal-500/30 dark:bg-teal-500/10' : 'border-rose-200 bg-rose-50/70 dark:border-rose-500/30 dark:bg-rose-500/10'}`}>
          <h3 className="font-bold">{fits ? 'This plan fits your budget' : 'This plan currently exceeds your budget'}</h3>
          <p className="mt-1 text-sm opacity-80">{itinerary?.budget_verdict?.message || 'Budget check applied to all estimated costs.'}</p>
          {estimate > 0 && <div className="mt-4"><div className="h-2 overflow-hidden rounded-full bg-black/10"><div className={`h-full rounded-full ${fits ? 'bg-teal-500' : 'bg-rose-500'}`} style={{ width: `${Math.min(100, (estimate / budget) * 100)}%` }} /></div><p className="mt-2 text-xs">{inr(estimate)} estimated vs {inr(budget)} available · {Math.max(0, estimate - budget) ? `${inr(Math.max(0, estimate - budget))} over` : `${inr(Math.max(0, budget - estimate))} left`}</p></div>}
        </div>
        {itinerary?.optimizations?.length > 0 && (
          <div className="card">
            <h3 className="font-bold">Budget optimization applied</h3>
            <div className="mt-3 space-y-3">{itinerary.optimizations.map((o, i) => <div key={i} className="rounded-2xl bg-slate-50 p-3 text-sm dark:bg-white/5"><p className="font-semibold">{o.action || o.title || `Change ${i + 1}`}</p><p className="muted mt-1">{o.reason || o.detail}</p>{o.savings ? <p className="mt-1 text-xs font-semibold text-teal-600">Estimated saving: {inr(o.savings)}</p> : null}</div>)}</div>
          </div>
        )}
        {itinerary?.budget_verdict?.recommendations?.length > 0 && (
          <div className="card"><h3 className="font-bold">How to bring it down</h3><ul className="muted mt-3 list-inside list-disc space-y-1">{itinerary.budget_verdict.recommendations.map((r) => <li key={r}>{r}</li>)}</ul></div>
        )}
      </div>
    </div>
  )
}
