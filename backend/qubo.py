import numpy as np

def build_qubo(graph, villages, shelters, capacity_penalty=10.0, assignment_penalty=8.0):
    """
    Build QUBO matrix for the evacuation assignment problem.
    """
    n_villages = len(villages)
    n_shelters = len(shelters)
    n_vars = n_villages * n_shelters

    Q = np.zeros((n_vars, n_vars))

    def idx(i, j):
        return i * n_shelters + j

    # --- Term 1: minimize weighted travel time ---
    for i, v in enumerate(villages):
        for j, s in enumerate(shelters):
            edge_data = graph.get_edge_data(v["id"], s["id"])
            if edge_data:
                weight = edge_data["weight"]
                Q[idx(i,j), idx(i,j)] += weight  # diagonal (linear term)

    # --- Term 2: each village assigned to exactly one shelter ---
    for i in range(n_villages):
        for j in range(n_shelters):
            Q[idx(i,j), idx(i,j)] += assignment_penalty * (1 - 2)
            for k in range(n_shelters):
                if j != k:
                    Q[idx(i,j), idx(i,k)] += assignment_penalty

    # --- Term 3: soft capacity constraint ---
    for j, s in enumerate(shelters):
        cap = s["capacity"]
        if cap <= 0:
            raise ValueError(f"Shelter {s['id']} capacity must be positive")
        for i1, v1 in enumerate(villages):
            for i2, v2 in enumerate(villages):
                pop_product = (v1["population"] / 1000) * (v2["population"] / 1000)
                Q[idx(i1,j), idx(i2,j)] += capacity_penalty * pop_product / (cap / 1000) ** 2

    # Make upper triangular (QUBO convention)
    Q = np.triu(Q + Q.T - np.diag(np.diag(Q)))

    return Q, n_vars, n_villages, n_shelters
