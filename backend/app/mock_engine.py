"""Deterministic local itinerary engine.

Used when neither n8n nor Gemini is configured, or when a remote service fails.
Every number it produces is explicitly an estimate; no live availability is claimed.
"""
from __future__ import annotations

import math

# Known destinations keep the academic demo honest: unknown names get a clear error.
DESTINATIONS = {
    "coorg": {
        "name": "Coorg (Kodagu)", "state": "Karnataka", "base": 950, "food_day": 260,
        "distance": {"bengaluru": 250, "bangalore": 250, "mysuru": 120, "mangaluru": 160},
        "default_distance": 300,
        "pools": {
            "Nature": [
                ("Abbey Falls", "Waterfall viewpoint near Madikeri; allow time for the short walk.", "30 min from Madikeri", 100),
                ("Raja's Seat", "Hilltop sunset viewpoint with views across the valley.", "15 min from Madikeri", 50),
                ("Coffee estate walk", "Guided walk through coffee plantations (confirm local guides on arrival).", "25 min by road", 350),
            ],
            "Adventure": [
                ("Trekking near Brahmagiri", "Half-day nature trek; difficulty varies by route.", "60 min by road", 500),
                ("Kabinane Crafts and Woodcraft Village", "Hands-on local craft experience.", "35 min by road", 250),
            ],
            "Food": [("Madikeri local market", "Sample Kodava snacks and fresh produce.", "10 min walk", 200)],
            "Historical Places": [("Madikeri Fort", "Historic fort and museum area in town centre.", "10 min by road", 60)],
            "Shopping": [("Madikeri Town Market", "Coffee, spices and handmade local goods.", "10 min walk", 300)],
        },
        "food": ["Kodava pork curry (or a vegetarian version)", "Rice dumplings (paddu) with coconut chutney", "Filter coffee from local estates"],
        "stays": {"Budget": "Homestay or budget lodge near Madikeri town", "Mid-range": "Estate homestay near Madikeri with breakfast", "Luxury": "Premium plantation resort near Virajpet"},
        "tips": ["Hire a local driver for hilly roads if you are not used to them.", "Carry cash for small estate visits; UPI is not always available.", "Start waterfall visits early to avoid afternoon crowds."],
        "packing": ["Light rain jacket", "Comfortable walking shoes", "Insect repellent", "Sunscreen"],
    },
    "mysuru": {
        "name": "Mysuru (Mysore)", "state": "Karnataka", "base": 850, "food_day": 250,
        "distance": {"bengaluru": 150, "bangalore": 150, "coorg": 120}, "default_distance": 180,
        "pools": {
            "Historical Places": [
                ("Mysore Palace", "Iconic royal palace; check official timings before visiting.", "15 min from city centre", 100),
                ("Chamundi Hill", "Hilltop temple with city views; climb or drive depending on time.", "30 min by road", 80),
                ("Jaganmohan Palace", "Art gallery and heritage building in the palace area.", "10 min by road", 80),
            ],
            "Nature": [("Karanji Lake Nature Park", "Birdwatching and a peaceful walk.", "20 min by road", 40), ("Brindavan Gardens", "Terraced gardens, best visited near evening.", "30 min by road", 100)],
            "Food": [("Devaraja Market", "Colourful produce and spice market; ideal for a snack stop.", "10 min by road", 150)],
            "Shopping": [("Mysore silk emporiums", "Silk sarees and sandalwood products.", "10 min by road", 500)],
            "Adventure": [("Chamundi Hill trail", "Morning trek option for active travellers.", "30 min by road", 100)],
        },
        "food": ["Mysore masala dosa", "Mysore pak sweet", "Filter coffee at a traditional cafe"],
        "stays": {"Budget": "Budget hotel near the railway station", "Mid-range": "Heritage-style hotel near the palace", "Luxury": "Palace-themed premium hotel"},
        "tips": ["The palace area can get crowded on weekends; plan an early entry.", "Use city buses or autos for short hops to save money.", "Check the official palace calendar for any evening illumination events."],
        "packing": ["Modest clothing for temple visits", "Comfortable sandals", "Water bottle", "Umbrella"],
    },
    "goa": {
        "name": "Goa", "state": "Goa", "base": 1400, "food_day": 380,
        "distance": {"bengaluru": 600, "bangalore": 600, "mumbai": 450, "pune": 550}, "default_distance": 600,
        "pools": {
            "Nature": [
                ("Baga Beach", "Popular north-Goa beach; morning walks are quieter.", "45 min from Panaji", 0),
                ("Palolem Beach", "Scenic crescent beach in south Goa.", "90 min by road", 0),
                ("Dudhsagar Falls vicinity", "Day trip area; road conditions and access change seasonally.", "2 hr by road", 700),
            ],
            "Adventure": [("Watersports at Calangute", "Optional jet-ski or parasailing; prices vary widely.", "45 min by road", 900), ("Fort Chapora trek", "Short coastal hike with views.", "50 min by road", 100)],
            "Historical Places": [("Fort Aguada", "Seaside fort with lighthouse views.", "40 min by road", 100), ("Se Cathedral, Old Goa", "Portuguese-era church complex.", "30 min by road", 0)],
            "Food": [("Anjuna market area", "Local snacks and beach-side eateries.", "50 min by road", 350)],
            "Shopping": [("Anjuna Flea Market", "Crafts, clothing and souvenirs; days vary by season.", "50 min by road", 500)],
        },
        "food": ["Goan fish curry rice (or mushroom xacuti)", "Poi and local breakfast", "Bebinca dessert"],
        "stays": {"Budget": "Hostel or simple guesthouse near the beach", "Mid-range": "Guesthouse in Panaji, Calangute or Palolem", "Luxury": "Beachfront resort in north or south Goa"},
        "tips": ["North and south Goa are far apart; group beaches by area to avoid long drives.", "Confirm watersports operators and prices locally on the day.", "Respect local dress codes at churches and temples."],
        "packing": ["Sunscreen and hat", "Beach towel", "Light cotton clothing", "Reusable water bottle"],
    },
    "jaipur": {
        "name": "Jaipur", "state": "Rajasthan", "base": 1300, "food_day": 350,
        "distance": {"delhi": 280, "new delhi": 280, "mumbai": 1200, "bengaluru": 1900}, "default_distance": 400,
        "pools": {
            "Historical Places": [("Amber Fort", "Hill fort with architecture and elephant/vehicle options.", "30 min from city centre", 250), ("City Palace", "Royal complex in the old city.", "15 min by road", 200), ("Jantar Mantar", "Historic astronomical observatory.", "10 min by road", 100)],
            "Nature": [("Sisodia Rani Garden", "Terraced garden, quieter than the forts.", "25 min by road", 60)],
            "Food": [("Johari Bazaar food lane", "Try local sweets and chaat while exploring.", "10 min by road", 250)],
            "Shopping": [("Johari and Bapu Bazaars", "Jewellery, textiles and handicrafts.", "10 min by road", 600)],
            "Adventure": [("Nahargarh Fort sunset walk", "Short walk with panoramic city views.", "40 min by road", 100)],
        },
        "food": ["Dal baati churma", "Gatte ki sabzi", "Lassi and local sweets"],
        "stays": {"Budget": "Hostel or budget hotel near Sindhi Camp", "Mid-range": "Hotel near C-Scheme or the old city", "Luxury": "Heritage palace hotel"},
        "tips": ["Pre-book timed tickets for major monuments during peak season.", "Keep afternoons lighter during summer.", "Bargain gently in the markets."],
        "packing": ["Scarf for sun protection", "Comfortable walking shoes", "Sunglasses", "Water bottle"],
    },
    "munnar": {
        "name": "Munnar", "state": "Kerala", "base": 1300, "food_day": 320,
        "distance": {"kochi": 130, "ernakulam": 140, "bengaluru": 470}, "default_distance": 250,
        "pools": {
            "Nature": [("Tea garden viewpoints", "Rolling plantations near Munnar town.", "20 min by road", 100), ("Eravikulam National Park area", "Wildlife and grassland landscape; check official access rules.", "30 min by road", 250), ("Mattupetty Dam", "Reservoir and boating area.", "45 min by road", 150)],
            "Adventure": [("Tea plantation trek", "Short guided walk through estates.", "30 min by road", 400)],
            "Food": [("Munnar town eateries", "Kerala meals and fresh tea.", "10 min walk", 200)],
            "Historical Places": [("Tea Museum", "History of the region's tea industry.", "15 min by road", 120)],
            "Shopping": [("Munnar tea shops", "Loose leaf tea and local spices.", "10 min walk", 300)],
        },
        "food": ["Kerala rice and curry", "Appam with stew", "Masala chai from local tea gardens"],
        "stays": {"Budget": "Budget homestay in Munnar town", "Mid-range": "Tea estate homestay", "Luxury": "Premium resort with valley views"},
        "tips": ["Mornings are often clearer for viewpoints.", "Carry a light jacket; hill temperatures change quickly.", "Check national park timings before planning a visit."],
        "packing": ["Warm layer", "Rain protection", "Trekking shoes", "Camera"],
    },
    "hampi": {
        "name": "Hampi", "state": "Karnataka", "base": 1000, "food_day": 280,
        "distance": {"bengaluru": 350, "bangalore": 350, "hosapete": 15}, "default_distance": 350,
        "pools": {
            "Historical Places": [("Virupaksha Temple", "Ancient temple in the Hampi bazaar area.", "15 min by road", 50), ("Vittala Temple", "Stone chariot and musical pillars area.", "25 min by road", 100), ("Royal Enclosure", "Ruins and boulder landscape.", "20 min by road", 50)],
            "Nature": [("Tungabhadra riverbank", "Relaxing riverside walk near the ruins.", "15 min by road", 0), ("Anegundi village", "Quiet village across the river.", "30 min by road", 100)],
            "Adventure": [("Boulder exploration walk", "Short guided walk around the rocky terrain.", "20 min by road", 300)],
            "Food": [("Hampi bazaar cafes", "Simple local meals and snacks.", "10 min walk", 200)],
            "Shopping": [("Hampi bazaar stalls", "Souvenirs and local crafts.", "10 min walk", 250)],
        },
        "food": ["Rice and sambar meals", "Banana fritters", "Fresh coconut water"],
        "stays": {"Budget": "Guesthouse in Hampi bazaar", "Mid-range": "Heritage-style homestay", "Luxury": "Resort near the river"},
        "tips": ["Rent a bicycle or auto for the spread-out ruins.", "Wear sturdy shoes for uneven rocky ground.", "Sunset viewpoints fill up early in peak season."],
        "packing": ["Sun hat", "Walking shoes", "Water bottle", "Sunscreen"],
    },
}

