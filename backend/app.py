from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json

from data_loader import load_fani_data
from graph_builder import build_evacuation_graph
from qubo import build_qubo
from qaoa import run_qaoa, decode_assignment
from baseline import greedy_assignment, compute_clearance_time

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class OptimizeRequest(BaseModel):
    p: int = 2
    max_iter: int = 150
    capacity_penalty: float = 10.0
    assignment_penalty: float = 8.0
    storm_track: list = None
    villages: list = None
    shelters: list = None

@app.post("/optimize")
def optimize(req: OptimizeRequest):
    # 1. Load data
    data = load_fani_data()
    villages = req.villages if req.villages else data["villages"]
    shelters = req.shelters if req.shelters else data["shelters"]
    track = req.storm_track if req.storm_track else data["track"]

    # 2. Build graph (with potentially updated track)
    # We need a modified build_evacuation_graph that takes parameters
    from graph_builder import build_evacuation_graph_custom
    G = build_evacuation_graph_custom(villages, shelters, track)

    # 3. Build QUBO
    Q, n_vars, n_villages, n_shelters = build_qubo(
        G, villages, shelters, 
        capacity_penalty=req.capacity_penalty, 
        assignment_penalty=req.assignment_penalty
    )

    # 4. Run QAOA
    bitstring, qaoa_cost, cost_history = run_qaoa(
        Q, n_vars, p=req.p, max_iter=req.max_iter
    )
    qaoa_assignment = decode_assignment(bitstring, villages, shelters)
    qaoa_time = compute_clearance_time(qaoa_assignment, villages, shelters, G)

    # 5. Run baseline
    baseline_assignment = greedy_assignment(villages, shelters, G)
    baseline_time = compute_clearance_time(baseline_assignment, villages, shelters, G)

    # 6. Build route data for frontend
    def build_routes(assignment):
        shelter_map = {s["id"]: s for s in shelters}
        village_map = {v["id"]: v for v in villages}
        routes = []
        for vid, sid in assignment.items():
            v = village_map[vid]
            s = shelter_map[sid]
            edge = G.get_edge_data(vid, sid)
            routes.append({
                "village_id": vid,
                "village_name": v["name"],
                "shelter_id": sid,
                "shelter_name": s["name"],
                "village_coords": [v["lat"], v["lon"]],
                "shelter_coords": [s["lat"], s["lon"]],
                "flood_risk": edge["flood_risk"] if edge else 0,
                "travel_time_hr": edge["travel_time_hr"] if edge else 0,
            })
        return routes

    return {
        "qaoa": {
            "clearance_hours": qaoa_time,
            "assignment": qaoa_assignment,
            "routes": build_routes(qaoa_assignment),
            "cost_history": cost_history[-20:],
        },
        "baseline": {
            "clearance_hours": baseline_time,
            "assignment": baseline_assignment,
            "routes": build_routes(baseline_assignment),
        },
        "hours_saved": round(baseline_time - qaoa_time, 2),
        "villages": villages,
        "shelters": shelters,
        "storm_track": track,
    }

@app.get("/health")
def health():
    return {"status": "ok"}
