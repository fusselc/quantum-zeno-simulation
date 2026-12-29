import numpy as np
import pytest

from src.anti_zeno import anti_zeno_sweep, build_anti_zeno_circuit, run_anti_zeno
from src.rabi_oscillation import run_rabi


def _ideal_anti_zeno_probability(
    n_steps: int,
    measurement_positions: list[int],
    rotation_angle: float = np.pi,
) -> float:
    """Ideal P(|1>) for Ry evolution with projective Z measurements and no reset.

    After each computational-basis measurement the state is a classical mixture of
    |0> and |1>. A later Ry(α) therefore maps those populations with sin^2(α/2)
    and cos^2(α/2). With no measurements this reduces to free Rabi evolution.
    """
    angle_per_step = rotation_angle / n_steps
    measurement_set = set(measurement_positions)
    p0, p1 = 1.0, 0.0
    pending_steps = 0

    def evolve(steps: int, prob0: float, prob1: float) -> tuple[float, float]:
        if steps == 0:
            return prob0, prob1
        alpha = steps * angle_per_step
        stay0 = np.cos(alpha / 2) ** 2
        flip = np.sin(alpha / 2) ** 2
        return prob0 * stay0 + prob1 * flip, prob0 * flip + prob1 * stay0

    for step in range(n_steps):
        pending_steps += 1
        if step in measurement_set:
            p0, p1 = evolve(pending_steps, p0, p1)
            pending_steps = 0

    _, p1 = evolve(pending_steps, p0, p1)
    return float(p1)


def _shot_tolerance(probability: float, shots: int, n_sigma: float = 6.0) -> float:
    std = np.sqrt(max(probability * (1.0 - probability), 1e-12) / shots)
    return n_sigma * std + 1.0 / shots


def test_anti_zeno_circuit_contains_measurement():
    qc = build_anti_zeno_circuit(20, [10])
    ops = [inst.operation.name for inst in qc.data]
    assert "measure" in ops
    assert "reset" not in ops


def test_unmeasured_anti_zeno_matches_rabi():
    shots = 8192
    anti = run_anti_zeno(n_steps=100, measurement_positions=[], shots=shots)
    rabi = run_rabi(100, np.pi, shots=shots)
    assert anti == pytest.approx(rabi, abs=1e-12)
    assert anti == pytest.approx(1.0, abs=_shot_tolerance(1.0, shots))


@pytest.mark.parametrize("position", [0, 24, 49, 50, 74, 99])
def test_single_measurement_matches_projective_formula(position):
    shots = 8192
    simulated = run_anti_zeno(n_steps=100, measurement_positions=[position], shots=shots)
    ideal = _ideal_anti_zeno_probability(100, [position])
    assert simulated == pytest.approx(ideal, abs=_shot_tolerance(ideal, shots))


def test_two_measurements_match_projective_formula():
    shots = 8192
    positions = [25, 50]
    simulated = run_anti_zeno(n_steps=100, measurement_positions=positions, shots=shots)
    ideal = _ideal_anti_zeno_probability(100, positions)
    assert simulated == pytest.approx(ideal, abs=_shot_tolerance(ideal, shots))


def test_midpoint_measurement_differs_from_reset_suppression():
    shots = 4096
    anti = run_anti_zeno(n_steps=100, measurement_positions=[50], shots=shots)
    # Midpoint projection without reset leaves about half the shots in |1>.
    assert anti == pytest.approx(0.5, abs=_shot_tolerance(0.5, shots))
    assert anti > 0.3


def test_anti_zeno_sweep_matches_analytic_values():
    shots = 2048
    data = anti_zeno_sweep(n_steps=40, shots=shots)
    assert data["labels"] == ["none", "early", "midpoint", "late", "quarter+mid"]
    assert len(data["probabilities"]) == len(data["labels"])

    strategies = {
        "none": [],
        "early": [10],
        "midpoint": [20],
        "late": [30],
        "quarter+mid": [10, 20],
    }
    for label, probability in zip(data["labels"], data["probabilities"]):
        ideal = _ideal_anti_zeno_probability(40, strategies[label])
        assert probability == pytest.approx(ideal, abs=_shot_tolerance(ideal, shots))


def test_anti_zeno_rejects_invalid_positions():
    with pytest.raises(ValueError, match="out of range"):
        build_anti_zeno_circuit(10, [10])
    with pytest.raises(ValueError, match="shots must be positive"):
        run_anti_zeno(n_steps=10, measurement_positions=[5], shots=0)
