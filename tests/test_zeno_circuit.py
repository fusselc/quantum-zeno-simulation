import numpy as np
import pytest

from src import zeno_circuit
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


def _ideal_measurement_only_probability(
    n_steps: int, n_measurements: int, rotation_angle: float
) -> float:
    """Ideal P(|1>) when measured shots are left alone: (1 - prod_j cos φ_j) / 2.

    φ_j is the rotation in segment j. Each measurement keeps only the Z component
    of the Bloch vector, so a segment multiplies <Z> by cos φ_j. Segment lengths
    differ by one step when n_measurements + 1 does not divide n_steps.
    """
    segments = [len(part) for part in np.array_split(np.arange(n_steps), n_measurements + 1)]
    return float((1 - np.prod(np.cos(np.array(segments) * rotation_angle / n_steps))) / 2)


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
    ops = [inst.operation.name for inst in build_zeno_circuit(10, 3).data]
    assert ops.count("ry") == 10
    assert ops.count("measure") == 4
    assert "reset" not in ops


def test_reset_comparison_adds_one_reset_per_measurement():
    ops = [inst.operation.name for inst in build_zeno_circuit(10, 3, reset=True).data]
    assert ops.count("measure") == 4
    assert ops.count("reset") == 3


def test_invalid_measurement_count_raises():
    with pytest.raises(ValueError):
        build_zeno_circuit(10, 10)


@pytest.mark.parametrize(
    ("n_steps", "n_measurements"),
    [(100, 0), (100, 1), (100, 3), (100, 7), (100, 30), (10, 3), (9, 2)],
)
def test_final_segment_length_matches_circuit(n_steps, n_measurements):
    qc = build_zeno_circuit(n_steps, n_measurements, reset=True)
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
        reset=True,
    )
    ideal = _ideal_reset_probability(n_steps, n_measurements, rotation_angle)
    assert simulated == pytest.approx(ideal, abs=_shot_tolerance(ideal, shots))


@pytest.mark.parametrize(
    ("n_steps", "n_measurements", "rotation_angle"),
    [
        (100, 0, np.pi),
        (100, 2, np.pi),
        (100, 10, np.pi),
        (100, 20, np.pi),
        (100, 50, np.pi),
        (10, 3, np.pi),
        (9, 2, np.pi / 2),
        (100, 5, 0.0),
    ],
)
def test_measurement_only_matches_analytic_formula(n_steps, n_measurements, rotation_angle):
    shots = 8192
    simulated = run_zeno(n_steps, n_measurements, rotation_angle=rotation_angle, shots=shots)
    ideal = _ideal_measurement_only_probability(n_steps, n_measurements, rotation_angle)
    assert simulated == pytest.approx(ideal, abs=_shot_tolerance(ideal, shots))


@pytest.mark.parametrize("n_segments", [1, 2, 4, 8, 16, 32, 64])
def test_equal_segments_match_itano_formula(n_segments):
    """(1 - cos^n(π/n)) / 2, where n counts the final measurement too."""
    shots = 8192
    simulated = run_zeno(64, n_segments - 1, shots=shots)
    ideal = (1 - np.cos(np.pi / n_segments) ** n_segments) / 2
    assert simulated == pytest.approx(ideal, abs=_shot_tolerance(ideal, shots))


def test_reset_overstates_suppression():
    counts, measured = zeno_sweep(max_measurements=10, shots=4096)
    reset_counts, with_reset = zeno_sweep(max_measurements=10, shots=4096, reset=True)
    assert counts == reset_counts
    assert all(r < m for r, m in zip(with_reset[1:], measured[1:]))


def test_sweep_includes_requested_odd_endpoint():
    counts, probabilities = zeno_sweep(n_steps=8, max_measurements=3, shots=32)
    assert counts == [0, 2, 3]
    assert len(probabilities) == len(counts)


def test_sweep_rejects_invalid_endpoint():
    with pytest.raises(ValueError, match="less than n_steps"):
        zeno_sweep(n_steps=5, max_measurements=5, shots=32)


def test_sweep_points_use_separate_reproducible_seeds(monkeypatch):
    seeds = []

    def fake_run(*args, seed_simulator, **kwargs):
        seeds.append(seed_simulator)
        return 0.0

    monkeypatch.setattr(zeno_circuit, "run_zeno", fake_run)
    zeno_sweep(max_measurements=50)
    zeno_sweep(max_measurements=50, reset=True)
    assert len(set(seeds)) == len(seeds)

    first = list(seeds)
    zeno_sweep(max_measurements=50)
    assert seeds[len(first) :] == first[: len(first) // 2]


def test_sweep_without_seed_leaves_every_point_unseeded(monkeypatch):
    seeds = []
    monkeypatch.setattr(
        zeno_circuit, "run_zeno", lambda *a, seed_simulator, **k: seeds.append(seed_simulator)
    )
    zeno_sweep(max_measurements=4, seed_simulator=None)
    assert seeds == [None, None, None]
