"""Generate modular n8n workflow exports for AI Travel Companion 2.0.

Run from the repository root:
    python3 n8n/build_modular_workflows.py
"""
from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent / "workflows"
OUT.mkdir(exist_ok=True)


def node(name, type_, params, pos, id_, version=1, **extra):
    item = {
        "parameters": params,
        "id": id_,
        "name": name,
        "type": type_,
        "typeVersion": version,
        "position": pos,
    }
    item.update(extra)
    return item


def code(name, js, pos, id_):
    return node(name, "n8n-nodes-base.code", {"jsCode": js, "mode": "runOnceForAllItems"}, pos, id_, 2)


def http(name, method, url, pos, id_, body=None, headers=None, continue_on_error=True):
    params = {
        "method": method,
        "url": url,
        "authentication": "none",
        "sendHeaders": bool(headers),
        "headerParameters": {"parameters": [{"name": k, "value": v} for k, v in (headers or [])]},
        "sendBody": body is not None,
        "options": {"timeout": 30000},
    }
    if body is not None:
        params.update({"contentType": "json", "specifyBody": "json", "jsonBody": body})
    return node(name, "n8n-nodes-base.httpRequest", params, pos, id_, 4.2,
                **({"onError": "continueRegularOutput"} if continue_on_error else {}))


def trigger(name, pos, id_):
    return node(name, "n8n-nodes-base.executeWorkflowTrigger", {"inputSource": "passthrough"}, pos, id_, 1.1)


def if_node(name, left, pos, id_, true_name, false_name):
    return node(name, "n8n-nodes-base.if", {
            "conditions": {
                "options": {"caseSensitive": True, "typeValidation": "loose", "version": 2},
                "conditions": [{
                    "id": f"{id_}-cond",
                    "leftValue": left,
                    "rightValue": "",
                    "operator": {"type": "boolean", "operation": "true", "singleValue": True},
                }],
                "combinator": "and",
            },
            "options": {},
        }, pos, id_, 2.2)


def workflow(name, nodes, connections, tags):
    return {
        "name": name,
        "nodes": nodes,
        "connections": connections,
        "active": False,
        "settings": {"executionOrder": "v1"},
        "pinData": {},
        "tags": tags,
    }


def chain(*names):
    return {names[i]: {"main": [[{"node": names[i + 1], "type": "main", "index": 0}]]} for i in range(len(names) - 1)}


def merge(*parts):
    out = {}
    for part in parts:
        for key, value in part.items():
            out.setdefault(key, {"main": []})["main"].extend(value["main"])
    return out


def save(filename, data):
    (OUT / filename).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    print("wrote", filename)


# 01 - request intake -------------------------------------------------------
save("01_request_intake.json", workflow(
    "AI Travel Companion 2.0 · 01 Request Intake",
    [
        node("Trip Request Webhook", "n8n-nodes-base.webhook", {
            "httpMethod": "POST", "path": "travel-v2/intake", "responseMode": "responseNode", "options": {}
        }, [-760, 300], "v2_intake_webhook", 2, webhookId="f4f1c72a-1d95-4c40-9a7b-5b1b9a30e801"),
        code("Validate Request",
             "const b = ($input.first().json.body) || {};\n"
             "const required = ['starting_location','destination','travel_start_date','duration_days','travellers','budget_inr','travel_type','transportation','interests','accommodation'];\n"
             "const errors = required.filter(k => b[k] === undefined || b[k] === null || b[k] === '').map(k => `${k} is required`);\n"
             "if (!Array.isArray(b.interests) || b.interests.length === 0) errors.push('select at least one interest');\n"
             "if (Number(b.duration_days) < 1 || Number(b.duration_days) > 15) errors.push('duration_days must be 1-15');\n"
             "if (Number(b.travellers) < 1 || Number(b.travellers) > 20) errors.push('travellers must be 1-20');\n"
             "return [{ json: { valid: errors.length === 0, errors, request: b } }];",
             [-520, 300], "v2_intake_validate"),
        if_node("Input Valid?", "={{ $json.valid }}", [-280, 300], "v2_intake_if", "Accept Request", "Reject Request"),
        node("Reject Request", "n8n-nodes-base.respondToWebhook", {
            "respondWith": "json",
            "responseBody": "={{ { success: false, error: 'Trip validation failed', errors: $json.errors } }}",
            "options": {"responseCode": 422},
        }, [-40, 460], "v2_intake_reject", 1.1),
        node("Accept Request", "n8n-nodes-base.respondToWebhook", {
            "respondWith": "json",
            "responseBody": "={{ { success: true, request: $json.request } }}",
            "options": {"responseCode": 200},
        }, [-40, 180], "v2_intake_accept", 1.1),
    ],
    merge(
        chain("Trip Request Webhook", "Validate Request", "Input Valid?"),
        {"Input Valid?": {"main": [
            [{"node": "Accept Request", "type": "main", "index": 0}],
            [{"node": "Reject Request", "type": "main", "index": 0}],
        ]}},
    ),
    ["travel-companion", "02-modular", "request"],
))

