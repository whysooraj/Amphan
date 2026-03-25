from data_loader import haversine_km

def greedy_assignment(villages, shelters, graph):
    """
    Classical baseline: assign each village to its nearest shelter by edge weight.
    No optimization — just nearest neighbor.
    """
    assignment = {}
    for v in villages:
        best_shelter = None
        best_weight = float('inf')
        for s in shelters:
            edge = graph.get_edge_data(v["id"], s["id"])
            if edge and edge["weight"] < best_weight:
                best_weight = edge["weight"]
                best_shelter = s["id"]
        assignment[v["id"]] = best_shelter
    return assignment


def compute_clearance_time(assignment, villages, shelters, graph):
    """
    Total clearance time = time when last village finishes evacuating.
    Assumes parallel convoys (all villages move simultaneously).
    Returns hours.
    """
    shelter_map = {s["id"]: s for s in shelters}
    village_map = {v["id"]: v for v in villages}

    # Track shelter load over time
    shelter_arrival_times = {s["id"]: [] for s in shelters}

    for vid, sid in assignment.items():
        edge = graph.get_edge_data(vid, sid)
        if edge:
            shelter_arrival_times[sid].append(edge["travel_time_hr"])

    # Clearance = when all people have arrived
    # Simple model: convoys arrive in sequence at each shelter
    total_time = 0.0
    for sid, times in shelter_arrival_times.items():
        if times:
            # Sequential unloading: sum of all arrival times at this shelter
            shelter_time = sum(sorted(times))
            total_time = max(total_time, shelter_time)

    return round(total_time, 2)
