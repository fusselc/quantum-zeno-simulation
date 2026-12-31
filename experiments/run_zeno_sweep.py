"""Run the main Quantum Zeno Effect sweep."""
from src.analysis import exact_zeno_probability, wilson_interval
from src.zeno_circuit import zeno_sweep
from src.visualization import plot_zeno_sweep

N_STEPS = 100
MAX_MEASUREMENTS = 50
SHOTS = 4096


def _points_containing_exact(
    measurement_counts: list[int], probabilities: list[float], reset: bool
) -> int:
    """Count the points whose 95% shot-noise interval contains the exact value."""
    inside = 0
    for measurements, probability in zip(measurement_counts, probabilities):
        low, high = wilson_interval(probability, SHOTS)
        inside += low <= exact_zeno_probability(N_STEPS, measurements, reset=reset) <= high
    return inside


def main() -> None:
    """Execute the Zeno sweep and save a plot."""
    print("Running Quantum Zeno Effect sweep...")
    print("Sweeping 0 to 50 intermediate measurements: 100 rotation steps, π total")
    measurement_counts, probabilities = zeno_sweep(n_steps=N_STEPS, max_measurements=MAX_MEASUREMENTS, shots=SHOTS)
    _, reset_probabilities = zeno_sweep(
        n_steps=N_STEPS, max_measurements=MAX_MEASUREMENTS, shots=SHOTS, reset=True
    )
    print("\nResults (measurement only, with measure-and-reset for comparison):")
    for measurements, probability, with_reset in zip(measurement_counts, probabilities, reset_probabilities):
        bar = "█" * int(probability * 40)
        print(f"  {measurements:3d} measurements → P(|1⟩) = {probability:.3f} (with reset: {with_reset:.3f}) {bar}")
    total = len(measurement_counts)
    print("\nPoints whose 95% shot-noise interval contains the exact value:")
    print(f"  measurement only:    {_points_containing_exact(measurement_counts, probabilities, False)} of {total}")
    print(f"  measurement + reset: {_points_containing_exact(measurement_counts, reset_probabilities, True)} of {total}")
    plot_zeno_sweep(
        measurement_counts,
        probabilities,
        save_path="zeno_sweep.png",
        reset_probabilities=reset_probabilities,
        shots=SHOTS,
        n_steps=N_STEPS,
    )
    print("\nPlot saved to zeno_sweep.png")


if __name__ == "__main__":
    main()
