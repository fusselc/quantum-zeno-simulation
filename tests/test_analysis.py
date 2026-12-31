import numpy as np
import pytest

from src.analysis import exact_zeno_probability, wilson_interval
from src.zeno_circuit import build_zeno_circuit, zeno_sweep


def _density_matrix_probability(n_steps, n_measurements, rotation_angle, reset):
    """Follow the circuit gate by gate, independently of the closed form."""
    rho = np.diag([1.0, 0.0])
    operations = build_zeno_circuit(n_steps, n_measurements, rotation_angle, reset).data
    for instruction in operations:
        name = instruction.operation.name
        if name == "ry":
            half = instruction.operation.params[0] / 2
            gate = np.array([[np.cos(half), -np.sin(half)], [np.sin(half), np.cos(half)]])
            rho = gate @ rho @ gate.T
        elif name == "measure":
            rho = np.diag(np.diag(rho))
        elif name == "reset":
            rho = np.diag([np.trace(rho), 0.0])
    return rho[1, 1]


@pytest.mark.parametrize("reset", [False, True])
@pytest.mark.parametrize(("n_steps", "rotation_angle"), [(100, np.pi), (9, np.pi / 2), (10, 0.0)])
def test_exact_probability_matches_density_matrix(n_steps, rotation_angle, reset):
    for n_measurements in range(min(n_steps, 51)):
        exact = exact_zeno_probability(n_steps, n_measurements, rotation_angle, reset)
        expected = _density_matrix_probability(n_steps, n_measurements, rotation_angle, reset)
        assert exact == pytest.approx(expected, abs=1e-12)


@pytest.mark.parametrize(("n_steps", "n_measurements"), [(0, 0), (10, -1), (10, 10)])
def test_exact_probability_rejects_invalid_input(n_steps, n_measurements):
    with pytest.raises(ValueError):
        exact_zeno_probability(n_steps, n_measurements)


def test_wilson_interval_solves_its_defining_equation():
    """Each end is a true probability exactly z standard errors from the observed one."""
    observed, shots, z = 0.18, 4096, 1.96
    for end in wilson_interval(observed, shots, z):
        assert abs(observed - end) == pytest.approx(z * np.sqrt(end * (1 - end) / shots))


def test_wilson_interval_keeps_width_at_zero_and_one():
    low, high = wilson_interval(0.0, 4096)
    assert low == 0.0
    assert high == pytest.approx(1.96**2 / (4096 + 1.96**2))
    assert wilson_interval(1.0, 4096) == pytest.approx((1 - high, 1.0))


@pytest.mark.parametrize(("probability", "shots"), [(-0.1, 10), (1.1, 10), (0.5, 0)])
def test_wilson_interval_rejects_invalid_input(probability, shots):
    with pytest.raises(ValueError):
        wilson_interval(probability, shots)


@pytest.mark.parametrize("reset", [False, True])
def test_sweep_agrees_with_exact_values_within_shot_noise(reset):
    """About 95% of the points should have an interval that contains the exact value."""
    shots = 4096
    counts, probabilities = zeno_sweep(n_steps=100, max_measurements=50, shots=shots, reset=reset)
    inside = 0
    for n_measurements, probability in zip(counts, probabilities):
        low, high = wilson_interval(probability, shots)
        inside += low <= exact_zeno_probability(100, n_measurements, reset=reset) <= high
    # With 26 independent points, fewer than 21 has a probability of about 0.2%.
    assert inside >= 21
