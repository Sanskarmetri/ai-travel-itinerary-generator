import { Fragment, useEffect } from 'react'
import { MapContainer, Marker, Polyline, Popup, TileLayer, useMap } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { inr } from '../utils/format.js'

function validCoord(activity) {
  if (activity?.latitude == null || activity?.longitude == null) return null
  const lat = Number(activity.latitude)
  const lng = Number(activity.longitude)
  if (!Number.isFinite(lat) || !Number.isFinite(lng)) return null
  if (lat < -90 || lat > 90 || lng < -180 || lng > 180) return null
  return [lat, lng]
}

function markerIcon(label, color) {
  return L.divIcon({
    className: '',
    html: `<div style="display:grid;place-items:center;width:28px;height:28px;border-radius:999px;background:${color};color:white;font:700 11px/1 system-ui;border:2px solid white;box-shadow:0 4px 12px rgba(2,6,23,.28)">${label}</div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  })
}

function FitBounds({ points }) {
  const map = useMap()
  useEffect(() => {
    if (!points.length) return
    if (points.length === 1) {
      map.setView(points[0], 13)
      return
    }
    map.fitBounds(L.latLngBounds(points), { padding: [32, 32], maxZoom: 14 })
  }, [map, points])
  return null
}

const DAY_COLORS = ['#0f766e', '#e11d48', '#2563eb', '#d97706', '#7c3aed', '#0891b2']

export default function TripMap({ itinerary, showOptimized = true }) {
  const days = itinerary.daily_itinerary || []
  const routeDays = new Map((itinerary.route?.days || []).map((day) => [day.day, day]))
  const allPoints = []

  const dayLayers = days.map((day, dayIndex) => {
    const color = DAY_COLORS[dayIndex % DAY_COLORS.length]
    const stops = (day.activities || []).map((activity, index) => ({
      activity,
      index,
      coord: validCoord(activity),
    }))
    const visible = stops.filter((stop) => stop.coord)
    visible.forEach((stop) => allPoints.push(stop.coord))
    const currentLine = visible.map((stop) => stop.coord)
    const routeDay = routeDays.get(day.day)
    const optimizedLine = routeDay
      ? (routeDay.optimized_indices || [])
          .map((index) => validCoord(day.activities?.[index]))
          .filter(Boolean)
      : []
    return { day, dayIndex, color, visible, currentLine, optimizedLine }
  })

  const center = itinerary.destination_coordinates
    ? [Number(itinerary.destination_coordinates.latitude), Number(itinerary.destination_coordinates.longitude)]
    : allPoints[0]

  if (!center || !allPoints.length) {
    return (
      <div className="rounded-2xl border border-amber-200 bg-amber-50 p-5 text-sm text-amber-900 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-100">
        <p className="font-semibold">Map coordinates are not available for this itinerary.</p>
        <p className="mt-1 text-xs opacity-90">Configure Google Places or use a destination with curated coordinates. The application will not invent map positions.</p>
      </div>
    )
  }

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200 dark:border-white/10">
      <MapContainer center={center} zoom={11} scrollWheelZoom={false} className="h-[420px] w-full sm:h-[520px]">
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <FitBounds points={allPoints} />
        {dayLayers.map(({ day, color, visible, currentLine, optimizedLine }) => (
          <Fragment key={day.day}>
            {currentLine.length > 1 && <Polyline positions={currentLine} pathOptions={{ color, weight: 4, opacity: 0.9 }} />}
            {showOptimized && optimizedLine.length > 1 && (
              <Polyline positions={optimizedLine} pathOptions={{ color: '#e11d48', weight: 3, opacity: 0.85, dashArray: '8 8' }} />
            )}
            {visible.map(({ activity, index, coord }, stopIndex) => (
              <Marker key={`${day.day}-${index}-${activity.place}`} position={coord} icon={markerIcon(`${day.day}.${stopIndex + 1}`, color)}>
                <Popup>
                  <div className="min-w-[180px]">
                    <p className="text-[10px] font-bold uppercase tracking-wide" style={{ color }}>Day {day.day} · Stop {stopIndex + 1}</p>
                    <p className="mt-1 font-bold">{activity.place}</p>
                    <p className="mt-1 text-xs">{activity.time}{activity.estimated_cost ? ` · Est. ${inr(activity.estimated_cost)}` : ''}</p>
                    {activity.source && <p className="mt-1 text-[10px] text-slate-500">{activity.source}</p>}
                    {activity.coordinate_source && <p className="mt-1 text-[10px] text-slate-500">{activity.coordinate_source}</p>}
                    {activity.rating != null && <p className="mt-1 text-[10px] text-slate-500">Live Places rating: {activity.rating}</p>}
                  </div>
                </Popup>
              </Marker>
            ))}
          </Fragment>
        ))}
      </MapContainer>
      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 bg-slate-50 px-4 py-3 text-[11px] text-slate-500 dark:border-white/10 dark:bg-white/5 dark:text-slate-400">
        <span>Solid line: displayed itinerary order · dashed line: heuristic order</span>
        <span>Map data © OpenStreetMap contributors</span>
      </div>
    </div>
  )
}