# 02 - research -------------------------------------------------------------
save("02_research_weather_places.json", workflow(
    "AI Travel Companion 2.0 · 02 Research Weather & Places",
    [
        trigger("Research Input", [0, 300], "v2_research_trigger"),
        code("Prepare Research",
             "const r = $input.first().json;\n"
             "const destination = r.destination || r.request?.destination;\n"
             "if (!destination) throw new Error('destination is required for research');\n"
             "return [{ json: { ...r, destination, query: destination } }];",
             [240, 300], "v2_research_prepare"),
        http("Geocode Destination", "GET",
             "={{ 'https://geocoding-api.open-meteo.com/v1/search?name=' + encodeURIComponent($json.query) + '&count=3&language=en&format=json&countryCode=IN' }}",
             [480, 300], "v2_research_geocode"),
        http("Fetch Weather", "GET",
             "={{ 'https://api.open-meteo.com/v1/forecast?latitude=' + (($('Geocode Destination').first().json.results || [])[0]?.latitude || '') + '&longitude=' + (($('Geocode Destination').first().json.results || [])[0]?.longitude || '') + '&current=temperature_2m,relative_humidity_2m,weather_code&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max&timezone=auto&forecast_days=' + Math.min(Number($('Research Input').first().json.duration_days || 3), 7) }}",
             [720, 200], "v2_research_weather"),
        http("Fetch Places", "POST", "https://places.googleapis.com/v1/places:searchText",
             [720, 420], "v2_research_places",
             body="={{ JSON.stringify({ textQuery: 'tourist attractions in ' + $('Research Input').first().json.destination, maxResultCount: 8 }) }}",
             headers=[
                 ("X-Goog-Api-Key", "={{ $env.GOOGLE_PLACES_API_KEY }}"),
                 ("X-Goog-FieldMask", "places.id,places.displayName,places.rating,places.userRatingCount,places.formattedAddress,places.location,places.types,places.regularOpeningHours.weekdayDescriptions,places.googleMapsUri"),
             ]),
        code("Combine Research",
             "const geo = $('Geocode Destination').first().json;\n"
             "const weather = $('Fetch Weather').first().json;\n"
             "const places = $('Fetch Places').first().json;\n"
             "const first = (geo.results || [])[0] || {};\n"
             "const weatherOK = Boolean(weather?.current);\n"
             "const placesList = Array.isArray(places?.places) ? places.places : [];\n"
             "return [{ json: {\n"
             "  destination: $('Research Input').first().json.destination,\n"
             "  coordinates: first.latitude != null ? { latitude: first.latitude, longitude: first.longitude } : null,\n"
             "  weather: weatherOK ? weather : null,\n"
             "  weather_available: weatherOK,\n"
             "  places: placesList,\n"
             "  places_available: placesList.length > 0,\n"
             "  warnings: [\n"
             "    ...(geo.error ? ['Geocoding unavailable'] : []),\n"
             "    ...(weatherOK ? [] : ['Live weather unavailable']),\n"
             "    ...(placesList.length ? [] : ['Google Places unavailable or not configured']),\n"
             "  ],\n"
             "} }];",
             [960, 300], "v2_research_combine"),
    ],
    {
        "Research Input": {"main": [[{"node": "Prepare Research", "type": "main", "index": 0}]]},
        "Prepare Research": {"main": [[{"node": "Geocode Destination", "type": "main", "index": 0}]]},
        "Geocode Destination": {"main": [[{"node": "Fetch Weather", "type": "main", "index": 0},
                                          {"node": "Fetch Places", "type": "main", "index": 0}]]},
        "Fetch Weather": {"main": [[{"node": "Combine Research", "type": "main", "index": 0}]]},
        "Fetch Places": {"main": [[{"node": "Combine Research", "type": "main", "index": 0}]]},
    },
    ["travel-companion", "02-modular", "research"],
))

