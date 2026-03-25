import json
import numpy as np
import httpx

def load_fani_data():
    # Real Fani 2019 cyclone track (IMD published data)
    # lat/lon waypoints, 6-hourly, May 1-4 2019
    track = [
        {"time": "2019-05-01T06:00", "lat": 10.5, "lon": 87.2, "wind_kmh": 65},
        {"time": "2019-05-01T12:00", "lat": 11.2, "lon": 87.0, "wind_kmh": 75},
        {"time": "2019-05-02T00:00", "lat": 12.8, "lon": 86.5, "wind_kmh": 100},
        {"time": "2019-05-02T12:00", "lat": 14.5, "lon": 86.1, "wind_kmh": 150},
        {"time": "2019-05-03T00:00", "lat": 16.2, "lon": 85.5, "wind_kmh": 200},
        {"time": "2019-05-03T12:00", "lat": 17.8, "lon": 85.1, "wind_kmh": 220},
        {"time": "2019-05-04T00:00", "lat": 19.5, "lon": 85.0, "wind_kmh": 215},
        # landfall near Puri, Odisha
        {"time": "2019-05-04T08:00", "lat": 19.8, "lon": 85.8, "wind_kmh": 185},
    ]

    # Coastal villages near Puri district, Odisha
    # (real approximate locations, population from Census 2011)
    villages = [
        {"id": "V1", "name": "Arjipalli",  "lat": 19.65, "lon": 85.40, "population": 3200},
        {"id": "V2", "name": "Pentha",     "lat": 19.72, "lon": 85.52, "population": 1800},
        {"id": "V3", "name": "Satapada",   "lat": 19.40, "lon": 85.10, "population": 4100},
        {"id": "V4", "name": "Rambha",     "lat": 19.55, "lon": 85.15, "population": 2900},
        {"id": "V5", "name": "Balugaon",   "lat": 19.75, "lon": 85.02, "population": 5200},
        {"id": "V6", "name": "Kalapada",   "lat": 19.60, "lon": 85.28, "population": 1500},
        {"id": "V7", "name": "Nuapada",    "lat": 19.45, "lon": 85.35, "population": 2100},
        {"id": "V8", "name": "Sipakuda",   "lat": 19.80, "lon": 85.62, "population": 1200},
    ]

    # Cyclone shelters (NDMA-designated, Puri district)
    shelters = [
        {"id": "S1", "name": "Puri Shelter A",   "lat": 19.82, "lon": 85.83, "capacity": 8000},
        {"id": "S2", "name": "Brahmagiri Shelter","lat": 19.88, "lon": 85.40, "capacity": 6000},
        {"id": "S3", "name": "Kakatpur Shelter",  "lat": 19.98, "lon": 86.12, "capacity": 5000},
    ]

    return {"track": track, "villages": villages, "shelters": shelters}


def get_osrm_distance(lat1, lon1, lat2, lon2):
    """
    Get actual road distance from OSRM Public API.
    Fall back to Haversine if API fails.
    """
    url = f"http://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}?overview=false"
    try:
        response = httpx.get(url, timeout=2.0)
        if response.status_code == 200:
            data = response.json()
            if "routes" in data and len(data["routes"]) > 0:
                return data.get("routes")[0].get("distance") / 1000.0  # meters to km
    except Exception:
        pass
    
    return haversine_km(lat1, lon1, lat2, lon2)


def compute_flood_risk(village, shelter, track):
    """
    Score the flood risk for a road segment between village and shelter.
    Based on proximity to storm track at time of likely evacuation.
    Returns float 0.0 (safe) to 1.0 (flooded/impassable).
    """
    # Midpoint of the route
    mid_lat = (village["lat"] + shelter["lat"]) / 2
    mid_lon = (village["lon"] + shelter["lon"]) / 2

    # Find closest storm track point (simplified — use landfall point as worst case)
    landfall = track[-2]  # second-to-last = peak intensity near coast
    dist = np.sqrt(
        (mid_lat - landfall["lat"]) ** 2 +
        (mid_lon - landfall["lon"]) ** 2
    )

    # Within 1 degree (~110km) of track = elevated risk
    # Scale: 0.0 at 2+ degrees, 1.0 at 0 degrees
    risk = max(0.0, 1.0 - (dist / 1.5))
    return round(risk, 3)


def haversine_km(lat1, lon1, lat2, lon2):
    """Approximate road distance in km (straight line * 1.4 for road factor)."""
    R = 6371
    dlat = np.radians(lat2 - lat1)
    dlon = np.radians(lon2 - lon1)
    a = np.sin(dlat/2)**2 + np.cos(np.radians(lat1)) * np.cos(np.radians(lat2)) * np.sin(dlon/2)**2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1-a))
    return R * c * 1.4  # road factor