ALIASES = {"kodagu": "coorg", "mysore": "mysuru", "bangalore": "bengaluru"}
SUPPORTED = sorted({d["name"] for d in DESTINATIONS.values()} | {"Coorg", "Mysuru", "Bengaluru", "Goa", "Jaipur", "Munnar", "Hampi"})


def resolve_destination(name: str) -> str:
    key = name.strip().lower()
    key = ALIASES.get(key, key)
    if key in DESTINATIONS:
        return key
    # Allow "Coorg, Karnataka" style input.
    for candidate in DESTINATIONS:
        if candidate in key:
            return candidate
    raise ValueError(f"Unsupported destination '{name}'. Supported: {', '.join(sorted({d['name'] for d in DESTINATIONS.values()}))}")


def is_supported(name: str) -> bool:
    try:
        resolve_destination(name)
        return True
    except ValueError:
        return False


def approx_distance(origin: str, dest_key: str) -> tuple[float, bool]:
    info = DESTINATIONS[dest_key]
    origin_key = origin.strip().lower()
    for known, distance in info["distance"].items():
        if known in origin_key or origin_key in known:
            return float(distance), True
    return float(info["default_distance"]), False


def estimate_transport(origin: str, dest_key: str, mode: str, travellers: int) -> tuple[int, bool]:
    distance, accurate = approx_distance(origin, dest_key)
    multipliers = {
        "Bike": (2.5 * math.ceil(travellers / 2), 0),
        "Car": (6.0 * math.ceil(travellers / 4), 0),
        "Bus": (2.2 * travellers, 0),
        "Train": (1.8 * travellers, 0),
        "Flight": (3.8 * travellers, 700 * travellers),
    }
    per_km, fixed = multipliers.get(mode, multipliers["Bus"])
    return int(round(distance * per_km + fixed)), accurate


