"""Figures that use a real quantum computer: the Bell state (Lecture 2) and VQE (Lecture 4).

Usage (from the repository root):
    uv run python figures/hardware.py --fake          # test everything on a fake (noisy simulated) device
    uv run python figures/hardware.py                 # run on the least busy real IBM device
    uv run python figures/hardware.py --backend NAME  # run on a specific IBM device
    uv run python figures/hardware.py --replot        # redraw the figures from saved results only
    uv run python figures/hardware.py --submit        # submit the jobs and return immediately (e.g. during maintenance)
    uv run python figures/hardware.py --retrieve      # later: collect the submitted jobs' results and make the figures

Real runs need IBM Quantum credentials saved on this machine (QiskitRuntimeService.save_account).
Raw counts, backend names and job IDs are saved in figures/hardware_results/, so the figures can be
redrawn without using any more QPU time. Approximate QPU time: Bell ~10 s, VQE ~2 min.
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from qiskit import QuantumCircuit
from qiskit.circuit import ParameterVector
from qiskit.quantum_info import SparsePauliOp
from qiskit.primitives import StatevectorEstimator, StatevectorSampler
from qiskit.transpiler import generate_preset_pass_manager
from qiskit_ibm_runtime import SamplerV2 as Sampler

from common import DATA, save

RESULTS = Path(__file__).resolve().parent / "hardware_results"
SHOTS = 4096


def get_backend(args):
    if args.fake:
        from qiskit_ibm_runtime.fake_provider import FakeFez
        return FakeFez()
    from qiskit_ibm_runtime import QiskitRuntimeService
    service = QiskitRuntimeService()
    return service.backend(args.backend) if args.backend else service.least_busy(operational=True, simulator=False)


def submit(backend, circuits_and_values, shots=SHOTS):
    """Transpile (circuit, parameter values) pubs and submit them; returns the job without waiting."""
    pm = generate_preset_pass_manager(backend=backend, optimization_level=3, seed_transpiler=1)
    pubs = [(pm.run(qc), vals) if vals is not None else (pm.run(qc),) for qc, vals in circuits_and_values]
    sampler = Sampler(mode=backend)
    if backend.name.startswith("fake"):
        sampler.options.simulator.seed_simulator = 1
    job = sampler.run(pubs, shots=shots)
    print(f"submitted job {job.job_id()} to {backend.name}")
    return job


def counts_from_result(result):
    """Counts for each pub, as a list over its parameter sets."""
    counts = []
    for r in result:
        meas = r.data.meas
        counts.append([meas.get_counts(loc=i) for i in range(meas.shape[0])] if meas.shape else [meas.get_counts()])
    return counts


def run(backend, circuits_and_values, shots=SHOTS):
    """Submit, wait for the result, and return (job id, counts)."""
    job = submit(backend, circuits_and_values, shots)
    print("waiting...")
    return job.job_id(), counts_from_result(job.result())


def record(name, backend, job_id, **data):
    RESULTS.mkdir(exist_ok=True)
    path = RESULTS / f"{name}{'_fake' if backend.name.startswith('fake') else ''}.json"
    path.write_text(json.dumps({"backend": backend.name, "job_id": job_id, "time": time.ctime(), "shots": SHOTS, **data},
                               indent=1))
    print("saved", path.relative_to(RESULTS.parent.parent))
    return path


# ---------------- Bell state (Lecture 2) ----------------
def bell_circuit():
    qc = QuantumCircuit(2)
    qc.h(0); qc.cx(0, 1); qc.measure_all()
    return qc


def plot_bell(path):
    d = json.loads(path.read_text())
    keys = ["00", "01", "10", "11"]
    probs = np.array([d["counts"].get(k, 0) for k in keys]) / d["shots"]
    err = np.sqrt(probs * (1 - probs) / d["shots"])
    fig, ax = plt.subplots(figsize=(5.5, 3.6))
    bars = ax.bar(keys, probs, yerr=err, capsize=4, edgecolor="k")
    ax.bar_label(bars, fmt="%.3f", padding=2)
    ax.set_xlabel("measured bit string  $q_1 q_0$")
    ax.set_ylabel("probability")
    ax.set_ylim(0, 0.6)
    ax.set_title(d["backend"], fontsize=10)
    save(fig, "BellState_IBM.svg")


def bell(backend):
    job_id, counts = run(backend, [(bell_circuit(), None)])
    return record("bell", backend, job_id, counts=counts[0][0])


# ---------------- VQE (Lecture 4) ----------------
def vqe_setup(R=90):
    params = np.loadtxt(DATA / "HamiltonianParameters.txt")
    row = params[params[:, 0] == R][0, 1:]
    p = ["I", "X", "Z"]
    H = SparsePauliOp.from_list([(p[k % 3] + p[k // 3], c / 2) for k, c in enumerate(row)]).simplify()
    th = ParameterVector("θ", 8)
    qc = QuantumCircuit(2)
    qc.rx(th[0], 0); qc.rz(th[1], 0); qc.rx(th[2], 1); qc.rz(th[3], 1)
    qc.cz(0, 1)
    qc.rx(th[4], 0); qc.rz(th[5], 0); qc.rx(th[6], 1); qc.rz(th[7], 1)
    return H, qc


def simulator_trajectory(H, ansatz, iterations=25, eta=0.5, c=0.1 * np.pi, shots=8192):
    """VQE as in Code 4 (finite differences, shot noise); returns the parameters and measured energies."""
    est = StatevectorEstimator(seed=4041)
    energy = lambda P: est.run([(ansatz, H, np.atleast_2d(P))], precision=1 / np.sqrt(shots)).result()[0].data.evs
    theta = 2 * np.pi * np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8])
    shifts = np.vstack([np.zeros(8), c * np.eye(8), -c * np.eye(8)])
    thetas, energies = [], []
    for _ in range(iterations):
        E = energy(theta + shifts)
        thetas.append(theta.copy()); energies.append(E[0])
        theta = theta - eta * (E[1:9] - E[9:]) / (2 * c)
    thetas.append(theta.copy()); energies.append(energy(theta)[0])
    return np.array(thetas), np.array(energies)


def measurement_circuits(H, ansatz):
    """One circuit per group of qubit-wise commuting Pauli terms, with the basis change before measuring."""
    groups = H.group_commuting(qubit_wise=True)
    circuits = []
    for g in groups:
        qc = ansatz.copy()
        for q in range(qc.num_qubits):
            basis = {str(p[q]) for p in g.paulis} - {"I"}
            if basis == {"X"}:
                qc.h(q)
            elif basis == {"Y"}:
                qc.sdg(q); qc.h(q)
        qc.measure_all()
        circuits.append(qc)
    return groups, circuits


def energies_from_counts(groups, counts_per_group):
    """Energy and standard error for each parameter set, from the counts of each measurement group."""
    n_sets = len(counts_per_group[0])
    E, var = np.zeros(n_sets), np.zeros(n_sets)
    for g, counts_list in zip(groups, counts_per_group):
        masks = [(p.z | p.x) for p in g.paulis]
        for i, counts in enumerate(counts_list):
            bits = np.array([[int(b) for b in s[::-1]] for s in counts])
            n = np.array(list(counts.values()))
            vals = sum(c.real * (-1.0) ** bits[:, m].sum(axis=1) for c, m in zip(g.coeffs, masks))
            mean = (n * vals).sum() / n.sum()
            E[i] += mean
            var[i] += (n * (vals - mean) ** 2).sum() / n.sum() ** 2
    return E, np.sqrt(var)


def vqe(backend):
    H, ansatz = vqe_setup()
    thetas, E_sim = simulator_trajectory(H, ansatz)
    groups, circuits = measurement_circuits(H, ansatz)
    job_id, counts = run(backend, [(qc, thetas) for qc in circuits])
    return record("vqe", backend, job_id, thetas=thetas.tolist(), E_simulator=E_sim.tolist(),
                  E_exact=float(np.linalg.eigvalsh(H.to_matrix()).min()), counts=counts)


def plot_vqe(path):
    d = json.loads(path.read_text())
    H, ansatz = vqe_setup()
    groups, _ = measurement_circuits(H, ansatz)
    E_dev, dE_dev = energies_from_counts(groups, d["counts"])
    it = np.arange(len(E_dev))
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.axhline(d["E_exact"], ls="--", c="k", label="exact ground state")
    ax.plot(it, d["E_simulator"], "o", label="simulator (8192 shots)")
    ax.errorbar(it, E_dev, yerr=dE_dev, fmt="o", label=f"{d['backend']} ({d['shots']} shots)")
    ax.set_xlabel("iteration"); ax.set_ylabel("energy (Hartree)")
    ax.legend()
    save(fig, "VQE.svg")
    print(f"final energies: simulator {d['E_simulator'][-1]:.4f}, device {E_dev[-1]:.4f} ± {dE_dev[-1]:.4f}, "
          f"exact {d['E_exact']:.4f}")


PENDING = RESULTS / "pending.json"


def submit_all(backend):
    """Submit both experiments without waiting, and save what is needed to process them later."""
    H, ansatz = vqe_setup()
    thetas, E_sim = simulator_trajectory(H, ansatz)
    _, circuits = measurement_circuits(H, ansatz)
    bell_job = submit(backend, [(bell_circuit(), None)])
    vqe_job = submit(backend, [(qc, thetas) for qc in circuits])
    RESULTS.mkdir(exist_ok=True)
    PENDING.write_text(json.dumps({
        "submitted": time.ctime(), "backend": backend.name,
        "bell": {"job_id": bell_job.job_id()},
        "vqe": {"job_id": vqe_job.job_id(), "thetas": thetas.tolist(), "E_simulator": E_sim.tolist(),
                "E_exact": float(np.linalg.eigvalsh(H.to_matrix()).min())},
    }, indent=1))
    print("saved", PENDING.relative_to(RESULTS.parent.parent), "- run with --retrieve later")


def retrieve_all():
    """Check the submitted jobs; save results and redraw the figures for those that have finished."""
    from qiskit_ibm_runtime import QiskitRuntimeService
    service = QiskitRuntimeService()
    pending = json.loads(PENDING.read_text())
    backend = service.backend(pending["backend"])
    finished = []
    for name in ["bell", "vqe"]:
        info = pending[name]
        job = service.job(info["job_id"])
        status = job.status()
        status = getattr(status, "name", status)
        print(f"{name}: job {info['job_id']} on {pending['backend']} is {status}")
        if status != "DONE":
            continue
        counts = counts_from_result(job.result())
        extra = {k: v for k, v in info.items() if k != "job_id"}
        if name == "bell":
            path = record("bell", backend, info["job_id"], counts=counts[0][0])
            plot_bell(path)
        else:
            path = record("vqe", backend, info["job_id"], counts=counts, **extra)
            plot_vqe(path)
        finished.append(name)
    return finished


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fake", action="store_true", help="use a fake (simulated noisy) device")
    ap.add_argument("--backend", help="name of the IBM device to use (default: least busy)")
    ap.add_argument("--replot", action="store_true", help="only redraw figures from saved results")
    ap.add_argument("--only", choices=["bell", "vqe"], help="run only one of the experiments")
    ap.add_argument("--submit", action="store_true", help="submit the jobs and return without waiting")
    ap.add_argument("--retrieve", action="store_true", help="collect the results of previously submitted jobs")
    args = ap.parse_args()
    if args.submit:
        submit_all(get_backend(args))
        raise SystemExit
    if args.retrieve:
        retrieve_all()
        raise SystemExit
    suffix = "_fake" if args.fake else ""
    if not args.replot:
        backend = get_backend(args)
        print("using", backend.name)
        if args.only in (None, "bell"):
            bell(backend)
        if args.only in (None, "vqe"):
            vqe(backend)
    for name, plot in [("bell", plot_bell), ("vqe", plot_vqe)]:
        path = RESULTS / f"{name}{suffix}.json"
        if path.exists() and (args.only in (None, name)):
            plot(path)