# 03 - generation -----------------------------------------------------------
save("03_itinerary_generation.json", workflow(
    "AI Travel Companion 2.0 · 03 Itinerary Generation",
    [
        trigger("Generation Input", [0, 300], "v2_gen_trigger"),
        code("Build Prompt",
             "const r = $input.first().json;\n"
             "const prompt = `Create a ${r.duration_days}-day itinerary for ${r.destination} from ${r.starting_location}. Budget INR ${r.budget_inr} for ${r.travellers} traveller(s). Interests: ${(r.interests || []).join(', ')}. Transportation: ${r.transportation}. Accommodation: ${r.accommodation}. Additional requirements: ${r.additional_requirements || 'none'}. Return JSON only.`;\n"
             "return [{ json: { ...r, prompt } }];",
             [240, 300], "v2_gen_prompt"),
        http("Gemini Generate", "POST",
             "={{ 'https://generativelanguage.googleapis.com/v1beta/models/' + ($env.GEMINI_MODEL || 'gemini-2.0-flash') + ':generateContent' }}",
             [500, 300], "v2_gen_gemini",
             body="={{ JSON.stringify({ contents: [{ role: 'user', parts: [{ text: $json.prompt }] }], generationConfig: { temperature: 0.65, maxOutputTokens: 8192, responseMimeType: 'application/json' } }) }}",
             headers=[("x-goog-api-key", "={{ $env.GEMINI_API_KEY }}"), ("Content-Type", "application/json")]),
        if_node("Gemini Responded?", "={{ Boolean($json.candidates?.[0]?.content?.parts?.[0]?.text) }}",
                 [760, 300], "v2_gen_if", "Parse Itinerary", "Generation Failed"),
        code("Parse Itinerary",
             "const raw = $json.candidates?.[0]?.content?.parts?.[0]?.text;\n"
             "if (!raw) throw new Error('Gemini returned no text');\n"
             "const text = raw.replace(/^```json\\s*/i, '').replace(/```\\s*$/, '').trim();\n"
             "const itinerary = JSON.parse(text);\n"
             "return [{ json: { itinerary, ai_source: 'gemini', mode: 'gemini' } }];",
             [1020, 180], "v2_gen_parse"),
        code("Generation Failed",
             "return [{ json: { error: 'Gemini unavailable or not configured', raw: $json } }];",
             [1020, 420], "v2_gen_fail"),
    ],
    merge(
        chain("Generation Input", "Build Prompt", "Gemini Generate", "Gemini Responded?"),
        {"Gemini Responded?": {"main": [
            [{"node": "Parse Itinerary", "type": "main", "index": 0}],
            [{"node": "Generation Failed", "type": "main", "index": 0}],
        ]}},
    ),
    ["travel-companion", "02-modular", "generation"],
))