def _rooms(travellers: int) -> int:
    return math.ceil(travellers / 2)


def _activity_pool(info: dict, interests: list[str]) -> list[tuple]:
    pool: list[tuple] = []
    for interest in interests:
        pool.extend(info["pools"].get(interest, []))
    if not pool:
        pool = sum(info["pools"].values(), [])
    return pool


def build_itinerary(request: dict, weather: dict | None = None) -> dict:
    key = resolve_destination(request["destination"])
    info = DESTINATIONS[key]
    days = int(request["duration_days"])
    travellers = int(request["travellers"])
    interests = request.get("interests") or ["Nature", "Food"]
    accommodation = request.get("accommodation", "Mid-range")
    weather = weather or {}

    pool = _activity_pool(info, interests)
    times = ["09:00", "12:00", "15:00", "18:00"]
    daily_itinerary = []
    places_seen = []
    for day in range(1, days + 1):
        activities = []
        for slot, time in enumerate(times[:3] if days <= 3 else times[:4]):
            place, description, travel, base_cost = pool[(day - 1 + slot) % len(pool)]
            if time == "12:00":
                place, description, travel, base_cost = (
                    "Local lunch break",
                    f"Try local dishes such as {info['food'][0]} at a simple eatery near the morning stop.",
                    "5 min walk",
                    140 * travellers,
                )
            if time == "18:00":
                place, description, travel, base_cost = (
                    "Evening viewpoint / relaxed walk",
                    "Wind down with a short walk near your stay; keep the final hour flexible.",
                    "15 min by road",
                    50 * travellers,
                )
            activities.append({
                "time": time,
                "place": place,
                "description": description,
                "estimated_cost": int(round(base_cost)),
                "travel_duration": travel,
            })
            if place not in places_seen and place != "Local lunch break":
                places_seen.append(place)
        rain = [d.get("rain_chance", 0) for d in weather.get("daily", []) if isinstance(d.get("rain_chance"), (int, float))]
        day_note = None
        if rain and day <= len(rain) and rain[day - 1] >= 55:
            day_note = "Forecast shows a high rain chance; prefer the indoor/backup option for this day."
        daily_itinerary.append({"day": day, "title": f"{info['name']} — Day {day}", "activities": activities, "alternative": day_note})

    # Budget model — deliberately approximate and labelled as estimates.
    transport, distance_known = estimate_transport(request.get("starting_location", ""), key, request.get("transportation", "Bus"), travellers)
    stay_factor = {"Budget": 0.62, "Mid-range": 1.0, "Luxury": 2.1}.get(accommodation, 1.0)
    nights = max(0, days - 1)
    accommodation_cost = int(round(nights * _rooms(travellers) * info["base"] * stay_factor))
    food_cost = int(round(info["food_day"] * travellers * days))
    raw_activities = sum(a["estimated_cost"] for d in daily_itinerary for a in d["activities"])
    miscellaneous = int(round((transport + accommodation_cost + food_cost + raw_activities) * 0.08))
    breakdown = {
        "transport": transport,
        "accommodation": accommodation_cost,
        "food": food_cost,
        "activities": raw_activities,
        "miscellaneous": miscellaneous,
        "total": transport + accommodation_cost + food_cost + raw_activities + miscellaneous,
    }

    overview = (
        f"A {days}-day {accommodation.lower()} trip to {info['name']}, {info['state']} for {travellers} "
        f"{request.get('travel_type', 'travellers').lower()} traveller(s), focused on {', '.join(interests).lower()}. "
        f"Costs are deterministic AI-style estimates, not verified quotes. "
        + ("Approximate road distance was used for transport costing." if not distance_known else "")
        + (" Weather data from Open-Meteo was considered." if weather.get("available") else " No verified weather data was available, so no weather condition was assumed.")
    )

    return {
        "destination": info["name"],
        "starting_location": request.get("starting_location"),
        "duration": days,
        "overview": overview,
        "daily_itinerary": daily_itinerary,
        "budget_breakdown": breakdown,
        "travel_tips": info["tips"] + [f"Travel mode: {request.get('transportation')}. Confirm actual fares and schedules before departure."],
        "packing_suggestions": info["packing"],
        "alternative_activities": ["Local museums or markets if it rains", "Free viewpoint walks instead of paid attractions", "Simple local eateries instead of tourist restaurants"],
        "food_recommendations": info["food"],
        "accommodation_suggestions": [info["stays"].get(accommodation, info["stays"]["Mid-range"])],
        "places_to_visit": places_seen,
        "cost_disclaimer": "All costs are estimates generated locally without live pricing or availability checks.",
        "estimation_method": "deterministic_local_mock",
    }
