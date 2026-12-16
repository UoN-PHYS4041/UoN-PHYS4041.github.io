# 2026–27 update: status

Working notes for the 2026–27 overhaul of the course site. This file is not part of the website (it is excluded in `myst.yml`). Last updated: 16 Dec 2026.

All work so far is on the **`dev`** branch. `main` (and the live site) still has the old Jupyter Book 1 version.

## Done (on `dev`)

- **Jupyter Book 2** (MyST): the book is at the repo root and configured by `myst.yml`. The old committed `_build/` is removed, and PDF figures are converted to SVG.
- **GitHub Actions** (`.github/workflows/deploy.yml`): builds on every push to `dev` and on pull requests (test only), and builds and deploys on push to `main`. Test builds on `dev` are passing. The Pages source has been set to "GitHub Actions" (done by the convenor).
- **uv** replaces conda: `pyproject.toml` + `uv.lock`. Students run `uv sync`; the maintainer runs `uv sync --all-groups`. See `README.md`.
- **Qiskit only** (PennyLane removed):
  - five course notebooks in `notebooks/` (Code 1–5), rendered as site pages with download buttons;
  - the MNIST notebook uses a batched parameter-shift gradient on the Aer simulator.
- **New pages:** "Running on real quantum computers" (IBM Classroom/Open Plan, Quantum Inspire) and a rewritten "Setting up Python and Qiskit" (uv and HPC).
- **Notes:**
  - all errors and typos found in the review are fixed (e.g. the parameter-shift sign, Lecture 6 encoding formulas, the Kronecker matrix);
  - Lecture 2's and Lecture 6's code sections are rewritten for Qiskit;
  - lectures are numbered in the navigation, and headings, figures and equations are numbered only within lectures.
- **Dates (2026–27):**
  - sessions on Thursdays 9:00–11:00 in Physics C30;
  - weeks 19–27 (28 Jan – 25 Mar 2027) and weeks 32–33 (29 Apr, 6 May);
  - paper deadline 4pm Thursday 13 May 2027.
- **Projects** (`content/outline/projects.md`):
  - four projects: VQE, QML classification, QNN architectures (quanvolution, with a QGAN or QCNN as extensions), and noise and error mitigation (aimed at QST students);
  - four main tasks each, one per core element (circuit design, measurement and uncertainty, optimisation and gradients, noise);
  - the main tasks are deliberately easy, and extra marks come from the further investigations;
  - real hardware is a bonus; there are no per-group assigned settings.
- **Project starter notebooks** (`notebooks/projects/`): the infrastructure is provided, while the gradient methods and project-specific pieces are left as stubs with checks. All four were tested end-to-end against reference implementations.
- **IBM Classroom account:** approved (Dec 2026).
- **Figures regenerated with Qiskit** (scripts in `figures/`, see README):
  - `BlochSphereRotations.svg` and `RotationOptimisationExample.png` (Lecture 3);
  - `GradientComparison.png` and `SPSA.png` (Lecture 5). The rotation problem now uses the squared-distance loss $L^2$, a smooth expectation value; the captions are updated.

## Outstanding

- [ ] **Hardware figures:** jobs were **submitted on 16 Dec 2026** to `ibm_fez`, while it was in maintenance. They are queued: Bell `dchhgi9kg2os73ei4iag` and VQE `dchhgi9kg2os73ei4ibg`. The details are saved in `figures/hardware_results/pending.json`.
  - Collect the results with `uv run python figures/hardware.py --retrieve`. This saves the results and redraws `BellState_IBM.svg` (Lecture 2) and `VQE.svg` (Lecture 4) for any job that has finished; it is safe to run repeatedly.
  - Then update the Lecture 4 VQE caption, which currently says the data is from a previous year, and check the Lecture 2 text against the new numbers.
- [ ] **IBM Classroom account:** check that the steps under "Option A" in `content/outline/hardwareAccess.md` match the real invitation flow.
- [ ] **Projects:** the convenor's final read-through of the simplified main tasks.
- [ ] **Publish:**
  - Merge `dev` into `main` and push, then check the Actions run and the live site.
  - After that, the old `gh-pages` branch can be deleted.
- [ ] Optional: check the R = 15 pm row of `notebooks/data/HamiltonianParameters.txt` against Peruzzo et al. (2014) SI. It is the only row whose coefficients aren't symmetric, and probably a typo. The notebooks use all 9 columns, so they are correct either way.
- [ ] Optional: test the Quantum Inspire code on the hardware page with a real account. It was written from their documentation but hasn't been run.

## Notes

- IQM Resonance is mentioned on the hardware page but not supported in the code, because its Qiskit plugin didn't install alongside Qiskit 2.x.
- Students have HPC access. Notebooks are kept laptop-sized (a few minutes each) and point to the HPC for bigger runs.
- To re-run a notebook after editing: `uv run jupyter nbconvert --to notebook --execute --inplace <notebook>`. Code 5 (MNIST) takes about 6 minutes.
- The remaining hand-drawn figures (circuit diagrams, schematics) and the dataset figures (MNIST, Fashion-MNIST, amplitude encoding) don't depend on the old code, so they don't need regenerating.