# 04 - recommendations ------------------------------------------------------
save("04_recommendations.json", workflow(
    "AI Travel Companion 2.0 · 04 Recommendations",
    [
        trigger("Recommendation Input", [0, 300], "v2_rec_trigger"),
        code("Build Recommendation Payload",
             "const r = $input.first().json;\n"
             "return [{ json: { request: r.request || r, weather: r.weather || {}, limit: Number(r.limit || 6) } }];",
             [260, 300], "v2_rec_prepare"),
        http("Call Recommendation API", "POST",
             "={{ ($env.BACKEND_API_URL || 'http://127.0.0.1:8000') + '/api/recommendations' }}",
             [520, 300], "v2_rec_api", body="={{ JSON.stringify($json) }}",
             headers=[("Content-Type", "application/json")], continue_on_error=False),
        code("Return Recommendations", "return [{ json: $json }];", [780, 300], "v2_rec_return"),
    ],
    chain("Recommendation Input", "Build Recommendation Payload", "Call Recommendation API", "Return Recommendations"),
    ["travel-companion", "02-modular", "recommendations"],
))

# 05 - budget ---------------------------------------------------------------
save("05_budget_validation.json", workflow(
    "AI Travel Companion 2.0 · 05 Budget Validation",
    [
        trigger("Budget Input", [0, 300], "v2_budget_trigger"),
        code("Calculate Budget",
             "const r = $input.first().json;\n"
             "const itinerary = r.itinerary || r.plan || r;\n"
             "const request = r.request || r;\n"
             "const b = itinerary.budget_breakdown || {};\n"
             "const cats = ['transport','accommodation','food','activities','miscellaneous'];\n"
             "const total = Number(b.total ?? cats.reduce((s,k) => s + Number(b[k] || 0), 0));\n"
             "const budget = Number(request.budget_inr || 0);\n"
             "const travellers = Math.max(1, Number(request.travellers || 1));\n"
             "const days = Math.max(1, Number(request.duration_days || 1));\n"
             "const fits = total <= budget;\n"
             "const categories = cats.map(k => ({ key: k, amount: Number(b[k] || 0), percent: total ? Number(((Number(b[k] || 0) / total) * 100).toFixed(1)) : 0 }));\n"
             "const advice = fits ? [] : categories.filter(c => c.amount > 0).sort((a,b) => b.amount - a.amount).slice(0,3).map(c => `Reduce ${c.key} spending, currently ${c.percent}% of the estimate.`);\n"
             "return [{ json: { budget_verdict: { fits_budget: fits, stated_budget: budget, revised_total: total, headroom: Math.round(budget - total), message: fits ? 'Estimated total fits the stated budget.' : 'Estimated total exceeds the stated budget. This is not claimed to fit until costs are reduced.', recommendations: advice }, budget_insights: { total, per_person: Math.round(total / travellers), per_day: Math.round(total / days), per_person_per_day: Math.round(total / (travellers * days)), categories, note: 'Arithmetic over AI estimates. Not a booking quote.' } } }];",
             [280, 300], "v2_budget_calc"),
    ],
    {"Budget Input": {"main": [[{"node": "Calculate Budget", "type": "main", "index": 0}]]}},
    ["travel-companion", "02-modular", "budget"],
))

