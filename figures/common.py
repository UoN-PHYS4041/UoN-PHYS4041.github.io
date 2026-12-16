"""Shared helpers for the lecture-figure scripts in this folder."""
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

IMAGES = Path(__file__).resolve().parent.parent / "content" / "images"
DATA = Path(__file__).resolve().parent.parent / "notebooks" / "data"


def plot_bloch_sphere(ax):
    """Draw an empty Bloch sphere with labelled x, y, z axes on a 3D axes."""
    u, v = np.mgrid[0:np.pi:31j, 0:2 * np.pi:30j]
    ax.plot_wireframe(np.sin(u) * np.cos(v), np.sin(u) * np.sin(v), np.cos(u), color="k", alpha=0.08)
    t = np.linspace(0, 2 * np.pi, 100)
    ax.plot(np.cos(t), np.sin(t), 0, color="k", alpha=0.2)
    for vec, lab in zip(np.eye(3), ["x", "y", "z"]):
        ax.quiver(0, 0, 0, *(1.3 * vec), color="k", arrow_length_ratio=0.08)
        ax.text(*(1.45 * vec), f"${lab}$", fontsize=13)
    ax.set_xlim(-1.1, 1.1); ax.set_ylim(-1.1, 1.1); ax.set_zlim(-1.1, 1.1)
    ax.set_box_aspect([1, 1, 1], zoom=1.25)
    ax.set_axis_off()
    return ax


def save(fig, name):
    path = IMAGES / name
    fig.savefig(path, dpi=200, bbox_inches="tight")
    print("wrote", path.relative_to(IMAGES.parent.parent))
