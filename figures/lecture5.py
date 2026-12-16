"""Lecture 5 figures: comparison of gradient methods, and repeated SPSA runs.

Two problems: the rotation-gate optimisation of Lecture 3 (exact expectation values)
and the VQE of Lecture 4 (HeH+ at R = 90 pm, 8192 shots per energy).

Run from the repository root:  uv run python figures/lecture5.py
"""
import numpy as np
import matplotlib.pyplot as plt
from qiskit import QuantumCircuit
from qiskit.circuit import ParameterVector
from qiskit.quantum_info import SparsePauliOp
from qiskit.primitives import StatevectorEstimator

from common import DATA, save
from lecture3 import far_target

XYZ = [[SparsePauliOp(p)] for p in "XYZ"]


# ---------- problem 1: rotation optimisation (Lecture 3) ----------
def rotation_problem():
    phi = ParameterVector("φ", 3)
    qc = QuantumCircuit(1)
    qc.ry(0.3 * np.pi, 0)
    qc.rz(phi[2], 0); qc.ry(phi[1], 0); qc.rz(phi[0], 0)
    target = far_target()
    est = StatevectorEstimator()
    bloch = lambda P: est.run([(qc, XYZ, np.atleast_2d(P))]).result()[0].data.evs.T     # (N, 3)
    # Squared distance L^2 = |r - t|^2 = 2 - 2 r.t: smooth, and itself an expectation value,
    # so the parameter-shift rule applies to it directly.
    loss = lambda P: np.sum((bloch(P) - target) ** 2, axis=1)
    def parameter_shift(P):
        v = loss(np.vstack([P + np.pi / 2 * np.eye(3), P - np.pi / 2 * np.eye(3)]))
        return (v[:3] - v[3:]) / 2
    return loss, parameter_shift, np.zeros(3)


# ---------- problem 2: VQE (Lecture 4) ----------
def vqe_problem(R=90, shots=8192, seed=0):
    params = np.loadtxt(DATA / "HamiltonianParameters.txt")
    row = params[params[:, 0] == R][0, 1:]
    p = ["I", "X", "Z"]
    H = SparsePauliOp.from_list([(p[k % 3] + p[k // 3], c / 2) for k, c in enumerate(row)]).simplify()
    th = ParameterVector("θ", 8)
    qc = QuantumCircuit(2)
    qc.rx(th[0], 0); qc.rz(th[1], 0); qc.rx(th[2], 1); qc.rz(th[3], 1)
    qc.cz(0, 1)
    qc.rx(th[4], 0); qc.rz(th[5], 0); qc.rx(th[6], 1); qc.rz(th[7], 1)
    est = StatevectorEstimator(seed=seed)
    energy = lambda P: est.run([(qc, H, np.atleast_2d(P))], precision=1 / np.sqrt(shots)).result()[0].data.evs
    def parameter_shift(P):
        e = energy(np.vstack([P + np.pi / 2 * np.eye(8), P - np.pi / 2 * np.eye(8)]))
        return (e[:8] - e[8:]) / 2
    E0 = np.linalg.eigvalsh(H.to_matrix()).min()
    return energy, parameter_shift, 2 * np.pi * np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]), E0


# ---------- the gradient methods ----------
def first_order_fd(f, P, c):
    v = f(np.vstack([P, P + c * np.eye(len(P))]))
    return (v[1:] - v[0]) / c

def second_order_fd(f, P, c):
    v = f(np.vstack([P + c * np.eye(len(P)), P - c * np.eye(len(P))]))
    return (v[:len(P)] - v[len(P):]) / (2 * c)

def descent(f, P0, grad, eta, iterations):
    P, hist = np.array(P0, float), []
    for _ in range(iterations):
        hist.append(f(P)[0])
        P = P - eta * grad(P)
    hist.append(f(P)[0])
    return np.array(hist)

def spsa(f, P0, a, c, iterations, rng):
    # SPSA as in Lecture 5: a_n = a / n, c_n = c / n^(1/3), Delta_n uniformly random +/-1.
    P, hist = np.array(P0, float), []
    for n in range(1, iterations + 1):
        hist.append(f(P)[0])
        an, cn = a / n, c / n ** (1 / 3)
        d = rng.choice([-1.0, 1.0], len(P))
        v = f(np.vstack([P + cn * d, P - cn * d]))
        P = P - an * (v[0] - v[1]) / (2 * cn * d)
    hist.append(f(P)[0])
    return np.array(hist)


SETTINGS = {
    "rotation": dict(iterations=80, eta=0.1, c=0.1, spsa_a=1.0, spsa_c=0.2),
    "vqe": dict(iterations=25, eta=0.5, c=0.1 * np.pi, spsa_a=3.0, spsa_c=0.3),
}


def comparison(problem, f, ps, P0, s):
    return {
        "first-order FD": descent(f, P0, lambda P: first_order_fd(f, P, s["c"]), s["eta"], s["iterations"]),
        "second-order FD": descent(f, P0, lambda P: second_order_fd(f, P, s["c"]), s["eta"], s["iterations"]),
        "SPSA": spsa(f, P0, s["spsa_a"], s["spsa_c"], s["iterations"], np.random.default_rng(1)),
        "parameter shift": descent(f, P0, ps, s["eta"], s["iterations"]),
    }


if __name__ == "__main__":
    loss, ps_rot, P0_rot = rotation_problem()
    energy, ps_vqe, P0_vqe, E0 = vqe_problem()
    s_rot, s_vqe = SETTINGS["rotation"], SETTINGS["vqe"]
    rot = comparison("rotation", loss, ps_rot, P0_rot, s_rot)
    vqe = comparison("vqe", energy, ps_vqe, P0_vqe, s_vqe)
    for name in rot:
        print(f"{name:16s} rotation L_final={rot[name][-1]:.4f}   VQE E_final={vqe[name][-1]:.4f}  (exact {E0:.4f})")

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4))
    for name, h in rot.items():
        a1.plot(h, "o-", ms=3, label=name)
    a1.set_xlabel("iteration"); a1.set_ylabel("loss $L^2$"); a1.legend()
    a2.axhline(E0, ls="--", c="k", label="exact")
    for name, h in vqe.items():
        a2.plot(h, "o-", ms=3, label=name)
    a2.set_xlabel("iteration"); a2.set_ylabel("energy (Hartree)"); a2.legend()
    save(fig, "GradientComparison.png")

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4))
    finals = []
    for run in range(10):
        h1 = spsa(loss, P0_rot, s_rot["spsa_a"], s_rot["spsa_c"], s_rot["iterations"], np.random.default_rng(100 + run))
        h2 = spsa(energy, P0_vqe, s_vqe["spsa_a"], s_vqe["spsa_c"], s_vqe["iterations"], np.random.default_rng(200 + run))
        a1.plot(h1, "o-", ms=2, c="C0", alpha=0.7)
        a2.plot(h2, "o-", ms=2, c="C0", alpha=0.7)
        finals.append((h1[-1], h2[-1]))
    a2.axhline(E0, ls="--", c="k", label="exact"); a2.legend()
    a1.set_xlabel("iteration"); a1.set_ylabel("loss $L^2$")
    a2.set_xlabel("iteration"); a2.set_ylabel("energy (Hartree)")
    save(fig, "SPSA.png")
    finals = np.array(finals)
    print("SPSA 10 runs: final L range", finals[:, 0].min().round(4), finals[:, 0].max().round(4),
          " final E range", finals[:, 1].min().round(4), finals[:, 1].max().round(4))