# 06 - verification ---------------------------------------------------------
save("06_quality_verification.json", workflow(
    "AI Travel Companion 2.0 · 06 Quality Verification",
    [
        trigger("Verification Input", [0, 300], "v2_verify_trigger"),
        code("Verify Itinerary",
             "const r = $input.first().json;\n"
             "const itinerary = r.itinerary || r;\n"
             "const errors = [], warnings = [];\n"
             "for (const key of ['destination','overview','daily_itinerary','budget_breakdown','travel_tips','packing_suggestions']) {\n"
             "  if (!itinerary[key]) errors.push(`${key} is missing`);\n"
             "}\n"
             "if (!Array.isArray(itinerary.daily_itinerary) || itinerary.daily_itinerary.length === 0) errors.push('daily_itinerary must be a non-empty array');\n"
             "for (const day of itinerary.daily_itinerary || []) {\n"
             "  if (!Array.isArray(day.activities) || day.activities.length === 0) warnings.push(`Day ${day.day ?? '?'} has no activities`);\n"
             "  for (const activity of day.activities || []) {\n"
             "    if (!activity.place) warnings.push(`Day ${day.day ?? '?'} has an activity without a place`);\n"
             "    if (activity.latitude == null || activity.longitude == null) warnings.push(`Unmapped activity: ${activity.place || 'unknown'}`);\n"
             "  }\n"
             "}\n"
             "const total = Number(itinerary.budget_breakdown?.total || 0);\n"
             "if (total <= 0) errors.push('budget total must be positive');\n"
             "return [{ json: { valid: errors.length === 0, errors, warnings: [...new Set(warnings)], data_quality: { weather: Boolean(r.weather), places: Array.isArray(r.places) && r.places.length > 0, route: Boolean(r.route), recommendations: Array.isArray(itinerary.recommendations) && itinerary.recommendations.length > 0 } } }];",
             [300, 300], "v2_verify_check"),
    ],
    {"Verification Input": {"main": [[{"node": "Verify Itinerary", "type": "main", "index": 0}]]}},
    ["travel-companion", "02-modular", "verification"],
))

# 07 - delivery -------------------------------------------------------------
save("07_delivery.json", workflow(
    "AI Travel Companion 2.0 · 07 Delivery",
    [
        trigger("Delivery Input", [0, 300], "v2_delivery_trigger"),
        code("Prepare Save Payload",
             "const r = $input.first().json;\n"
             "const save = { request_id: r.request_id || r.requestId, itinerary: r.itinerary, mode: r.mode || 'n8n', ai_source: r.ai_source || 'n8n', places: r.places || [], weather: r.weather || {}, data_quality: r.data_quality || {}, warnings: r.warnings || [] };\n"
             "return [{ json: save }];",
             [240, 300], "v2_delivery_prepare"),
        http("Save Itinerary", "POST",
             "={{ ($env.BACKEND_API_URL || 'http://127.0.0.1:8000') + '/api/n8n/itineraries' }}",
             [500, 300], "v2_delivery_save", body="={{ JSON.stringify($json) }}",
             headers=[("X-Internal-Token", "={{ $env.INTERNAL_API_TOKEN }}")], continue_on_error=False),
        if_node("Email Requested?", "={{ Boolean($('Delivery Input').first().json.email || $('Delivery Input').first().json.request?.email) }}",
                 [760, 300], "v2_delivery_if", "Email Itinerary", "No Email"),
        http("Email Itinerary", "POST",
             "={{ ($env.BACKEND_API_URL || 'http://127.0.0.1:8000') + '/api/itineraries/' + $json.id + '/email' }}",
             [1020, 180], "v2_delivery_email",
             body="={{ JSON.stringify({ email: $('Delivery Input').first().json.email || $('Delivery Input').first().json.request?.email }) }}",
             headers=[("Content-Type", "application/json")]),
        node("No Email", "n8n-nodes-base.noOp", {}, [1020, 420], "v2_delivery_noop", 1),
        code("Delivery Summary",
             "const saved = $('Save Itinerary').first().json || {};\n"
             "const email = $('Delivery Input').first().json.email || $('Delivery Input').first().json.request?.email || null;\n"
             "return [{ json: { status: 'delivered', itinerary_id: saved.id || null, email_requested: Boolean(email) } }];",
             [1280, 300], "v2_delivery_summary"),
    ],
    merge(
        chain("Delivery Input", "Prepare Save Payload", "Save Itinerary", "Email Requested?"),
        {"Email Requested?": {"main": [
            [{"node": "Email Itinerary", "type": "main", "index": 0}],
            [{"node": "No Email", "type": "main", "index": 0}],
        ]}},
        {"Email Itinerary": {"main": [[{"node": "Delivery Summary", "type": "main", "index": 0}]]}},
        {"No Email": {"main": [[{"node": "Delivery Summary", "type": "main", "index": 0}]]}},
    ),
    ["travel-companion", "02-modular", "delivery"],
))

