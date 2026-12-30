import sys
from pathlib import Path

import networkx as nx
import numpy as np
import pytest
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import OptimizeRequest
from data_loader import load_fani_data
from qaoa import decode_assignment, qubo_to_ising, run_qaoa
from qubo import build_qubo


def _graph_with_weights(villages, shelters, weights):
    G = nx.Graph()
    for v in villages:
        G.add_node(v["id"])
    for s in shelters:
        G.add_node(s["id"])
    for (vid, sid), w in weights.items():
        G.add_edge(vid, sid, weight=w, travel_time_hr=w, flood_risk=0.0)
    return G


def test_travel_weight_sign_penalizes_longer_route():
    villages = [{"id": "V1", "population": 1000}]
    shelters = [{"id": "S1", "capacity": 5000}, {"id": "S2", "capacity": 5000}]
    G = _graph_with_weights(villages, shelters, {("V1", "S1"): 0.5, ("V1", "S2"): 4.0})

    Q, _, _, _ = build_qubo(G, villages, shelters, capacity_penalty=10.0, assignment_penalty=8.0)
    short_cost = float(np.array([1, 0]) @ Q @ np.array([1, 0]))
    long_cost = float(np.array([0, 1]) @ Q @ np.array([0, 1]))
    assert short_cost < long_cost


def test_capacity_diagonal_penalizes_small_shelter():
    villages = [{"id": "V1", "population": 5000}]
    shelters = [{"id": "S1", "capacity": 5000}, {"id": "S2", "capacity": 10000}]
    G = _graph_with_weights(villages, shelters, {("V1", "S1"): 1.0, ("V1", "S2"): 1.0})

    Q, _, _, _ = build_qubo(G, villages, shelters, capacity_penalty=10.0, assignment_penalty=8.0)
    small_cost = float(np.array([1, 0]) @ Q @ np.array([1, 0]))
    large_cost = float(np.array([0, 1]) @ Q @ np.array([0, 1]))
    assert small_cost > large_cost


def test_qubo_to_ising_exact_equivalence():
    Q = np.array([[2.0, -3.0, 1.5], [0.0, -1.0, 4.0], [0.0, 0.0, 0.5]])
    h, J, offset = qubo_to_ising(Q)
    for mask in range(1 << 3):
        x = np.array([(mask >> i) & 1 for i in range(3)], dtype=float)
        z = 1.0 - 2.0 * x
        e_qubo = float(x @ Q @ x)
        e_ising = float(offset + h @ z + z @ J @ z)
        assert np.isclose(e_qubo, e_ising)


def test_full_24_var_problem_not_truncated():
    data = load_fani_data()
    villages, shelters = data["villages"], data["shelters"]
    weights = {
        (v["id"], s["id"]): 0.5 + 0.3 * ((i + j) % 3)
        for i, v in enumerate(villages)
        for j, s in enumerate(shelters)
    }
    G = _graph_with_weights(villages, shelters, weights)
    Q, n_vars, _, n_shelters = build_qubo(G, villages, shelters, capacity_penalty=10.0, assignment_penalty=8.0)
    assert n_vars == 24

    bits, cost, history = run_qaoa(Q, n_vars, max_iter=150, seed=42)
    assert len(bits) == n_vars
    assert history
    # Tail villages (vars 12..23) must actually be assigned, not zero-padded
    assert sum(bits[12:]) > 0
    truncated = np.array(bits[:12] + [0] * 12, dtype=float)
    assert cost < float(truncated @ Q @ truncated)

    # When assignment_penalty dominates per-village capacity cost, every village gets exactly 1 shelter
    Q_strict, _, _, _ = build_qubo(G, villages, shelters, capacity_penalty=10.0, assignment_penalty=50.0)
    strict_bits, _, _ = run_qaoa(Q_strict, n_vars, max_iter=150, seed=42)
    for i in range(len(villages)):
        assert sum(strict_bits[i * n_shelters : (i + 1) * n_shelters]) == 1


def test_decode_assignment_uses_nearest_shelter_from_graph():
    villages = [{"id": "V1", "population": 1000}]
    shelters = [{"id": "S1", "capacity": 5000}, {"id": "S2", "capacity": 5000}]
    G = _graph_with_weights(villages, shelters, {("V1", "S1"): 5.0, ("V1", "S2"): 0.5})
    assert decode_assignment([0, 0], villages, shelters, graph=G) == {"V1": "S2"}


@pytest.mark.parametrize(
    "payload",
    [
        {"p": 0},
        {"max_iter": 9999},
        {"storm_track": [{"lat": 19.5, "lon": 85.0}]},
        {"shelters": [{"id": "S1", "name": "Zero", "lat": 19.8, "lon": 85.8, "capacity": 0}]},
    ],
)
def test_optimize_request_bounds(payload):
    with pytest.raises(ValidationError):
        OptimizeRequest(**payload)
