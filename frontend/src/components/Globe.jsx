import { useRef, useEffect, useMemo } from 'react'
import GlobeGL from 'react-globe.gl'
import * as THREE from 'three'

const EARTH_RADIUS_KM = 6371

/** Generate a great-circle polygon ring (N vertices) around a center point. */
function circlePolygon(lat, lon, radiusDeg, nPts = 72) {
  const toRad = (d) => (d * Math.PI) / 180
  const toDeg = (r) => (r * 180) / Math.PI
  const latR = toRad(lat)
  const lonR = toRad(lon)
  const d = toRad(radiusDeg)
  const coords = []

  for (let i = 0; i <= nPts; i++) {
    const bearing = (i / nPts) * 2 * Math.PI
    const lat2 = Math.asin(
      Math.sin(latR) * Math.cos(d) + Math.cos(latR) * Math.sin(d) * Math.cos(bearing),
    )
    const lon2 =
      lonR +
      Math.atan2(
        Math.sin(bearing) * Math.sin(d) * Math.cos(latR),
        Math.cos(d) - Math.sin(latR) * Math.sin(lat2),
      )
    coords.push([toDeg(lon2), toDeg(lat2)]) // GeoJSON: [lng, lat]
  }
  return coords
}

/** Build a procedural Three.js ISS mesh: central truss + four solar panels. */
function buildISSMesh() {
  const group = new THREE.Group()
  const silver = new THREE.MeshLambertMaterial({ color: 0xc0c8d0 })
  const panel  = new THREE.MeshLambertMaterial({ color: 0x1a2a5e, emissive: 0x0a1030 })

  // Central truss (elongated along X)
  group.add(new THREE.Mesh(new THREE.BoxGeometry(2.8, 0.18, 0.18), silver))

  // Habitation module cluster (slightly thicker box at centre)
  group.add(new THREE.Mesh(new THREE.BoxGeometry(0.6, 0.32, 0.32), silver))

  // Solar array panels — two pairs offset along the truss and spread on Z
  const panelGeo = new THREE.BoxGeometry(0.9, 0.04, 0.38)
  for (const [x, z] of [[1.1, 0.28], [1.1, -0.28], [-1.1, 0.28], [-1.1, -0.28]]) {
    const p = new THREE.Mesh(panelGeo, panel)
    p.position.set(x, 0.18, z)
    group.add(p)
  }

  return group
}

export default function Globe({ issPosition, track, observer, onGlobeClick, width, height }) {
  const globeRef = useRef()

  // ── Auto-aim at ISS on first load ──────────────────────────────────────
  useEffect(() => {
    if (issPosition && globeRef.current) {
      globeRef.current.pointOfView(
        { lat: issPosition.latitude, lng: issPosition.longitude, altitude: 2.5 },
        1000,
      )
    }
  }, [!!issPosition]) // only once when position first arrives

  // ── ISS custom layer data ──────────────────────────────────────────────
  const issCustomData = useMemo(() => {
    if (!issPosition) return []
    return [{
      lat: issPosition.latitude,
      lng: issPosition.longitude,
      alt: issPosition.altitude / EARTH_RADIUS_KM,
      label: `ISS  ${issPosition.altitude.toFixed(0)} km`,
    }]
  }, [issPosition])

  // ── Observer point ─────────────────────────────────────────────────────
  const observerPoints = useMemo(() => {
    if (!observer) return []
    return [{
      lat: observer.lat,
      lng: observer.lon,
      alt: 0,
      color: '#fbbf24',
      radius: 0.35,
      label: observer.name ?? 'Observer',
    }]
  }, [observer])

  // ── ISS footprint polygon ──────────────────────────────────────────────
  const footprintPolygons = useMemo(() => {
    if (!issPosition) return []
    const radiusDeg = issPosition.footprint / 111.32
    return [{
      id: 'footprint',
      geometry: {
        type: 'Polygon',
        coordinates: [circlePolygon(issPosition.latitude, issPosition.longitude, radiusDeg)],
      },
    }]
  }, [issPosition])

  // ── Orbital track paths ────────────────────────────────────────────────
  const paths = useMemo(() => {
    if (!track || track.length === 0) return []
    const past = track.filter((p) => p.past)
    const future = track.filter((p) => !p.past)
    const ISS_ALT = issPosition ? issPosition.altitude / EARTH_RADIUS_KM : 0.07
    const result = []
    if (past.length > 1) {
      result.push({ id: 'past', coords: past.map((p) => [p.lat, p.lon, ISS_ALT]), color: 'rgba(251, 146, 60, 0.5)' })
    }
    if (future.length > 1) {
      result.push({ id: 'future', coords: future.map((p) => [p.lat, p.lon, ISS_ALT]), color: 'rgba(0, 229, 255, 0.5)' })
    }
    return result
  }, [track, issPosition])

  return (
    <GlobeGL
      ref={globeRef}
      width={width}
      height={height}
      // ── Visuals ────────────────────────────────────────────────────────
      globeImageUrl="//unpkg.com/three-globe/example/img/earth-night.jpg"
      bumpImageUrl="//unpkg.com/three-globe/example/img/earth-topology.png"
      backgroundImageUrl="//unpkg.com/three-globe/example/img/night-sky.png"
      atmosphereColor="rgba(30, 120, 255, 0.25)"
      atmosphereAltitude={0.18}
      // ── ISS 3D model ───────────────────────────────────────────────────
      customLayerData={issCustomData}
      customThreeObject={() => buildISSMesh()}
      customThreeObjectUpdate={(obj) => {
        const s = 0.008
        obj.scale.set(s, s, s)
      }}
      customLayerLabel="label"
      // ── Observer point ─────────────────────────────────────────────────
      pointsData={observerPoints}
      pointLat="lat"
      pointLng="lng"
      pointAltitude="alt"
      pointColor="color"
      pointRadius="radius"
      pointLabel="label"
      // ── Footprint polygon ──────────────────────────────────────────────
      polygonsData={footprintPolygons}
      polygonGeoJsonGeometry="geometry"
      polygonCapColor={() => 'rgba(0, 229, 255, 0.04)'}
      polygonSideColor={() => 'rgba(0, 229, 255, 0.0)'}
      polygonStrokeColor={() => 'rgba(0, 229, 255, 0.35)'}
      // ── Track paths ────────────────────────────────────────────────────
      pathsData={paths}
      pathPoints="coords"
      pathColor="color"
      pathStroke={1.5}
      pathDashLength={0.1}
      pathDashGap={0.008}
      pathDashAnimateTime={3000}
      // ── Interaction ────────────────────────────────────────────────────
      onGlobeClick={({ lat, lng }) => onGlobeClick?.({ lat, lon: lng })}
      enablePointerInteraction
    />
  )
}
