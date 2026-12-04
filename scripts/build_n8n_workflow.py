"""Generate n8n/travel_itinerary_workflow.json from readable Python source.

Run: python3 scripts/build_n8n_workflow.py
No credentials are embedded; all secrets are read from n8n environment/credentials at runtime.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.prompts import SYSTEM_PROMPT  # noqa: E402


def code(name: str, js: str, x: int, y: int, notes: str = "") -> dict:
    return {
        "parameters": {"jsCode": js.strip(), "mode": "runOnceForAllItems"},
        "id": name.lower().replace(" ", "_").replace("(", "").replace(")", "")[:40],
        "name": name,
        "type": "n8n-nodes-base.code",
        "typeVersion": 2,
        "position": [x, y],
        "notes": notes,
    }


def http(name: str, method: str, url: str, x: int, y: int, *, body: str = "", headers: list | None = None, on_error: str = "stopWorkflow") -> dict:
    params = {
        "method": method,
        "url": url,
        "authentication": "none",
        "sendHeaders": bool(headers),
        "headerParameters": {"parameters": headers or []},
        "sendBody": bool(body),
        "options": {"timeout": 30000},
    }
    if body:
        params.update({"contentType": "json", "specifyBody": "json", "jsonBody": body})
    node = {
        "parameters": params,
        "id": name.lower().replace(" ", "_").replace("(", "").replace(")", "")[:40],
        "name": name,
        "type": "n8n-nodes-base.httpRequest",
        "typeVersion": 4.2,
        "position": [x, y],
    }
    if on_error != "stopWorkflow":
        node["onError"] = on_error
    return node


def if_node(name: str, condition: str, x: int, y: int) -> dict:
    return {
        "parameters": {
            "conditions": {
                "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict", "version": 2},
                "conditions": [
                    {
                        "id": "condition-1",
                        "leftValue": condition,
                        "rightValue": "",
                        "operator": {"type": "boolean", "operation": "true", "singleValue": True},
                    }
                ],
                "combinator": "and",
            },
            "options": {},
        },
        "id": name.lower().replace(" ", "_").replace("?", "")[:40],
        "name": name,
        "type": "n8n-nodes-base.if",
        "typeVersion": 2.2,
        "position": [x, y],
    }


def respond(name: str, code_number: int, body: str, x: int, y: int) -> dict:
    return {
        "parameters": {"respondWith": "json", "responseBody": body, "options": {"responseCode": code_number}},
        "id": name.lower().replace(" ", "_")[:40],
        "name": name,
        "type": "n8n-nodes-base.respondToWebhook",
        "typeVersion": 1.1,
        "position": [x, y],
    }


VALIDATE_JS = r"""
const body = ($input.first().json && $input.first().json.body) || {};
const errors = [];
const required = ['starting_location','destination','travel_start_date','duration_days','travellers','budget_inr','travel_type','transportation','interests','accommodation'];
for (const key of required) { if (body[key] === undefined || body[key] === null || body[key] === '') errors.push(key + ' is required'); }
const allowedTransport = ['Bike','Car','Bus','Train','Flight'];
const allowedStay = ['Budget','Mid-range','Luxury'];
const allowedType = ['Solo','Friends','Family','Couple'];
const allowedInterest = ['Nature','Adventure','Food','Historical Places','Shopping'];
if (body.transportation && !allowedTransport.includes(body.transportation)) errors.push('Invalid transportation');
if (body.accommodation && !allowedStay.includes(body.accommodation)) errors.push('Invalid accommodation');
if (body.travel_type && !allowedType.includes(body.travel_type)) errors.push('Invalid travel_type');
if (!Array.isArray(body.interests) || body.interests.length === 0 || !body.interests.every(i => allowedInterest.includes(i))) errors.push('Select at least one valid interest');
const days = Number(body.duration_days);
const travellers = Number(body.travellers);
const budget = Number(body.budget_inr);
if (!Number.isInteger(days) || days < 1 || days > 15) errors.push('duration_days must be 1-15');
if (!Number.isInteger(travellers) || travellers < 1 || travellers > 20) errors.push('travellers must be 1-20');
if (!Number.isFinite(budget) || budget <= 0) errors.push('budget_inr must be positive');
if (body.email && !/^\S+@\S+\.\S+$/.test(body.email)) errors.push('Invalid email address');
return [{ json: { valid: errors.length === 0, errors: errors, data: body } }];
"""

EXTRACT_JS = r"""
const d = $input.first().json.data;
const requestId = d.request_id || ('req_' + Date.now().toString(36) + Math.random().toString(36).slice(2, 8));
return [{ json: {
  requestId: requestId,
  starting_location: String(d.starting_location).trim(),
  destination: String(d.destination).trim(),
  travel_start_date: String(d.travel_start_date).slice(0,10),
  durationDays: Number(d.duration_days),
  travellers: Number(d.travellers),
  budgetInr: Number(d.budget_inr),
  travel_type: d.travel_type,
  transportation: d.transportation,
  interests: d.interests,
  accommodation: d.accommodation,
  additional_requirements: d.additional_requirements || '',
  email: d.email || null
} }];
"""

CHECK_JS = r"""
const d = $input.first().json;
const supported = ['coorg','kodagu','mysuru','mysore','goa','jaipur','munnar','hampi'];
const key = d.destination.toLowerCase().trim();
const destinationValid = supported.some(s => key.includes(s) || s.includes(key));
const start = new Date(d.travel_start_date + 'T00:00:00Z');
const today = new Date(); today.setUTCHours(0,0,0,0);
const datesValid = !isNaN(start.getTime()) && start >= today;
const warnings = [];
if (!destinationValid) warnings.push('Destination is not in the curated list; AI results should be checked manually.');
if (!datesValid) warnings.push('Travel date is invalid or in the past.');
return [{ json: { ...d, destinationValid: destinationValid, datesValid: datesValid, warnings: warnings } }];
"""

WEATHER_QUERY_JS = r"""
const d = $input.first().json;
const aliases = {coorg:'Madikeri', kodagu:'Madikeri', goa:'Panjim', mysuru:'Mysuru', mysore:'Mysuru', hampi:'Hospet', munnar:'Munnar', jaipur:'Jaipur'};
const key = d.destination.toLowerCase().trim();
const weatherQuery = aliases[key] || d.destination;
return [{ json: { ...d, weatherQuery: weatherQuery } }];
"""

PLACES_CONFIG_JS = r"""
const configured = Boolean($env.GOOGLE_PLACES_API_KEY && $env.GOOGLE_PLACES_API_KEY.length > 0);
return [{ json: { configured: configured } }];
"""

PLACES_OFF_JS = r"""
return [{ json: { places: [], source: 'not_configured', note: 'GOOGLE_PLACES_API_KEY is not set; place data was not retrieved.' } }];
"""

CONTEXT_JS = r"""
const trip = $('Extract Trip Information').first().json;
const check = $('Check Destination and Dates').first().json;
let weather = { available: false, note: 'Weather HTTP request failed or returned no data. No weather condition was assumed.' };
try {
  const w = $('Fetch Weather Information').first().json;
  if (w && w.current) {
    const codes = {0:'Clear sky',1:'Mainly clear',2:'Partly cloudy',3:'Overcast',45:'Fog',61:'Light rain',63:'Rain',65:'Heavy rain',80:'Showers',95:'Thunderstorm'};
    const daily = ((w.daily && w.daily.time) || []).map((t, i) => ({
      date: t,
      min: (w.daily.temperature_2m_min || [])[i],
      max: (w.daily.temperature_2m_max || [])[i],
      rain_chance: (w.daily.precipitation_probability_max || [])[i] || 0
    }));
    weather = { available: true, source: 'Open-Meteo API (live)', location: trip.destination,
      temperature_2m: w.current.temperature_2m,
      summary: codes[w.current.weather_code] || 'Current conditions', daily: daily };
  }
} catch (e) {}
let places = [];
try {
  const p = $('Fetch Places Information (if configured)').first().json;
  if (p && Array.isArray(p.places)) places = p.places.map(x => ({ name: x.displayName && x.displayName.text, rating: x.rating, address: x.formattedAddress }));
} catch (e) {}
const context = {
  starting_location: trip.starting_location,
  destination: trip.destination,
  travel_start_date: trip.travel_start_date,
  duration_days: trip.durationDays,
  travellers: trip.travellers,
  budget_inr: trip.budgetInr,
  travel_type: trip.travel_type,
  transportation: trip.transportation,
  interests: trip.interests,
  accommodation: trip.accommodation,
  additional_requirements: trip.additional_requirements,
  weather_from_api: weather,
  places_from_api: places
};
const userPrompt = 'Create a structured itinerary for this trip.\n' + JSON.stringify(context) + '\nReturn strict JSON only. Never claim verified prices, availability or opening hours.';
return [{ json: { trip: trip, check: check, weather: weather, places: places, userPrompt: userPrompt } }];
"""

PROMPT_JS = "const systemPrompt = " + json.dumps(SYSTEM_PROMPT) + ";\nreturn [{ json: { systemPrompt: systemPrompt } }];"

GEMINI_PARSE_JS = r"""
const context = $('Prepare AI Context').first().json;
const trip = context.trip;
const warnings = [...(context.check.warnings || [])];
let itinerary = null;
let aiSource = 'gemini';
try {
  if (!$env.GEMINI_API_KEY) throw new Error('GEMINI_API_KEY not configured');
  const resp = $('Gemini AI Agent').first().json;
  let text = resp.candidates[0].content.parts[0].text;
  text = text.trim().replace(/^```(?:json)?\s*/, '').replace(/\s*```$/, '');
  itinerary = JSON.parse(text);
  if (!itinerary.daily_itinerary) throw new Error('No daily_itinerary in AI output');
} catch (e) {
  aiSource = 'local_estimate';
  warnings.push('Gemini API unavailable or invalid (' + e.message.slice(0,120) + '). A clearly-labelled local estimate was used.');
}
if (!itinerary) {
  const places = { Nature: ['Local viewpoint','Nature walk','Sunset point'], Adventure: ['Guided local trek','Adventure activity'], Food: ['Local market food stop','Traditional meal'], 'Historical Places': ['Heritage area','Local museum'], Shopping: ['Local bazaar','Handicraft market'] };
  const pool = trip.interests.flatMap(i => places[i] || []);
  const daily = [];
  for (let d = 1; d <= trip.durationDays; d++) {
    const activities = ['09:00','12:00','15:00'].map((time, idx) => ({
      time: time,
      place: pool[(d + idx) % Math.max(1, pool.length)] || trip.destination + ' local area',
      description: 'Estimated local activity; confirm timings and prices on arrival.',
      estimated_cost: 100 + idx * 75,
      travel_duration: '20-40 min by road (estimate)'
    }));
    daily.push({ day: d, title: 'Day ' + d + ' in ' + trip.destination, activities: activities });
  }
  itinerary = {
    destination: trip.destination,
    starting_location: trip.starting_location,
    duration: trip.durationDays,
    overview: 'Local estimation fallback. No AI service was available; all costs are rough estimates and no availability is verified.',
    daily_itinerary: daily,
    budget_breakdown: {
    transport: Math.round(300 * trip.travellers),
    accommodation: Math.max(0, trip.durationDays - 1) * Math.round(800 * Math.ceil(trip.travellers / 2)),
    food: 300 * trip.travellers * trip.durationDays,
    activities: daily.flatMap(d => d.activities).reduce((s, a) => s + a.estimated_cost, 0),
    miscellaneous: 0,
    total: 0
  },
    travel_tips: ['Verify all prices, weather and timings before travelling.'],
    packing_suggestions: ['Comfortable shoes','Water bottle'],
    alternative_activities: ['Local markets','Free viewpoints']
  };
}
if (aiSource === 'local_estimate') {
  const bb = itinerary.budget_breakdown;
  bb.miscellaneous = Math.round((bb.transport + bb.accommodation + bb.food + bb.activities) * 0.08);
  bb.total = bb.transport + bb.accommodation + bb.food + bb.activities + bb.miscellaneous;
}
const b = itinerary.budget_breakdown || {};
if (!b.total) b.total = ['transport','accommodation','food','activities','miscellaneous'].reduce((s,k) => s + (Number(b[k]) || 0), 0);
itinerary.budget_breakdown = b;
itinerary.cost_disclaimer = 'AI estimates only; not verified prices, availability or opening hours.';
return [{ json: { itinerary: itinerary, aiSource: aiSource, warnings: warnings, trip: trip, contextWeather: context.weather, contextPlaces: context.places } }];
"""

OPTIMIZE_JS = r"""
const input = $input.first().json;
const itinerary = input.itinerary;
const budget = Number(input.trip.budgetInr);
const b = itinerary.budget_breakdown;
for (const k of ['transport','accommodation','food','activities','miscellaneous']) b[k] = Number(b[k]) || 0;
const original = ['transport','accommodation','food','activities','miscellaneous'].reduce((s,k) => s + b[k], 0);
b.total = original;
const expensive = itinerary.daily_itinerary.flatMap(d => d.activities || []).map(a => ({ place: a.place, estimated_cost: Number(a.estimated_cost) || 0 })).sort((x,y) => y.estimated_cost - x.estimated_cost).slice(0,3);
const optimizations = [];
const hasEstimate = original > 0;
let fits = hasEstimate && original <= budget;
if (!hasEstimate) {
  b.total = 0;
} else if (!fits) {
  if (input.trip.accommodation !== 'Budget' && b.accommodation > 0) {
    const before = b.accommodation; b.accommodation = Math.round(before * 0.62);
    optimizations.push({ action: 'Switch to budget accommodation', reason: 'Homestay or simple hotel', savings: before - b.accommodation });
  }
  if (b.activities > 0) {
    const before = b.activities; b.activities = Math.round(before * 0.55);
    itinerary.daily_itinerary.forEach(d => (d.activities || []).forEach(a => a.estimated_cost = Math.round((Number(a.estimated_cost) || 0) * 0.55)));
    optimizations.push({ action: 'Replace paid attractions with cheaper alternatives', reason: 'Free viewpoints and local markets', savings: before - b.activities });
  }
  if (b.food > 0) {
    const before = b.food; b.food = Math.round(before * 0.85);
    optimizations.push({ action: 'Eat at local eateries', reason: 'Simple local meals', savings: before - b.food });
  }
  b.miscellaneous = Math.round((b.transport + b.accommodation + b.food + b.activities) * 0.08);
  b.total = b.transport + b.accommodation + b.food + b.activities + b.miscellaneous;
  fits = b.total <= budget;
}
const gap = Math.max(0, b.total - budget);
itinerary.original_estimated_total = original;
itinerary.optimizations = optimizations;
itinerary.budget_verdict = {
  fits_budget: fits,
  original_total: original,
  revised_total: b.total,
  message: !hasEstimate ? 'No cost estimate is available, so affordability cannot be verified.' : (fits ? 'Optimized estimate fits the stated budget (estimates only).' : 'Even after optimization the estimate exceeds the budget by about ' + gap + ' INR. This plan is NOT claimed to fit.'),
  expensive_activities: expensive,
  recommendations: !hasEstimate ? ['Add Gemini credentials or use the backend mock engine for cost estimates.'] : (fits ? [] : ['Consider cheaper transport, fewer paid activities or a shorter trip.', 'Confirm all prices before booking.'])
};
return [{ json: { ...input, itinerary: itinerary } }];
"""

FORMAT_JS = r"""
const input = $input.first().json;
return [{ json: {
  request_id: input.trip.requestId,
  itinerary: input.itinerary,
  weather: input.contextWeather || { available: false, note: 'Weather data unavailable.' },
  places: input.contextPlaces || [],
  mode: 'n8n',
  ai_source: input.aiSource,
  warnings: input.warnings || [],
  data_quality: {
    weather: (input.contextWeather && input.contextWeather.available) ? 'live' : 'unavailable',
    places: (input.contextPlaces && input.contextPlaces.length) ? 'live' : 'unavailable',
    ai: input.aiSource
  },
  generated_at: new Date().toISOString(),
  disclaimer: 'All monetary values are estimates. No verified prices, availability, opening hours or bookings are provided.'
} }];
"""

EMAIL_FLAG_JS = r"""
const body = ($('Webhook Trigger').first().json && $('Webhook Trigger').first().json.body) || {};
const enabled = Boolean(body.email) && String($env.GMAIL_ENABLED || '').toLowerCase() === 'true';
return [{ json: { enabled: enabled, to: body.email || '' } }];
"""

ERROR_LOG_JS = r"""
const e = $input.first().json;
const exec = e.execution || {};
const err = exec.error || e.error || {};
const raw = JSON.stringify(e);
const reqMatch = raw.match(/req_[A-Za-z0-9_-]+/);
return [{ json: {
  request_id: reqMatch ? reqMatch[0] : null,
  error: err.message || String(err || 'unknown workflow error'),
  last_node: exec.lastNodeExecuted || null
} }];
"""


def build() -> dict:
    nodes = [
        {
            "parameters": {"httpMethod": "POST", "path": "travel-itinerary", "responseMode": "responseNode", "options": {}},
            "id": "webhook-trigger-001", "name": "Webhook Trigger", "type": "n8n-nodes-base.webhook",
            "typeVersion": 2, "position": [-900, 300], "webhookId": "c0f5e9a1-7b42-4f1d-9c2a-7d8b6e3f1a20",
        },
        code("Validate User Input", VALIDATE_JS, -680, 300, "Rejects missing or invalid fields before any API call."),
        if_node("Input Valid?", "={{ $json.valid }}", -460, 300),
        respond("Respond Validation Error", 400, "={{ { success: false, error: 'Trip validation failed', details: $('Validate User Input').first().json.errors } }}", -220, 460),
        code("Extract Trip Information", EXTRACT_JS, -220, 180),
        code("Check Destination and Dates", CHECK_JS, 0, 180),
        if_node("Destination and Dates OK?", "={{ $json.destinationValid && $json.datesValid }}", 220, 180),
        respond("Respond Invalid Destination", 422, "={{ { success: false, error: 'Invalid destination or travel date', warnings: $('Check Destination and Dates').first().json.warnings } }}", 450, 340),
        code("Prepare Weather Query", WEATHER_QUERY_JS, 450, 180),
        http("Geocode Destination", "GET",
             "={{ 'https://geocoding-api.open-meteo.com/v1/search?name=' + encodeURIComponent($json.weatherQuery) + '&count=5&language=en&format=json&countryCode=IN' }}",
             680, 180, on_error="continueRegularOutput"),
        http("Fetch Weather Information", "GET",
             "={{ 'https://api.open-meteo.com/v1/forecast?latitude=' + ((( $('Geocode Destination').first().json.results || [] )[0] || {}).latitude || 12.97) + '&longitude=' + ((( $('Geocode Destination').first().json.results || [] )[0] || {}).longitude || 77.59) + '&current=temperature_2m,relative_humidity_2m,weather_code&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max&timezone=auto&forecast_days=' + Math.min($('Extract Trip Information').first().json.durationDays || 3, 7) }}",
             900, 180, on_error="continueRegularOutput"),
        code("Check Places API Configured", PLACES_CONFIG_JS, 1120, 180),
        if_node("Places Configured?", "={{ $json.configured }}", 1340, 180),
        http("Fetch Places Information (if configured)", "POST", "https://places.googleapis.com/v1/places:searchText", 1570, 60,
             body="={{ JSON.stringify({ textQuery: 'tourist attractions in ' + $('Extract Trip Information').first().json.destination, maxResultCount: 8 }) }}",
             headers=[{"name": "X-Goog-Api-Key", "value": "={{ $env.GOOGLE_PLACES_API_KEY }}"},
                      {"name": "X-Goog-FieldMask", "value": "places.id,places.displayName,places.rating,places.userRatingCount,places.formattedAddress,places.location,places.types,places.regularOpeningHours.weekdayDescriptions,places.googleMapsUri"}],
             on_error="continueRegularOutput"),
        code("Places Not Configured", PLACES_OFF_JS, 1570, 300),
        code("Prepare AI Context", CONTEXT_JS, 1800, 180),
        code("Load Gemini System Prompt", PROMPT_JS, 2020, 180, "Prompt engineering rules for structured, honest itineraries."),
        http("Gemini AI Agent", "POST",
             "={{ 'https://generativelanguage.googleapis.com/v1beta/models/' + ($env.GEMINI_MODEL || 'gemini-2.0-flash') + ':generateContent' }}",
             2240, 180,
             body="={{ JSON.stringify({ systemInstruction: { parts: [{ text: $('Load Gemini System Prompt').first().json.systemPrompt }] }, contents: [{ role: 'user', parts: [{ text: $('Prepare AI Context').first().json.userPrompt }] }], generationConfig: { temperature: 0.65, maxOutputTokens: 8192, responseMimeType: 'application/json' } }) }}",
             headers=[{"name": "x-goog-api-key", "value": "={{ $env.GEMINI_API_KEY }}"},
                      {"name": "Content-Type", "value": "application/json"}],
             on_error="continueRegularOutput"),
        code("Generate Structured Itinerary", GEMINI_PARSE_JS, 2460, 180),
        code("Budget Validation", OPTIMIZE_JS, 2680, 180),
        code("Format Travel Plan", FORMAT_JS, 2900, 180),
        http("Save Itinerary", "POST", "={{ ($env.BACKEND_API_URL || 'http://127.0.0.1:8000') + '/api/n8n/itineraries' }}", 3120, 180,
             body="={{ JSON.stringify($json) }}",
             headers=[{"name": "X-Internal-Token", "value": "={{ $env.INTERNAL_API_TOKEN }}"}],
             on_error="continueRegularOutput"),
        respond("Respond to Frontend", 200, "={{ $('Format Travel Plan').first().json }}", 3340, 180),
        code("Email Requested?", EMAIL_FLAG_JS, 3340, 380),
        if_node("Email Enabled?", "={{ $json.enabled }}", 3560, 380),
        http(
            "Send Email (optional)", "POST",
            "={{ ($env.BACKEND_API_URL || 'http://127.0.0.1:8000') + '/api/itineraries/' + $('Save Itinerary').first().json.id + '/email' }}",
            3800, 300,
            body="={{ JSON.stringify({ email: $('Webhook Trigger').first().json.body.email }) }}",
            headers=[{"name": "X-Internal-Token", "value": "={{ $env.INTERNAL_API_TOKEN }}"}],
            on_error="continueRegularOutput",
        ),
        {"parameters": {}, "id": "email-skip-001", "name": "Email Skipped", "type": "n8n-nodes-base.noOp", "typeVersion": 1, "position": [3800, 480]},
        {"parameters": {}, "id": "error-trigger-001", "name": "Error Trigger", "type": "n8n-nodes-base.errorTrigger", "typeVersion": 1, "position": [-900, 700]},
        code("Prepare Error Log", ERROR_LOG_JS, -680, 700),
        http("Log Workflow Error", "POST", "={{ ($env.BACKEND_API_URL || 'http://127.0.0.1:8000') + '/api/n8n/errors' }}", -460, 700,
             body="={{ JSON.stringify($json) }}",
             headers=[{"name": "X-Internal-Token", "value": "={{ $env.INTERNAL_API_TOKEN }}"}],
             on_error="continueRegularOutput"),
    ]

    connections = {
        "Webhook Trigger": {"main": [[{"node": "Validate User Input", "type": "main", "index": 0}]]},
        "Validate User Input": {"main": [[{"node": "Input Valid?", "type": "main", "index": 0}]]},
        "Input Valid?": {"main": [[{"node": "Extract Trip Information", "type": "main", "index": 0}], [{"node": "Respond Validation Error", "type": "main", "index": 0}]]},
        "Extract Trip Information": {"main": [[{"node": "Check Destination and Dates", "type": "main", "index": 0}]]},
        "Check Destination and Dates": {"main": [[{"node": "Destination and Dates OK?", "type": "main", "index": 0}]]},
        "Destination and Dates OK?": {"main": [[{"node": "Prepare Weather Query", "type": "main", "index": 0}], [{"node": "Respond Invalid Destination", "type": "main", "index": 0}]]},
        "Prepare Weather Query": {"main": [[{"node": "Geocode Destination", "type": "main", "index": 0}]]},
        "Geocode Destination": {"main": [[{"node": "Fetch Weather Information", "type": "main", "index": 0}]]},
        "Fetch Weather Information": {"main": [[{"node": "Check Places API Configured", "type": "main", "index": 0}]]},
        "Check Places API Configured": {"main": [[{"node": "Places Configured?", "type": "main", "index": 0}]]},
        "Places Configured?": {"main": [[{"node": "Fetch Places Information (if configured)", "type": "main", "index": 0}], [{"node": "Places Not Configured", "type": "main", "index": 0}]]},
        "Fetch Places Information (if configured)": {"main": [[{"node": "Prepare AI Context", "type": "main", "index": 0}]]},
        "Places Not Configured": {"main": [[{"node": "Prepare AI Context", "type": "main", "index": 0}]]},
        "Prepare AI Context": {"main": [[{"node": "Load Gemini System Prompt", "type": "main", "index": 0}]]},
        "Load Gemini System Prompt": {"main": [[{"node": "Gemini AI Agent", "type": "main", "index": 0}]]},
        "Gemini AI Agent": {"main": [[{"node": "Generate Structured Itinerary", "type": "main", "index": 0}]]},
        "Generate Structured Itinerary": {"main": [[{"node": "Budget Validation", "type": "main", "index": 0}]]},
        "Budget Validation": {"main": [[{"node": "Format Travel Plan", "type": "main", "index": 0}]]},
        "Format Travel Plan": {"main": [[{"node": "Save Itinerary", "type": "main", "index": 0}]]},
        "Save Itinerary": {"main": [[{"node": "Respond to Frontend", "type": "main", "index": 0}]]},
        "Respond to Frontend": {"main": [[{"node": "Email Requested?", "type": "main", "index": 0}]]},
        "Email Requested?": {"main": [[{"node": "Email Enabled?", "type": "main", "index": 0}]]},
        "Email Enabled?": {"main": [[{"node": "Send Email (optional)", "type": "main", "index": 0}], [{"node": "Email Skipped", "type": "main", "index": 0}]]},
        "Error Trigger": {"main": [[{"node": "Prepare Error Log", "type": "main", "index": 0}]]},
        "Prepare Error Log": {"main": [[{"node": "Log Workflow Error", "type": "main", "index": 0}]]},
    }

    return {
        "name": "AI Travel Itinerary Generator — Webhook Pipeline",
        "nodes": nodes,
        "connections": connections,
        "active": False,
        "settings": {"executionOrder": "v1", "saveManualExecutions": True},
        "pinData": {},
        "tags": [],
    }


if __name__ == "__main__":
    target = ROOT / "n8n" / "travel_itinerary_workflow.json"
    target.write_text(json.dumps(build(), indent=2, ensure_ascii=False) + "\n")
    print(f"Wrote {target} ({len(build()['nodes'])} nodes)")
