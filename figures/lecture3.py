"""Lecture 3 figures: Bloch-sphere rotations and the rotation-gate optimisation.

Run from the repository root:  uv run python figures/lecture3.py
"""
import numpy as np
import matplotlib.pyplot as plt
from qiskit import QuantumCircuit
from qiskit.circuit import Parameter, ParameterVector
from qiskit.quantum_info import SparsePauliOp
from qiskit.primitives import StatevectorEstimator

from common import plot_bloch_sphere, save

estimator = StatevectorEstimator()
XYZ = [[SparsePauliOp(p)] for p in "XYZ"]


def rotation_paths(theta0=0.3 * np.pi, phi0=0.0, angles=np.linspace(0, 1.5 * np.pi, 30)):
    theta = Parameter("θ")
    paths = {}
    for gate in ["rx", "ry", "rz"]:
        qc = QuantumCircuit(1)
        qc.ry(theta0, 0); qc.rz(phi0, 0)
        getattr(qc, gate)(theta, 0)
        paths[gate] = estimator.run([(qc, XYZ, angles[:, None])]).result()[0].data.evs
    return paths


def bloch_rotations():
    paths = rotation_paths()
    fig = plt.figure(figsize=(5, 5))
    ax = plot_bloch_sphere(fig.add_subplot(projection="3d"))
    for i, (g, p) in enumerate(paths.items()):
        ax.scatter(*p, marker=".", s=40, c=f"C{i}", label=f"$R_{g[1].upper()}$")
    ax.scatter(*paths["rx"][:, 0], s=80, c="k", label="initial state")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.02), ncol=4, columnspacing=0.8, handletextpad=0.2)
    save(fig, "BlochSphereRotations.svg")


def far_target(min_distance=1.6):
    """A reproducible random target on the Bloch sphere, far from the initial state."""
    r0 = np.array([np.sin(0.3 * np.pi), 0, np.cos(0.3 * np.pi)])
    for seed in range(1000):
        t = np.random.default_rng(seed).normal(size=3); t /= np.linalg.norm(t)
        if np.linalg.norm(t - r0) > min_distance:
            return t


def rotation_optimisation(iterations=50, c=0.1, eta=0.1):
    phi = ParameterVector("φ", 3)
    qc = QuantumCircuit(1)
    qc.ry(0.3 * np.pi, 0); qc.rz(0.0, 0)
    qc.rz(phi[2], 0); qc.ry(phi[1], 0); qc.rz(phi[0], 0)
    target = far_target()
    bloch = lambda P: estimator.run([(qc, XYZ, np.atleast_2d(P))]).result()[0].data.evs.T
    shifts = np.vstack([np.zeros(3), c * np.eye(3), -c * np.eye(3)])
    P, r_hist, L_hist = np.zeros(3), [], []
    for _ in range(iterations + 1):
        r = bloch(P + shifts)
        L = np.linalg.norm(r - target, axis=1)
        r_hist.append(r[0]); L_hist.append(L[0])
        P = P - eta * (L[1:4] - L[4:7]) / (2 * c)
    r_hist = np.array(r_hist)

    fig = plt.figure(figsize=(10, 4))
    ax1 = fig.add_subplot(1, 2, 1)
    ax1.plot(L_hist)
    ax1.set_xlabel("iteration"); ax1.set_ylabel("loss $L$")
    ax2 = plot_bloch_sphere(fig.add_subplot(1, 2, 2, projection="3d"))
    ax2.scatter(*r_hist.T, marker=".", c="C0")
    ax2.scatter(*r_hist[0], marker="s", s=70, c="C1", label="initial vector")
    ax2.scatter(*target, s=70, c="C2", label="target vector")
    ax2.legend(loc="lower center", bbox_to_anchor=(0.5, -0.08), ncol=2)
    save(fig, "RotationOptimisationExample.png")
    return L_hist


if __name__ == "__main__":
    bloch_rotations()
    L = rotation_optimisation()
    print("rotation optimisation: L from", round(L[0], 3), "to", round(L[-1], 6))
