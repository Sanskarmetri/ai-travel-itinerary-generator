import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import { CalendarDays, Users2, Wallet } from 'lucide-react'
import { inr } from '../utils/format.js'
import { Badge } from './ui.jsx'

const colors = ['#0f6e7d', '#ff7a59', '#f5b544', '#8b7cf6', '#94a3b8']

function Metric({ icon: Icon, label, value, detail }) {
  return (
    <div className="rounded-2xl bg-slate-50 p-3 dark:bg-white/5">
      <p className="flex items-center gap-1 text-[11px] uppercase tracking-wide text-slate-500 dark:text-slate-400"><Icon size={12} /> {label}</p>
      <p className="mt-1 text-lg font-black">{value}</p>
      {detail && <p className="mt-0.5 text-[11px] text-slate-400">{detail}</p>}
    </div>
  )
}

export default function BudgetPanel({ itinerary, budget, travellers = 1 }) {
  const breakdown = itinerary?.budget_breakdown || {}
  const estimate = Number(breakdown.total || 0)
  const statedBudget = Number(budget || 0)
  const fits = itinerary?.budget_verdict?.fits_budget ?? estimate <= statedBudget
  const insights = itinerary?.budget_insights || {}
  const data = Object.entries(breakdown)
    .filter(([key, value]) => key !== 'total' && typeof value === 'number' && value > 0)
    .map(([name, value]) => ({ name: name.replace(/_/g, ' '), key: name, value }))
  const totalForPercent = Math.max(1, estimate)

  return (
    <div className="space-y-5">
      <div className="grid gap-3 sm:grid-cols-3">
        <Metric icon={Wallet} label="Total estimate" value={inr(estimate)} detail={`Stated budget ${inr(statedBudget)}`} />
        <Metric icon={Users2} label="Per traveller" value={inr(insights.per_person ?? (estimate / Math.max(1, travellers)))} detail={insights.budget_per_person ? `Budget allows ${inr(insights.budget_per_person)}` : 'Arithmetic from this estimate'} />
        <Metric icon={CalendarDays} label="Per person / day" value={inr(insights.per_person_per_day ?? estimate)} detail={insights.per_day ? `${inr(insights.per_day)} per day overall` : 'Planning figure only'} />
      </div>

      <div className="grid gap-4 lg:grid-cols-[.9fr_1.1fr]">
        <div className="card">
          <div className="flex items-start justify-between gap-3"><div><h3 className="text-lg font-bold">Budget breakdown</h3><p className="muted mt-1">AI estimates in Indian Rupees</p></div><Badge tone={fits ? 'teal' : 'rose'}>{fits ? 'Within budget' : 'Over budget'}</Badge></div>
          {data.length > 0 ? (
            <div className="mt-2 h-52">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart><Pie data={data} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={55} outerRadius={80} paddingAngle={3}>{data.map((_, i) => <Cell key={i} fill={colors[i % colors.length]} />)}</Pie><Tooltip formatter={(v) => inr(v)} /></PieChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="muted mt-6 rounded-2xl bg-amber-50 p-4 text-xs text-amber-800 dark:bg-amber-500/10 dark:text-amber-200">No positive category estimates were returned, so a chart is not shown. The plan is not claimed to fit the budget.</p>
          )}
          <div className="mt-2 space-y-2">
            {data.map((d, i) => (
              <div key={d.name} className="flex items-center justify-between gap-3 text-sm">
                <span className="flex min-w-0 items-center gap-2"><span className="h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: colors[i % colors.length] }} /><span className="truncate capitalize">{d.name}</span><span className="text-[11px] text-slate-400">{Math.round((d.value / totalForPercent) * 100)}%</span></span>
                <span className="shrink-0 font-semibold">{inr(d.value)}</span>
              </div>
            ))}
            <div className="flex items-center justify-between border-t border-slate-200 pt-3 text-base font-bold dark:border-white/10"><span>Estimated total</span><span>{inr(estimate)}</span></div>
            <div className="flex items-center justify-between text-sm text-slate-500"><span>Your budget</span><span>{inr(statedBudget)}</span></div>
            <div className="flex items-center justify-between text-xs text-slate-400"><span>Headroom</span><span className={Number(insights.headroom ?? (statedBudget - estimate)) < 0 ? 'font-semibold text-rose-500' : 'font-semibold text-teal-600'}>{inr(insights.headroom ?? (statedBudget - estimate))}</span></div>
          </div>
        </div>
        <div className="space-y-4">
          <div className={`rounded-3xl border p-5 ${fits ? 'border-teal-200 bg-teal-50/70 dark:border-teal-500/30 dark:bg-teal-500/10' : 'border-rose-200 bg-rose-50/70 dark:border-rose-500/30 dark:bg-rose-500/10'}`}>
            <h3 className="font-bold">{fits ? 'This plan fits your budget' : 'This plan currently exceeds your budget'}</h3>
            <p className="mt-1 text-sm opacity-80">{itinerary?.budget_verdict?.message || 'Budget check applied to all estimated costs.'}</p>
            {estimate > 0 && statedBudget > 0 && <div className="mt-4"><div className="h-2 overflow-hidden rounded-full bg-black/10"><div className={`h-full rounded-full ${fits ? 'bg-teal-500' : 'bg-rose-500'}`} style={{ width: `${Math.min(100, (estimate / statedBudget) * 100)}%` }} /></div><p className="mt-2 text-xs">{inr(estimate)} estimated vs {inr(statedBudget)} available · {Math.max(0, estimate - statedBudget) ? `${inr(estimate - statedBudget)} over` : `${inr(statedBudget - estimate)} left`}</p></div>}
            <p className="mt-3 text-[11px] opacity-70">{insights.note || 'All values are planning estimates, not booking quotes.'}</p>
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
    </div>
  )
}
