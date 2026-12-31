"""Quantum Zeno Effect circuit builder.

The Quantum Zeno Effect (QZE) is the inhibition of quantum evolution by
frequent observation. In this educational model, a single qubit is rotated
from |0> toward |1> using small Ry rotations, interrupted by projective
measurements. A measurement leaves the qubit in the state it reads: a shot
that reads 1 stays in |1> and keeps evolving from there. Every shot is
retained, and the reported probability comes from the final classical bit.

With ``reset=True`` each intermediate measurement is followed by a reset to
|0>. That is a different process, kept only for comparison: it erases every
transition that already happened, so the result depends on the last segment
alone and overstates the suppression caused by measurement.
"""
from __future__ import annotations

import numpy as np
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator


def _validate_inputs(n_steps: int, n_measurements: int, shots: int | None = None) -> None:
    """Validate shared experiment inputs."""
    if n_steps <= 0:
        raise ValueError("n_steps must be positive")
    if n_measurements < 0:
        raise ValueError("n_measurements must be non-negative")
    if n_measurements >= n_steps:
        raise ValueError("n_measurements must be less than n_steps")
    if shots is not None and shots <= 0:
        raise ValueError("shots must be positive")


def build_zeno_circuit(
    n_steps: int,
    n_measurements: int,
    rotation_angle: float = np.pi,
    reset: bool = False,
) -> QuantumCircuit:
    """Build a single-qubit Zeno-effect circuit.

    Args:
        n_steps: Total number of small rotation steps.
        n_measurements: Number of intermediate measurements. Zero means free
            evolution with only the final measurement.
        rotation_angle: Total intended rotation angle. ``pi`` maps |0> to |1>
            under free Ry evolution.
        reset: Reset the qubit to |0> after each intermediate measurement.
            Off by default; see the module docstring.

    Returns:
        A Qiskit ``QuantumCircuit`` with one qubit and one classical bit.
    """
    _validate_inputs(n_steps, n_measurements)
    angle_per_step = rotation_angle / n_steps
    qc = QuantumCircuit(1, 1, name=f"zeno_m{n_measurements}")

    if n_measurements == 0:
        for _ in range(n_steps):
            qc.ry(angle_per_step, 0)
    else:
        # Split n_steps into n_measurements + 1 near-equal coherent segments.
        segment_count = n_measurements + 1
        base_steps = n_steps // segment_count
        remainder = n_steps % segment_count

        for segment in range(segment_count):
            segment_steps = base_steps + (1 if segment < remainder else 0)
            for _ in range(segment_steps):
                qc.ry(angle_per_step, 0)
            if segment < n_measurements:
                qc.barrier()
                qc.measure(0, 0)
                if reset:
                    qc.reset(0)

    qc.barrier()
    qc.measure(0, 0)
    return qc


def run_zeno(
    n_steps: int,
    n_measurements: int,
    rotation_angle: float = np.pi,
    shots: int = 4096,
    seed_simulator: int | None = 12345,
    reset: bool = False,
) -> float:
    """Execute the Zeno experiment and return the transition probability P(|1>)."""
    _validate_inputs(n_steps, n_measurements, shots)
    circuit = build_zeno_circuit(n_steps, n_measurements, rotation_angle, reset)
    simulator = AerSimulator(seed_simulator=seed_simulator)
    result = simulator.run(circuit, shots=shots).result()
    counts = result.get_counts()
    return counts.get("1", 0) / shots


def _point_seed(seed_simulator: int | None, n_measurements: int, reset: bool) -> int | None:
    """Derive a separate, reproducible simulator seed for one point of a sweep."""
    if seed_simulator is None:
        return None
    entropy = [seed_simulator, n_measurements, int(reset)]
    return int(np.random.SeedSequence(entropy).generate_state(1)[0] >> 1)


def zeno_sweep(
    n_steps: int = 100,
    max_measurements: int = 50,
    rotation_angle: float = np.pi,
    shots: int = 4096,
    reset: bool = False,
    seed_simulator: int | None = 12345,
) -> tuple[list[int], list[float]]:
    """Sweep intermediate-measurement count and return P(|1>) values.

    Each point gets its own seed derived from ``seed_simulator``. Reusing one
    seed would feed every circuit the same random numbers, so neighbouring
    points would drift above or below the exact curve together.
    """
    _validate_inputs(n_steps, max_measurements, shots)
    measurement_counts = list(range(0, max_measurements + 1, 2))
    if measurement_counts[-1] != max_measurements:
        measurement_counts.append(max_measurements)
    probabilities = [
        run_zeno(
            n_steps,
            n_meas,
            rotation_angle=rotation_angle,
            shots=shots,
            seed_simulator=_point_seed(seed_simulator, n_meas, reset),
            reset=reset,
        )
        for n_meas in measurement_counts
    ]
    return measurement_counts, probabilities
