import React from 'react';
import { MapContainer, TileLayer, Marker, Popup, Polyline, CircleMarker } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

// Fix for default marker icons in Leaflet + React
import markerIcon from 'leaflet/dist/images/marker-icon.png';
import markerShadow from 'leaflet/dist/images/marker-shadow.png';

let DefaultIcon = L.icon({
    iconUrl: markerIcon,
    shadowUrl: markerShadow,
    iconSize: [25, 41],
    iconAnchor: [12, 41]
});
L.Marker.prototype.options.icon = DefaultIcon;

const MapView = ({ data, simData, activeMode, onStormDrag, onShelterDrag }) => {
    if (!data) return null;

    const { villages, shelters, qaoa, baseline } = data;
    const { storm_track } = simData; // Use simData for storm track
    const activeRoutes = activeMode === 'qaoa' ? qaoa.routes : baseline.routes;

    const center = [19.7, 85.5];

    return (
        <MapContainer center={center} zoom={9} scrollWheelZoom={true}>
            <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />

            {/* Storm Track */}
            <Polyline 
                positions={storm_track.map(p => [p.lat, p.lon])} 
                color="#ef4444" 
                weight={2} 
                dashArray="5, 10"
            />
            {storm_track.map((point, idx) => (
                <Marker 
                    key={`track-${idx}`}
                    position={[point.lat, point.lon]}
                    draggable={true}
                    eventHandlers={{
                        dragend: (e) => onStormDrag(idx, e.target.getLatLng())
                    }}
                >
                    <Popup>
                        Storm Point: {point.time}<br/>
                        Drag to adjust landfall simulation.
                    </Popup>
                </Marker>
            ))}

            {/* Villages */}
            {villages.map(v => (
                <CircleMarker 
                    key={v.id} 
                    center={[v.lat, v.lon]} 
                    radius={6} 
                    color="#2563eb"
                    fillColor="#2563eb"
                    fillOpacity={1}
                >
                    <Popup>
                        <strong>{v.name}</strong><br/>
                        Pop: {v.population}
                    </Popup>
                </CircleMarker>
            ))}

            {/* Shelters */}
            {shelters.map((s, idx) => (
                <Marker 
                    key={s.id} 
                    position={[s.lat, s.lon]}
                    draggable={true}
                    eventHandlers={{
                        dragend: (e) => onShelterDrag(idx, e.target.getLatLng())
                    }}
                >
                    <Popup>
                        <strong>{s.name}</strong><br/>
                        Capacity: {s.capacity}
                    </Popup>
                </Marker>
            ))}

            {/* Routes */}
            {activeRoutes.map((route, idx) => (
                <Polyline 
                    key={`route-${idx}`}
                    positions={[route.village_coords, route.shelter_coords]}
                    color={activeMode === 'qaoa' ? '#22c55e' : '#64748b'}
                    weight={3 + route.flood_risk * 5}
                    opacity={0.8}
                >
                    <Popup>
                        Route: {route.village_name} &rarr; {route.shelter_name}<br/>
                        Travel Time: {route.travel_time_hr}h<br/>
                        Flood Risk: {(route.flood_risk * 100).toFixed(1)}%
                    </Popup>
                </Polyline>
            ))}
        </MapContainer>
    );
};

export default MapView;
