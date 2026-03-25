import networkx as nx
from data_loader import load_fani_data, compute_flood_risk, haversine_km, get_osrm_distance

def build_evacuation_graph():
    data = load_fani_data()
    return build_evacuation_graph_custom(data["villages"], data["shelters"], data["track"]), data

def build_evacuation_graph_custom(villages, shelters, track):
    G = nx.Graph()

    # Add village nodes
    for v in villages:
        G.add_node(v["id"], **v, node_type="village")

    # Add shelter nodes
    for s in shelters:
        G.add_node(s["id"], **s, node_type="shelter")

    # Add edges: each village can go to each shelter
    AVG_SPEED_KMH = 40  # evacuation convoy speed

    for v in villages:
        for s in shelters:
            dist_km = get_osrm_distance(v["lat"], v["lon"], s["lat"], s["lon"])
            flood_risk = compute_flood_risk(v, s, track)
            travel_time = dist_km / AVG_SPEED_KMH

            # Flood risk multiplies travel time
            weight = travel_time * (1 + 4 * flood_risk)

            G.add_edge(
                v["id"], s["id"],
                distance_km=round(dist_km, 2),
                flood_risk=flood_risk,
                travel_time_hr=round(travel_time, 3),
                weight=round(weight, 3)
            )

    return G
