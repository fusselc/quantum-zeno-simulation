import numpy as np
import pytest

from src.rabi_oscillation import build_rabi_circuit, run_rabi, rabi_sweep


def _ideal_rabi_probability(total_angle: float) -> float:
    """Free Ry evolution from |0>: P(|1>) = sin^2(θ/2)."""
    return float(np.sin(total_angle / 2) ** 2)


def _shot_tolerance(probability: float, shots: int, n_sigma: float = 6.0) -> float:
    std = np.sqrt(max(probability * (1.0 - probability), 1e-12) / shots)
    return n_sigma * std + 1.0 / shots


def test_rabi_circuit_structure():
    qc = build_rabi_circuit(10, np.pi)
    ops = [inst.operation.name for inst in qc.data]
    assert ops.count("ry") == 10
    assert ops.count("measure") == 1


def test_pi_rotation_reaches_one():
    p = run_rabi(100, np.pi, shots=2048)
    assert p > 0.9


def test_zero_rotation_stays_zero():
    p = run_rabi(100, 0.0, shots=1024)
    assert p < 0.05


@pytest.mark.parametrize("total_angle", [0.0, np.pi / 2, np.pi, 3 * np.pi / 2, 2 * np.pi])
def test_rabi_matches_analytic_formula(total_angle):
    shots = 8192
    simulated = run_rabi(100, total_angle, shots=shots)
    ideal = _ideal_rabi_probability(total_angle)
    assert simulated == pytest.approx(ideal, abs=_shot_tolerance(ideal, shots))


def test_rabi_sweep_matches_analytic_curve():
    shots = 2048
    angles, probs = rabi_sweep(n_steps=20, n_angles=5, shots=shots)
    assert len(angles) == 6
    assert len(probs) == 6
    for angle, probability in zip(angles, probs):
        ideal = _ideal_rabi_probability(angle)
        assert probability == pytest.approx(ideal, abs=_shot_tolerance(ideal, shots))


def test_rabi_rejects_invalid_inputs():
    with pytest.raises(ValueError, match="n_steps must be positive"):
        build_rabi_circuit(0, np.pi)
    with pytest.raises(ValueError, match="shots must be positive"):
        run_rabi(10, np.pi, shots=0)
    with pytest.raises(ValueError, match="n_angles must be positive"):
        rabi_sweep(n_angles=0)
