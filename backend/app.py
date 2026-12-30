from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional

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

class TrackPoint(BaseModel):
    time: Optional[str] = None
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    wind_kmh: Optional[float] = Field(None, ge=0.0)

class Village(BaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    population: int = Field(..., ge=0, le=10_000_000)

class Shelter(BaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    capacity: int = Field(..., gt=0, le=10_000_000)

class OptimizeRequest(BaseModel):
    p: int = Field(2, ge=1, le=10)
    max_iter: int = Field(150, ge=1, le=500)
    capacity_penalty: float = Field(10.0, ge=0.0, le=1000.0)
    assignment_penalty: float = Field(8.0, ge=0.0, le=1000.0)
    storm_track: Optional[List[TrackPoint]] = Field(None, min_length=2)
    villages: Optional[List[Village]] = Field(None, min_length=1)
    shelters: Optional[List[Shelter]] = Field(None, min_length=1)

@app.post("/optimize")
def optimize(req: OptimizeRequest):
    # 1. Load data
    data = load_fani_data()
    villages = [v.model_dump() for v in req.villages] if req.villages else data["villages"]
    shelters = [s.model_dump() for s in req.shelters] if req.shelters else data["shelters"]
    track = [t.model_dump() for t in req.storm_track] if req.storm_track else data["track"]
    if len({v["id"] for v in villages}) != len(villages):
        raise HTTPException(status_code=400, detail="Duplicate village ids")
    if len({s["id"] for s in shelters}) != len(shelters):
        raise HTTPException(status_code=400, detail="Duplicate shelter ids")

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
    qaoa_assignment = decode_assignment(bitstring, villages, shelters, graph=G)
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