# 08 - replanning -----------------------------------------------------------
save("08_replanning.json", workflow(
    "AI Travel Companion 2.0 · 08 Replanning",
    [
        node("Replan Webhook", "n8n-nodes-base.webhook", {
            "httpMethod": "POST", "path": "travel-v2/replan", "responseMode": "responseNode", "options": {}
        }, [-720, 300], "v2_replan_webhook", 2, webhookId="a8d0f66b-4c2c-4a14-bd50-3d2f4a1b9c08"),
        code("Validate Replan",
             "const b = $input.first().json.body || {};\n"
             "if (!b.trip_id) throw new Error('trip_id is required');\n"
             "const changes = b.changes && typeof b.changes === 'object' ? b.changes : {};\n"
             "return [{ json: { trip_id: b.trip_id, changes } }];",
             [-480, 300], "v2_replan_validate"),
        http("Load Original Trip", "GET",
             "={{ ($env.BACKEND_API_URL || 'http://127.0.0.1:8000') + '/api/itineraries/' + $json.trip_id }}",
             [-240, 300], "v2_replan_load", continue_on_error=False),
        code("Merge Changes",
             "const original = $json;\n"
             "const changes = $('Validate Replan').first().json.changes;\n"
             "const request = { ...(original.request || {}), ...changes };\n"
             "if (changes.additional_requirements) {\n"
             "  request.additional_requirements = `${original.request?.additional_requirements || ''} Replan request: ${changes.additional_requirements}`.trim();\n"
             "}\n"
             "return [{ json: { original_trip_id: original.id, request } }];",
             [0, 300], "v2_replan_merge"),
        http("Generate Revised Plan", "POST",
             "={{ ($env.BACKEND_API_URL || 'http://127.0.0.1:8000') + '/api/itineraries/generate' }}",
             [260, 300], "v2_replan_generate", body="={{ JSON.stringify($json.request) }}",
             headers=[("Content-Type", "application/json")], continue_on_error=False),
        node("Return Revised Plan", "n8n-nodes-base.respondToWebhook", {
            "respondWith": "json",
            "responseBody": "={{ { success: true, source_trip_id: $('Merge Changes').first().json.original_trip_id, revised_trip: $json } }}",
            "options": {"responseCode": 200},
        }, [520, 300], "v2_replan_respond", 1.1),
    ],
    chain("Replan Webhook", "Validate Replan", "Load Original Trip", "Merge Changes", "Generate Revised Plan", "Return Revised Plan"),
    ["travel-companion", "02-modular", "replanning"],
))

# 09 - error management -----------------------------------------------------
save("09_error_management.json", workflow(
    "AI Travel Companion 2.0 · 09 Error Management",
    [
        node("Error Trigger", "n8n-nodes-base.errorTrigger", {}, [0, 300], "v2_error_trigger", 1),
        code("Prepare Error",
             "const e = $input.first().json;\n"
             "return [{ json: { request_id: e.request?.id || e.workflow?.id || null, workflow: e.workflow?.name || 'unknown', node: e.execution?.lastNodeExecuted || null, error: (e.execution?.error?.message || e.error || 'unknown error').toString().slice(0, 1800), occurred_at: new Date().toISOString() } }];",
             [260, 300], "v2_error_prepare"),
        http("Log to Backend", "POST",
             "={{ ($env.BACKEND_API_URL || 'http://127.0.0.1:8000') + '/api/n8n/errors' }}",
             [520, 300], "v2_error_log", body="={{ JSON.stringify($json) }}",
             headers=[("X-Internal-Token", "={{ $env.INTERNAL_API_TOKEN }}")]),
    ],
    chain("Error Trigger", "Prepare Error", "Log to Backend"),
    ["travel-companion", "02-modular", "errors"],
))
