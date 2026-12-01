from src.decoherence import create_noise_model, run_noisy_zeno


def test_noise_model_has_quantum_errors():
    noise_model = create_noise_model()
    assert not noise_model.is_ideal()
    assert set(noise_model.noise_instructions) == {"ry", "reset"}


def test_noisy_zeno_probability_bounds():
    p = run_noisy_zeno(30, 5, shots=512)
    assert 0.0 <= p <= 1.0
