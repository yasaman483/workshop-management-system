import { useEffect, useMemo } from 'react'
import L from 'leaflet'
import { MapContainer, Marker, TileLayer, useMap, useMapEvents } from 'react-leaflet'

const markerIcon = L.divIcon({
  className: 'workshop-marker',
  html: '<span class="workshop-marker-tip">⌖</span>',
  iconSize: [32, 32],
  iconAnchor: [16, 32],
})

const ISFAHAN: [number, number] = [32.65, 51.67]

interface WorkshopMapProps {
  position: [number, number] | null
  onPick: (position: [number, number]) => void
  readOnly?: boolean
}

function MapClickHandler({ onPick, readOnly }: Pick<WorkshopMapProps, 'onPick' | 'readOnly'>) {
  useMapEvents({
    click(event) {
      if (!readOnly)
        onPick([Number(event.latlng.lat.toFixed(6)), Number(event.latlng.lng.toFixed(6))])
    },
  })
  return null
}

function Recenter({ position }: { position: [number, number] }) {
  const map = useMap()
  useEffect(() => {
    map.setView(position, Math.max(map.getZoom(), 13))
  }, [map, position])
  return null
}

export default function WorkshopMap({ position, onPick, readOnly = false }: WorkshopMapProps) {
  const center = useMemo<[number, number]>(() => position ?? ISFAHAN, [position])

  return (
    <div className="map-shell">
      <MapContainer
        center={center}
        zoom={position ? 13 : 6}
        scrollWheelZoom
        className="leaflet-map"
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <MapClickHandler onPick={onPick} readOnly={readOnly} />
        {position && <Recenter position={position} />}
        {position && (
          <Marker
            position={position}
            icon={markerIcon}
            draggable={!readOnly}
            eventHandlers={{
              dragend(event) {
                const latlng = event.target.getLatLng()
                onPick([Number(latlng.lat.toFixed(6)), Number(latlng.lng.toFixed(6))])
              },
            }}
          />
        )}
      </MapContainer>
      <div className="map-hint">
        <span>
          {readOnly ? 'موقعیت تعمیرگاه روی نقشه' : 'روی نقشه کلیک کنید یا نشانگر را جابهجا کنید'}
        </span>
        <span dir="ltr">
          {position
            ? `${position[0].toFixed(6)}, ${position[1].toFixed(6)}`
            : 'latitude, longitude'}
        </span>
      </div>
    </div>
  )
}
