import numpy as np
import pytest

from src.zeno_circuit import build_zeno_circuit, run_zeno, zeno_sweep


def _final_segment_steps(n_steps: int, n_measurements: int) -> int:
    """Return k, the number of Ry steps in the last coherent segment."""
    if n_measurements == 0:
        return n_steps
    return n_steps // (n_measurements + 1)


def _ideal_reset_probability(n_steps: int, n_measurements: int, rotation_angle: float) -> float:
    """Ideal P(|1>) for the documented reset protocol: sin^2(k θ / (2N))."""
    k = _final_segment_steps(n_steps, n_measurements)
    return float(np.sin(k * rotation_angle / (2 * n_steps)) ** 2)


def _shot_tolerance(probability: float, shots: int, n_sigma: float = 6.0) -> float:
    std = np.sqrt(max(probability * (1.0 - probability), 1e-12) / shots)
    return n_sigma * std + 1.0 / shots


def test_circuit_has_one_qubit():
    qc = build_zeno_circuit(10, 0)
    assert qc.num_qubits == 1


def test_free_evolution_reaches_one():
    p = run_zeno(100, 0, rotation_angle=np.pi, shots=2048)
    assert p > 0.9


def test_many_measurements_suppresses():
    p = run_zeno(100, 30, rotation_angle=np.pi, shots=2048)
    assert p < 0.3


def test_zeno_monotonic_suppression():
    p_few = run_zeno(100, 2, shots=4096)
    p_many = run_zeno(100, 20, shots=4096)
    assert p_many < p_few


def test_zero_angle_stays_zero():
    p = run_zeno(100, 5, rotation_angle=0.0, shots=1024)
    assert p < 0.05


def test_circuit_structure_with_measurements():
    qc = build_zeno_circuit(10, 3)
    ops = [inst.operation.name for inst in qc.data]
    assert "measure" in ops
    assert "ry" in ops
    assert "reset" in ops


def test_invalid_measurement_count_raises():
    with pytest.raises(ValueError):
        build_zeno_circuit(10, 10)


@pytest.mark.parametrize(
    ("n_steps", "n_measurements"),
    [(100, 0), (100, 1), (100, 3), (100, 7), (100, 30), (10, 3), (9, 2)],
)
def test_final_segment_length_matches_circuit(n_steps, n_measurements):
    qc = build_zeno_circuit(n_steps, n_measurements)
    ops = [inst.operation.name for inst in qc.data]
    last_reset = max((i for i, name in enumerate(ops) if name == "reset"), default=-1)
    circuit_k = sum(1 for name in ops[last_reset + 1 :] if name == "ry")
    assert circuit_k == _final_segment_steps(n_steps, n_measurements)


@pytest.mark.parametrize(
    ("n_steps", "n_measurements", "rotation_angle"),
    [
        (100, 0, np.pi),
        (100, 1, np.pi),
        (100, 3, np.pi),
        (100, 7, np.pi),
        (100, 30, np.pi),
        (10, 3, np.pi),
        (9, 2, np.pi / 2),
        (100, 5, 0.0),
    ],
)
def test_reset_model_matches_analytic_formula(n_steps, n_measurements, rotation_angle):
    shots = 8192
    simulated = run_zeno(
        n_steps,
        n_measurements,
        rotation_angle=rotation_angle,
        shots=shots,
    )
    ideal = _ideal_reset_probability(n_steps, n_measurements, rotation_angle)
    assert simulated == pytest.approx(ideal, abs=_shot_tolerance(ideal, shots))


def test_sweep_includes_requested_odd_endpoint():
    counts, probabilities = zeno_sweep(n_steps=8, max_measurements=3, shots=32)
    assert counts == [0, 2, 3]
    assert len(probabilities) == len(counts)


def test_sweep_rejects_invalid_endpoint():
    with pytest.raises(ValueError, match="less than n_steps"):
        zeno_sweep(n_steps=5, max_measurements=5, shots=32)
