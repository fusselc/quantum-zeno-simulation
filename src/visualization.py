"""Plotting utilities for Quantum Zeno experiments."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from .analysis import exact_zeno_probability, wilson_interval

# Distinguishable with common colour-vision deficiencies.
MEASUREMENT_COLOR = "#257de0"
RESET_COLOR = "#f47230"


def _prepare_path(save_path: str) -> Path:
    path = Path(save_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _error_bars(probabilities: list[float], shots: int) -> np.ndarray:
    """Return 95% Wilson intervals as the distances below and above each point."""
    observed = np.asarray(probabilities, dtype=float)
    intervals = np.array([wilson_interval(p, shots) for p in observed])
    return np.array([observed - intervals[:, 0], intervals[:, 1] - observed])


def plot_zeno_sweep(
    measurement_counts: list[int],
    probabilities: list[float],
    save_path: str = "zeno_sweep.png",
    reset_probabilities: list[float] | None = None,
    shots: int | None = None,
    n_steps: int | None = None,
    rotation_angle: float = np.pi,
) -> None:
    """Plot transition probability P(|1>) vs intermediate measurement count.

    Args:
        measurement_counts: Intermediate measurement count of each point.
        probabilities: Simulated P(|1>) for measurement only.
        save_path: Where to write the figure.
        reset_probabilities: Adds the measure-and-reset comparison series.
        shots: Shots behind each point. Adds 95% shot-noise error bars.
        n_steps: Rotation steps in each circuit. Adds the exact curves.
        rotation_angle: Total rotation used for the exact curves.

    With both ``shots`` and ``n_steps``, a lower panel shows simulated minus
    exact for measurement only, where the error bars are large enough to read.
    """
    path = _prepare_path(save_path)
    show_difference = shots is not None and n_steps is not None
    if show_difference:
        fig, (ax, ax_diff) = plt.subplots(
            2, 1, figsize=(8, 6.5), sharex=True, gridspec_kw={"height_ratios": [2.4, 1]}
        )
    else:
        fig, ax = plt.subplots(figsize=(8, 5))

    series = [("Measurement only", probabilities, "o", MEASUREMENT_COLOR, False)]
    if reset_probabilities is not None:
        series.append(
            ("Measurement + reset (comparison)", reset_probabilities, "s", RESET_COLOR, True)
        )
    legend_handles = []
    for label, values, marker, color, reset in series:
        if n_steps is not None:
            curve_counts = range(min(measurement_counts), max(measurement_counts) + 1)
            exact = [exact_zeno_probability(n_steps, m, rotation_angle, reset) for m in curve_counts]
            legend_handles += ax.plot(
                curve_counts, exact, "-", color=color, linewidth=1.5, label=f"{label}, exact"
            )
        points = ax.errorbar(
            measurement_counts,
            values,
            yerr=None if shots is None else _error_bars(values, shots),
            fmt=marker if n_steps is not None else f"{marker}-",
            color=color,
            markersize=6,
            markeredgecolor="white",
            markeredgewidth=0.8,
            capsize=2.5,
            label=label if n_steps is None else f"{label}, simulated",
        )
        legend_handles.append(points)
    ax.set_ylabel("P(|1⟩)")
    ax.set_title("Quantum Zeno Effect")
    ax.set_ylim(-0.05, 1.1)
    ax.legend(handles=legend_handles)
    ax.grid(True, alpha=0.3)

    if show_difference:
        exact_at_points = [
            exact_zeno_probability(n_steps, m, rotation_angle) for m in measurement_counts
        ]
        ax_diff.axhline(0, color=MEASUREMENT_COLOR, linewidth=1.5)
        ax_diff.errorbar(
            measurement_counts,
            np.asarray(probabilities) - exact_at_points,
            yerr=_error_bars(probabilities, shots),
            fmt="o",
            color=MEASUREMENT_COLOR,
            markersize=6,
            markeredgecolor="white",
            markeredgewidth=0.8,
            capsize=2.5,
        )
        ax_diff.set_ylabel("Simulated − exact")
        ax_diff.set_title(
            f"Measurement only, enlarged: error bars are 95% intervals from {shots} shots",
            fontsize=10,
        )
        ax_diff.grid(True, alpha=0.3)
        ax_diff.set_xlabel("Number of intermediate measurements")
    else:
        ax.set_xlabel("Number of intermediate measurements")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_rabi_vs_zeno(
    rabi_angles: list[float],
    rabi_probs: list[float],
    zeno_measurements: list[int],
    zeno_probs: list[float],
    save_path: str = "rabi_vs_zeno.png",
) -> None:
    """Create a side-by-side plot of free Rabi oscillation and Zeno suppression."""
    path = _prepare_path(save_path)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    ax1.plot(rabi_angles, rabi_probs, "-", linewidth=2)
    ax1.set_xlabel("Rotation Angle (rad)")
    ax1.set_ylabel("P(|1⟩)")
    ax1.set_title("Free Rabi Oscillation")
    ax1.grid(True, alpha=0.3)

    ax2.plot(zeno_measurements, zeno_probs, "o-", linewidth=2)
    ax2.set_xlabel("Number of Measurements")
    ax2.set_ylabel("P(|1⟩)")
    ax2.set_title("Zeno Suppression for π Rotation")
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close(fig)


def plot_measurement_placement(
    data: dict[str, list[float] | list[str]],
    save_path: str = "measurement_placement.png",
) -> None:
    """Plot the measurement-placement comparison."""
    path = _prepare_path(save_path)
    labels = data["labels"]
    probabilities = data["probabilities"]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(labels, probabilities)
    ax.set_xlabel("Measurement Strategy")
    ax.set_ylabel("P(|1⟩)")
    ax.set_title("Measurement Placement Without Reset")
    ax.set_ylim(0, 1.05)
    ax.grid(True, axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close(fig)


# Old name, kept so existing imports work.
plot_anti_zeno = plot_measurement_placement


def plot_noisy_comparison(
    measurement_counts: list[int],
    ideal: list[float],
    noisy: list[float],
    save_path: str = "noisy_comparison.png",
) -> None:
    """Plot ideal vs noisy Zeno transition probabilities."""
    path = _prepare_path(save_path)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(measurement_counts, ideal, "o-", label="Ideal")
    ax.plot(measurement_counts, noisy, "s--", label="Noisy (T1/T2)")
    ax.set_xlabel("Number of Measurements")
    ax.set_ylabel("P(|1⟩)")
    ax.set_title("Zeno Effect: Ideal vs Decoherence")
    ax.set_ylim(-0.05, 1.1)
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close(fig)
