"""Run the measurement-placement experiment."""
from src.measurement_placement import measurement_placement_sweep
from src.visualization import plot_measurement_placement


def main() -> None:
    """Execute the placement sweep and save a plot."""
    print("Running measurement-placement comparison (no reset)...")
    data = measurement_placement_sweep(n_steps=100, shots=4096)
    for label, probability in zip(data["labels"], data["probabilities"]):
        print(f"  {label:>11s} → P(|1⟩) = {probability:.3f}")
    plot_measurement_placement(data, save_path="measurement_placement.png")
    print("\nPlot saved to measurement_placement.png")


if __name__ == "__main__":
    main()
