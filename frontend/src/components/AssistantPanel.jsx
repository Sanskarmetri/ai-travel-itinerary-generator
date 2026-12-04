import { useState } from 'react'
import { Bot, Send, User } from 'lucide-react'
import { api } from '../api/client.js'
import { Spinner } from './ui.jsx'

export default function AssistantPanel({ tripId }) {
  const [messages, setMessages] = useState([{ role: 'assistant', text: 'Hi! Ask me anything about this itinerary — timings, food, costs, packing or alternatives.' }])
  const [question, setQuestion] = useState('')
  const [busy, setBusy] = useState(false)

  async function send(e) {
    e.preventDefault()
    const q = question.trim()
    if (!q || busy) return
    setMessages((m) => [...m, { role: 'user', text: q }])
    setQuestion('')
    setBusy(true)
    try {
      const result = await api.askAssistant(tripId, q)
      setMessages((m) => [...m, { role: 'assistant', text: result.answer }])
    } catch (err) {
      setMessages((m) => [...m, { role: 'assistant', text: `I couldn't answer that right now: ${err.message}` }])
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="card flex h-[520px] flex-col">
      <div className="flex items-center gap-3 border-b border-slate-100 pb-4 dark:border-white/10"><span className="grid h-10 w-10 place-items-center rounded-2xl bg-gradient-to-br from-ocean to-coral text-white"><Bot size={19} /></span><div><h3 className="font-bold">AI travel assistant</h3><p className="muted text-xs">Follow-up questions about this trip</p></div></div>
      <div className="scrollbar-thin flex-1 space-y-3 overflow-y-auto py-4">
        {messages.map((m, i) => <div key={i} className={`flex gap-2 ${m.role === 'user' ? 'justify-end' : ''}`}>{m.role === 'assistant' && <span className="mt-1 grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-ocean/10 text-ocean"><Bot size={14} /></span>}<div className={`max-w-[80%] rounded-2xl px-4 py-2.5 text-sm ${m.role === 'user' ? 'bg-ocean text-white' : 'bg-slate-100 text-slate-700 dark:bg-white/10 dark:text-slate-200'}`}>{m.text}</div>{m.role === 'user' && <span className="mt-1 grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-slate-200 dark:bg-white/10"><User size={14} /></span>}</div>)}
        {busy && <div className="flex items-center gap-2 text-xs text-slate-500"><Spinner size="sm" /> Thinking…</div>}
      </div>
      <form onSubmit={send} className="flex gap-2 border-t border-slate-100 pt-4 dark:border-white/10"><input className="input" value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ask about food, budget, timings…" /><button className="btn-primary !px-4" disabled={busy}><Send size={15} /></button></form>
    </div>
  )
}
