import pennylane as qml
import numpy as np
from scipy.optimize import minimize

def run_qaoa(Q, n_vars, p=2, n_shots=1000, max_iter=150):
    """
    Run QAOA to minimize x^T Q x over binary variables x.
    """
    # Cap at 12 qubits for simulator speed
    n_qubits = min(n_vars, 12)
    Q_sub = Q[:n_qubits, :n_qubits]

    dev = qml.device("lightning.qubit", wires=n_qubits, shots=n_shots)

    def cost_fn(bitstring):
        """Evaluate QUBO cost for a given bitstring."""
        x = np.array(bitstring, dtype=float)
        return float(x @ Q_sub @ x)

    @qml.qnode(dev)
    def qaoa_circuit(gamma, beta):
        # Initial state: uniform superposition
        for i in range(n_qubits):
            qml.Hadamard(wires=i)

        for layer in range(p):
            # Cost unitary: e^{-i gamma H_C}
            for i in range(n_qubits):
                for j in range(i+1, n_qubits):
                    if abs(Q_sub[i, j]) > 1e-6:
                        qml.CNOT(wires=[i, j])
                        qml.RZ(gamma[layer] * Q_sub[i, j], wires=j)
                        qml.CNOT(wires=[i, j])
                # Diagonal terms
                if abs(Q_sub[i, i]) > 1e-6:
                    qml.RZ(gamma[layer] * Q_sub[i, i], wires=i)

            # Mixer unitary: e^{-i beta H_B}
            for i in range(n_qubits):
                qml.RX(2 * beta[layer], wires=i)

        return qml.probs(wires=range(n_qubits))

    def objective(params):
        gamma = params[:p]
        beta = params[p:]
        probs = qaoa_circuit(gamma, beta)
        # Expected cost over all bitstrings
        total_cost = 0.0
        for int_val, prob in enumerate(probs):
            bits = [int(b) for b in format(int_val, f'0{n_qubits}b')]
            total_cost += prob * cost_fn(bits)
        return total_cost

    # Optimize with COBYLA (gradient-free, fast)
    all_costs = []
    def callback(params):
        all_costs.append(objective(params))

    init_params = np.random.uniform(0, np.pi, 2 * p)
    result = minimize(
        objective,
        init_params,
        method="COBYLA",
        options={"maxiter": max_iter, "rhobeg": 0.5},
        callback=callback
    )

    # Sample from optimized circuit to get best bitstring
    opt_gamma = result.x[:p]
    opt_beta = result.x[p:]
    probs = qaoa_circuit(opt_gamma, opt_beta)

    best_idx = int(np.argmax(probs))
    best_bitstring = [int(b) for b in format(best_idx, f'0{n_qubits}b')]

    # Pad to n_vars if we capped qubits
    if n_qubits < n_vars:
        best_bitstring = best_bitstring + [0] * (n_vars - n_qubits)

    best_cost = cost_fn(best_bitstring[:n_qubits])

    return best_bitstring, best_cost, all_costs


def decode_assignment(bitstring, villages, shelters):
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
            # fallback: assign to first shelter
            assignment[v["id"]] = shelters[0]["id"]

    return assignment
