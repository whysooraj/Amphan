import logging
import numpy as np
from scipy.optimize import minimize

logger = logging.getLogger(__name__)


def qubo_to_ising(Q):
    """
    Convert upper-triangular QUBO matrix Q (x^T Q x, x in {0, 1})
    to Ising parameters (h, J, offset) via x_i = (1 - z_i) / 2, z_i in {+1, -1}.
    Returns h (n,), upper-triangular J (n, n), offset (float).
    """
    Q_u = np.triu(np.asarray(Q, dtype=float))
    n = Q_u.shape[0]
    h = np.zeros(n, dtype=float)
    J = np.zeros((n, n), dtype=float)
    offset = 0.0
    for i in range(n):
        offset += Q_u[i, i] / 2.0
        h[i] -= Q_u[i, i] / 2.0
        for j in range(i + 1, n):
            if Q_u[i, j] != 0.0:
                offset += Q_u[i, j] / 4.0
                J[i, j] = Q_u[i, j] / 4.0
                h[i] -= Q_u[i, j] / 4.0
                h[j] -= Q_u[i, j] / 4.0
    return h, J, float(offset)


def _solve_qubo_sa(Q, max_iter=150, seed=42):
    """Simulated annealing over the full QUBO matrix when n_vars exceeds simulator qubit cap."""
    Q_u = np.triu(np.asarray(Q, dtype=float))
    n = Q_u.shape[0]
    diag = np.diag(Q_u)
    Q_off = Q_u + Q_u.T - 2.0 * np.diag(diag)
    rng = np.random.default_rng(seed)

    x = rng.integers(0, 2, size=n, dtype=int)
    energy = float(x @ Q_u @ x)
    best_x = x.copy()
    best_energy = energy

    total_steps = max(max_iter * 20, 2000)
    t_start = max(1.0, float(np.max(np.abs(Q_u))) * 2.0)
    t_end = 0.01
    sample_every = max(1, total_steps // max(1, max_iter))
    all_costs = []

    for step in range(total_steps):
        temp = t_start * ((t_end / t_start) ** (step / max(1, total_steps - 1)))
        k = int(rng.integers(0, n))
        direction = 1 - 2 * int(x[k])
        delta = direction * (diag[k] + float(Q_off[k] @ x))
        if delta <= 0.0 or rng.random() < np.exp(-delta / temp):
            x[k] = 1 - x[k]
            energy += delta
            if energy < best_energy:
                best_energy = energy
                best_x = x.copy()
        if (step + 1) % sample_every == 0:
            all_costs.append(best_energy)

    # Greedy 1-bit polish from best state
    improved = True
    while improved:
        improved = False
        for k in range(n):
            direction = 1 - 2 * int(best_x[k])
            delta = direction * (diag[k] + float(Q_off[k] @ best_x))
            if delta < -1e-9:
                best_x[k] = 1 - best_x[k]
                best_energy += delta
                improved = True

    if not all_costs or all_costs[-1] > best_energy:
        all_costs.append(best_energy)
    return best_x.tolist(), float(best_energy), all_costs


def run_qaoa(Q, n_vars, p=2, n_shots=1000, max_iter=150, max_qubits=12, seed=42):
    """
    Minimize x^T Q x over binary variables x.
    Uses PennyLane QAOA (Ising-mapped) when n_vars <= max_qubits;
    falls back to full-variable simulated annealing above max_qubits instead of truncating.
    """
    Q_full = np.triu(np.asarray(Q[:n_vars, :n_vars], dtype=float))
    if n_vars > max_qubits:
        logger.warning(
            "n_vars=%d exceeds max_qubits=%d; running full-variable simulated annealing instead of truncating",
            n_vars, max_qubits,
        )
        return _solve_qubo_sa(Q_full, max_iter=max_iter, seed=seed)

    import pennylane as qml

    n_qubits = n_vars
    h, J, _ = qubo_to_ising(Q_full)
    dev = qml.device("lightning.qubit", wires=n_qubits)

    states = ((np.arange(1 << n_qubits)[:, None] >> np.arange(n_qubits - 1, -1, -1)) & 1).astype(float)
    state_costs = np.einsum("ij,jk,ik->i", states, Q_full, states)

    @qml.qnode(dev)
    def qaoa_circuit(gamma, beta):
        for i in range(n_qubits):
            qml.Hadamard(wires=i)

        for layer in range(p):
            for i in range(n_qubits):
                for j in range(i + 1, n_qubits):
                    if abs(J[i, j]) > 1e-9:
                        qml.CNOT(wires=[i, j])
                        qml.RZ(2.0 * gamma[layer] * J[i, j], wires=j)
                        qml.CNOT(wires=[i, j])
                if abs(h[i]) > 1e-9:
                    qml.RZ(2.0 * gamma[layer] * h[i], wires=i)

            for i in range(n_qubits):
                qml.RX(2.0 * beta[layer], wires=i)

        return qml.probs(wires=range(n_qubits))

    last_cost = [0.0]

    def objective(params):
        probs = np.asarray(qaoa_circuit(params[:p], params[p:]), dtype=float)
        cost = float(probs @ state_costs)
        last_cost[0] = cost
        return cost

    all_costs = []

    def callback(_params):
        all_costs.append(last_cost[0])

    rng = np.random.default_rng(seed)
    init_params = rng.uniform(0, np.pi, 2 * p)
    result = minimize(
        objective,
        init_params,
        method="COBYLA",
        options={"maxiter": max_iter, "rhobeg": 0.5},
        callback=callback,
    )

    probs = np.asarray(qaoa_circuit(result.x[:p], result.x[p:]), dtype=float)
    best_idx = int(np.argmax(probs))
    best_bitstring = [int(b) for b in format(best_idx, f"0{n_qubits}b")]
    best_cost = float(state_costs[best_idx])

    return best_bitstring, best_cost, all_costs


def decode_assignment(bitstring, villages, shelters, graph=None):
    """
    Convert flat bitstring back to village -> shelter mapping.
    If a village has no assignment (all zeros), assign to nearest shelter.
    """
    n_shelters = len(shelters)
    assignment = {}

    for i, v in enumerate(villages):
        assigned = False
        for j, s in enumerate(shelters):
            flat_idx = i * n_shelters + j
            if flat_idx < len(bitstring) and bitstring[flat_idx] == 1:
                assignment[v["id"]] = s["id"]
                assigned = True
                break
        if not assigned:
            if graph is not None:
                best_shelter = min(
                    shelters,
                    key=lambda s: (graph.get_edge_data(v["id"], s["id"]) or {"weight": float("inf")})["weight"],
                )
                assignment[v["id"]] = best_shelter["id"]
            else:
                assignment[v["id"]] = shelters[0]["id"]

    return assignment
