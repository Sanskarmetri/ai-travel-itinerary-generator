import { Link } from 'react-router-dom'
import { BrainCircuit, Database, GitBranch, Globe2, Mail, Network, ShieldCheck, Workflow } from 'lucide-react'

const features = [
  [Workflow, 'n8n automation', 'A webhook-driven workflow validates input, checks dates, fetches weather and places, calls Gemini, checks the budget and returns structured JSON.'],
  [BrainCircuit, 'Gemini AI', 'A strict system prompt produces a structured day-wise plan. Structured output is parsed and validated before display.'],
  [Database, 'SQLite storage', 'Requests, itineraries and assistant conversations are stored locally for revisit and analysis.'],
  [Globe2, 'Open-Meteo weather', 'Live weather is used when reachable. Otherwise the UI says so instead of inventing conditions.'],
  [Network, 'Mock modes', 'Without credentials, a deterministic local engine and n8n fallback generate clearly-labelled estimates so the project remains demonstrable.'],
  [ShieldCheck, 'Honest budgets', 'The optimizer flags overspend, swaps expensive items for cheaper ideas and never claims a plan fits when it does not.'],
]

export default function About() {
  return (
    <div className="space-y-10">
      <section className="rounded-[2rem] bg-gradient-to-br from-[#073b4c] to-ocean p-8 text-white sm:p-12"><p className="text-xs font-bold uppercase tracking-[.2em] text-amber-200">ABOUT THE PROJECT</p><h1 className="mt-3 text-3xl font-black sm:text-5xl">AI-Based Travel Itinerary Generator</h1><p className="mt-4 max-w-3xl text-white/75">A college engineering project demonstrating full-stack development, generative AI prompt engineering and low-code workflow orchestration with n8n.</p><Link to="/plan" className="btn-coral mt-7">Try the planner</Link></section>
      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{features.map(([Icon, title, text]) => <div key={title} className="card"><Icon className="text-coral" size={22} /><h3 className="mt-4 font-bold">{title}</h3><p className="muted mt-2 text-xs">{text}</p></div>)}</section>
      <section className="card"><h2 className="text-xl font-bold">Academic objectives</h2><ol className="muted mt-4 list-inside list-decimal space-y-2 text-sm"><li>Design a responsive travel-planning interface with React, Vite and Tailwind CSS.</li><li>Build a validated REST API with FastAPI and persistent SQLite storage.</li><li>Architect an n8n automation pipeline with webhooks, HTTP requests and error handling.</li><li>Engineer a robust Gemini prompt returning strictly structured JSON.</li><li>Implement honest budget validation and optimization with transparent estimates.</li><li>Document setup, architecture, API, workflow and test results for submission.</li></ol></section>
      <section className="card flex flex-wrap items-center justify-between gap-4"><div><h3 className="font-bold">Want the technical details?</h3><p className="muted mt-1">Architecture, workflow guide, API reference and testing report are in the project’s docs/ folder.</p></div><Link to="/settings" className="btn-ghost">View integration status</Link></section>
    </div>
  )
}
