"""Boundary and fail-fast coverage for the public simulation runners."""

import numpy as np
import pytest

from src import anti_zeno, decoherence, rabi_oscillation, zeno_circuit


@pytest.fixture(params=[
    (zeno_circuit, "run_zeno", "build_zeno_circuit", {"n_measurements": 0}),
    (rabi_oscillation, "run_rabi", "build_rabi_circuit", {}),
    (anti_zeno, "run_anti_zeno", "build_anti_zeno_circuit", {"measurement_positions": []}),
    (decoherence, "run_zeno_with_noise", "build_zeno_circuit", {"n_measurements": 0}),
], ids=["zeno", "rabi", "anti_zeno", "noisy_zeno"])
def runner(request):
    return request.param


@pytest.mark.parametrize("shots", [
    0, -1, False, True, 1.0, 1.5, "1", None,
    float("nan"), float("inf"), np.int64(0), np.int64(-1), np.bool_(True),
])
def test_invalid_shots_fail_before_circuit_or_simulator(runner, monkeypatch, shots):
    module, name, builder, kwargs = runner

    def unexpected_work(*args, **kwargs):
        pytest.fail("Invalid shots must be rejected before simulation setup")

    monkeypatch.setattr(module, builder, unexpected_work)
    monkeypatch.setattr(module, "AerSimulator", unexpected_work)
    if module is decoherence:
        monkeypatch.setattr(module, "create_noise_model", unexpected_work)

    with pytest.raises(ValueError, match="^shots must be a positive integer$"):
        getattr(module, name)(n_steps=1, shots=shots, **kwargs)


@pytest.mark.parametrize("shots", [1, np.int32(1), np.int64(1)])
def test_minimum_positive_shots_runs_with_python_and_numpy_integers(runner, shots):
    module, name, _, kwargs = runner
    # A single pi rotation has a deterministic ideal result even with one shot.
    result = getattr(module, name)(n_steps=1, shots=shots, **kwargs)
    if module is decoherence:
        assert set(result) == {"ideal", "noisy"}
        assert result["ideal"] == 1.0
        assert result["noisy"] in (0.0, 1.0)
    else:
        assert result == 1.0
