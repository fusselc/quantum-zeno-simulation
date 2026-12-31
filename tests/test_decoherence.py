import pytest

from src.decoherence import create_noise_model, noisy_vs_ideal_sweep, run_noisy_zeno
from src.zeno_circuit import run_zeno


def test_noise_model_has_quantum_errors():
    noise_model = create_noise_model()
    assert not noise_model.is_ideal()
    assert set(noise_model.noise_instructions) == {"ry", "reset"}


def test_default_noise_keeps_free_pi_rotation_high():
    shots = 4096
    ideal = run_zeno(100, 0, shots=shots)
    noisy = run_noisy_zeno(100, 0, shots=shots)
    assert ideal > 0.95
    assert noisy > 0.85
    # Default T1/T2 relaxation lowers the free-evolution |1> population.
    assert noisy < ideal


def test_noisy_zeno_still_suppresses_with_many_measurements():
    shots = 4096
    free = run_noisy_zeno(100, 0, shots=shots)
    suppressed = run_noisy_zeno(100, 30, shots=shots)
    assert suppressed < 0.15
    assert suppressed < free


def test_noisy_zeno_keeps_transitions_unless_reset():
    shots = 4096
    measured = run_noisy_zeno(100, 10, shots=shots)
    with_reset = run_noisy_zeno(100, 10, shots=shots, reset=True)
    assert measured > 0.1
    assert with_reset < 0.05


def test_strong_relaxation_changes_free_evolution():
    shots = 2048
    ideal = run_zeno(40, 0, shots=shots)
    noisy = run_noisy_zeno(40, 0, shots=shots, t1=1e-9, t2=1e-9, gate_time=50e-9)
    assert ideal > 0.95
    assert noisy < 0.2


def test_noisy_vs_ideal_sweep_shapes_and_suppression():
    data = noisy_vs_ideal_sweep(n_steps=40, max_measurements=10, shots=512)
    assert data["measurement_counts"] == [0, 5, 10]
    assert len(data["ideal"]) == 3
    assert len(data["noisy"]) == 3
    assert data["ideal"][0] > data["ideal"][-1]
    assert data["noisy"][0] > data["noisy"][-1]


def test_noise_model_rejects_invalid_times():
    with pytest.raises(ValueError, match="must be positive"):
        create_noise_model(t1=0.0)
    with pytest.raises(ValueError, match="must be positive"):
        create_noise_model(t2=-1.0)
    with pytest.raises(ValueError, match="must be positive"):
        create_noise_model(gate_time=0.0)
