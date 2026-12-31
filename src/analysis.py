"""Exact probabilities and shot-noise intervals for the Zeno sweep."""
from __future__ import annotations

import numpy as np


def exact_zeno_probability(
    n_steps: int,
    n_measurements: int,
    rotation_angle: float = np.pi,
    reset: bool = False,
) -> float:
    """Return the exact P(|1>) for the circuit built by ``build_zeno_circuit``.

    Rotating by phi and then measuring multiplies <Z> by cos(phi), so
    P(|1>) = (1 - prod_j cos(phi_j)) / 2 over the n_measurements + 1 segments.
    The product is exact even when the segments differ by one step. A reset
    erases every segment but the last.
    """
    if n_steps <= 0:
        raise ValueError("n_steps must be positive")
    if not 0 <= n_measurements < n_steps:
        raise ValueError("n_measurements must be non-negative and less than n_steps")
    base, extra = divmod(n_steps, n_measurements + 1)
    segment_steps = np.array([base + (i < extra) for i in range(n_measurements + 1)])
    if reset:
        segment_steps = segment_steps[-1:]
    return float((1 - np.prod(np.cos(segment_steps * rotation_angle / n_steps))) / 2)


def wilson_interval(probability: float, shots: int, z: float = 1.96) -> tuple[float, float]:
    """Return the Wilson score interval for an observed fraction of ``shots``.

    The default ``z`` gives a 95% interval. Unlike the usual
    sqrt(p(1 - p) / shots), it keeps a sensible width when the observed
    fraction is 0 or 1. It covers shot noise only.
    """
    if shots <= 0:
        raise ValueError("shots must be positive")
    if not 0 <= probability <= 1:
        raise ValueError("probability must be between 0 and 1")
    scale = 1 + z**2 / shots
    center = (probability + z**2 / (2 * shots)) / scale
    half_width = (
        z * np.sqrt(probability * (1 - probability) / shots + z**2 / (4 * shots**2)) / scale
    )
    # The interval always contains the observed fraction; min/max only absorb rounding.
    return (
        float(max(0.0, min(probability, center - half_width))),
        float(min(1.0, max(probability, center + half_width))),
    )
