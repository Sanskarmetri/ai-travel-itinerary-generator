import { Link } from 'react-router-dom'
import { BrainCircuit, Database, Globe2, MapPinned, Network, Route, ShieldCheck, Workflow } from 'lucide-react'

const features = [
  [Workflow, 'n8n automation', 'A webhook-driven workflow validates input, checks dates, fetches weather and places, calls Gemini, checks the budget and returns structured JSON.'],
  [BrainCircuit, 'Gemini AI', 'A strict system prompt produces a structured day-wise plan. Structured output is parsed and validated before display.'],
  [BrainCircuit, 'Explainable recommendations', 'A documented TF-IDF content ranker combines interests, budget, weather, audience and proximity. Every score and reason is returned.'],
  [MapPinned, 'Interactive maps', 'Leaflet renders mapped stops and route lines. Coordinates come from Google Places or the curated dataset — never invented.'],
  [Route, 'Route estimates', 'A nearest-neighbour heuristic reorders coordinate-bearing stops and reports Haversine-based distance and time estimates with their limits.'],
  [Globe2, 'Open-Meteo weather', 'Live weather is used when reachable. Otherwise the UI says so instead of inventing conditions.'],
  [Database, 'SQLite storage', 'Requests, itineraries, assistant conversations and workflow events are stored locally for revisit and analysis.'],
  [Network, 'Mock modes', 'Without credentials, a deterministic local engine and n8n fallback generate clearly-labelled estimates so the project remains demonstrable.'],
  [ShieldCheck, 'Honest budgets', 'The optimizer flags overspend, swaps expensive items for cheaper ideas and never claims a plan fits when it does not.'],
]

export default function About() {
  return (
    <div className="space-y-10">
      <section className="rounded-[2rem] bg-gradient-to-br from-[#073b4c] to-ocean p-8 text-white sm:p-12"><p className="text-xs font-bold uppercase tracking-[.2em] text-amber-200">ABOUT THE PLATFORM</p><h1 className="mt-3 text-3xl font-black sm:text-5xl">AI Travel Companion 2.0</h1><p className="mt-4 max-w-3xl text-white/75">A full-stack travel platform combining validated itinerary generation, live data enrichment, explainable recommendations, interactive maps, budget analysis and follow-up assistance — with every estimate labelled honestly.</p><div className="mt-7 flex flex-wrap gap-3"><Link to="/plan" className="btn-coral">Try the planner</Link><Link to="/dashboard" className="btn-ghost !border-white/20 !bg-white/10 !text-white">Open dashboard</Link></div></section>
      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{features.map(([Icon, title, text]) => <div key={title} className="card"><Icon className="text-coral" size={22} /><h3 className="mt-4 font-bold">{title}</h3><p className="muted mt-2 text-xs">{text}</p></div>)}</section>
      <section className="card"><h2 className="text-xl font-bold">Academic objectives</h2><ol className="muted mt-4 list-inside list-decimal space-y-2 text-sm"><li>Design a responsive travel-planning interface with React, Vite and Tailwind CSS.</li><li>Build a validated REST API with FastAPI and persistent storage.</li><li>Architect modular n8n automation with webhooks, HTTP requests, routing and error handling.</li><li>Engineer a robust Gemini prompt returning strictly structured JSON.</li><li>Implement a documented recommendation model, route heuristic and honest budget validation.</li><li>Document setup, architecture, API, testing, security and deployment for submission.</li></ol></section>
      <section className="card flex flex-wrap items-center justify-between gap-4"><div><h3 className="font-bold">Want the technical details?</h3><p className="muted mt-1">Architecture, workflow guide, API reference and testing report are in the project’s docs/ folder.</p></div><Link to="/settings" className="btn-ghost">View integration status</Link></section>
    </div>
  )
}
