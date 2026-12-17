import { useEffect, useRef, useState } from 'react'
import mapWorker from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url'

const STREETS = 'https://tiles.openfreemap.org/styles/positron'
const MAPTILER_KEY = import.meta.env.VITE_MAPTILER_KEY
const RED = '#c92a1c'
const SIZE = 400
const PAD = 40

/** Satellite photos with street names, or null without a key or once the free monthly allowance is used up. */
const loadSatellite = async () => {
  if (!MAPTILER_KEY) return null
  try {
    const response = await fetch(`https://api.maptiler.com/maps/hybrid/style.json?key=${MAPTILER_KEY}`)
    return response.ok ? await response.json() : null
  } catch {
    return null
  }
}

/** A run's GPS points on a satellite map, or a street map if there are no photos. */
export default function Route({ points }) {
  const box = useRef(null)
  const [ready, setReady] = useState(false)
  const [photos, setPhotos] = useState(false)

  useEffect(() => {
    if (points.length < 2) return
    let map
    let gone = false
    // Loaded only when there is a route to show, as the map code is bigger than the rest of the site.
    Promise.all([import('maplibre-gl'), loadSatellite(), import('maplibre-gl/dist/maplibre-gl.css')])
      .then(([maplibre, satellite]) => {
        if (gone) return
        maplibre.setWorkerUrl(mapWorker)
        const route = points.map((p) => [Number(p.longitude), Number(p.latitude)])
        const spot = (kind, coordinates) => ({
          type: 'Feature',
          properties: { kind },
          geometry: { type: 'Point', coordinates },
        })
        map = new maplibre.Map({
          container: box.current,
          style: satellite || STREETS,
          bounds: route.reduce((b, p) => b.extend(p), new maplibre.LngLatBounds(route[0], route[0])),
          fitBoundsOptions: { padding: 48, maxZoom: 16 },
          cooperativeGestures: true, // so scrolling the page doesn't zoom the map
          dragRotate: false,
          attributionControl: { compact: false, customAttribution: [] }, // one line, so it doesn't cover the route on phones
        })
        map.touchZoomRotate.disableRotation()
        map.addControl(new maplibre.NavigationControl({ showCompass: false }), 'top-right')
        map.on('load', () => {
          map.addSource('route', {
            type: 'geojson',
            data: { type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: route } },
          })
          map.addSource('ends', {
            type: 'geojson',
            data: { type: 'FeatureCollection', features: [spot('finish', route.at(-1)), spot('start', route[0])] },
          })
          const layout = { 'line-join': 'round', 'line-cap': 'round' }
          map.addLayer({ id: 'edge', type: 'line', source: 'route', layout, paint: { 'line-color': '#fff', 'line-width': 8 } })
          map.addLayer({ id: 'route', type: 'line', source: 'route', layout, paint: { 'line-color': RED, 'line-width': 4 } })
          map.addLayer({
            id: 'ends',
            type: 'circle',
            source: 'ends',
            paint: {
              'circle-radius': 6,
              'circle-color': ['match', ['get', 'kind'], 'start', '#fff', RED],
              'circle-stroke-color': ['match', ['get', 'kind'], 'start', RED, '#fff'],
              'circle-stroke-width': 3,
            },
          })
          // Once everything is drawn, so the map never shows without the route.
          map.once('idle', () => {
            setPhotos(!!satellite)
            setReady(true)
          })
        })
      })
      .catch(() => {}) // no connection or no WebGL: the drawing below stays
    return () => {
      gone = true
      map?.remove()
    }
  }, [points])

  if (points.length < 2) return null

  return (
    <figure>
      <div className="relative h-80 sm:h-[30rem]">
        <div ref={box} className="!absolute inset-0" />
        {!ready && <Shape points={points} />}
        {/* MapTiler's free plan asks for its logo. */}
        {ready && photos && (
          <a href="https://www.maptiler.com" target="_blank" rel="noreferrer" className="absolute left-2.5 top-2.5">
            <img src="https://api.maptiler.com/resources/logo.svg" alt="MapTiler" />
          </a>
        )}
      </div>
      <figcaption className="flex gap-6 pt-3 text-sm text-muted">
        <span className="flex items-center gap-2"><i className="w-3 h-3 rounded-full border-2 border-track" />Start</span>
        <span className="flex items-center gap-2"><i className="w-3 h-3 rounded-full bg-track" />Finish</span>
      </figcaption>
    </figure>
  )
}

/** The shape of the route on its own, north up, until the map has loaded or if it can't. */
function Shape({ points }) {
  // Longitude lines get closer together away from the equator.
  const squeeze = Math.cos((points[0].latitude * Math.PI) / 180)
  const xs = points.map((p) => p.longitude * squeeze)
  const ys = points.map((p) => -p.latitude)
  // reduce, not Math.min(...xs): a long run has more points than a call can take arguments.
  const min = (values) => values.reduce((a, b) => Math.min(a, b))
  const max = (values) => values.reduce((a, b) => Math.max(a, b))
  const [left, top] = [min(xs), min(ys)]
  const [width, height] = [max(xs) - left, max(ys) - top]
  const scale = (SIZE - PAD * 2) / (Math.max(width, height) || 1)
  const place = (i) => [
    (SIZE - width * scale) / 2 + (xs[i] - left) * scale,
    (SIZE - height * scale) / 2 + (ys[i] - top) * scale,
  ]
  const [startX, startY] = place(0)
  const [endX, endY] = place(points.length - 1)

  return (
    <svg viewBox={`0 0 ${SIZE} ${SIZE}`} role="img" aria-label="Shape of the route" className="absolute inset-0 w-full h-full bg-track">
      <polyline
        points={points.map((_, i) => place(i).map((n) => n.toFixed(1)).join()).join(' ')}
        fill="none"
        stroke="#fff"
        strokeWidth="4"
        strokeLinejoin="round"
        strokeLinecap="round"
      />
      <circle cx={startX} cy={startY} r="8" fill={RED} stroke="#fff" strokeWidth="3" />
      <circle cx={endX} cy={endY} r="5" fill="#fff" />
    </svg>
  )
}
