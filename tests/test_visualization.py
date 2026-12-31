from pathlib import Path

import numpy as np
import pytest

from src import visualization
from src.analysis import exact_zeno_probability, wilson_interval
from src.visualization import (
    plot_measurement_placement,
    plot_noisy_comparison,
    plot_rabi_vs_zeno,
    plot_zeno_sweep,
)


def test_plot_zeno_sweep_creates_file(tmp_path):
    out = tmp_path / "zeno.png"
    plot_zeno_sweep([0, 2, 4], [1.0, 0.5, 0.2], str(out), reset_probabilities=[1.0, 0.2, 0.1])
    assert out.exists()
    assert out.stat().st_size > 0


def test_plot_rabi_vs_zeno_creates_file(tmp_path):
    out = tmp_path / "compare.png"
    plot_rabi_vs_zeno([0, 1, 2], [0, 0.5, 1], [0, 5], [1, 0.2], str(out))
    assert out.exists()
    assert out.stat().st_size > 0


def test_plot_measurement_placement_creates_file(tmp_path):
    out = tmp_path / "placement.png"
    plot_measurement_placement({"labels": ["none", "mid"], "probabilities": [1.0, 0.8]}, str(out))
    assert out.exists()
    assert out.stat().st_size > 0


def test_plot_noisy_comparison_creates_file(tmp_path):
    out = tmp_path / "noisy.png"
    plot_noisy_comparison([0, 5], [1.0, 0.2], [0.9, 0.3], str(out))
    assert out.exists()
    assert out.stat().st_size > 0


def _capture_figure(monkeypatch):
    """Keep the figure open so its contents can be inspected."""
    figures = []
    monkeypatch.setattr(visualization.plt, "close", figures.append)
    return figures


def test_plot_zeno_sweep_without_new_arguments_has_one_panel(tmp_path, monkeypatch):
    figures = _capture_figure(monkeypatch)
    plot_zeno_sweep([0, 2, 4], [1.0, 0.5, 0.2], str(tmp_path / "zeno.png"))
    assert len(figures[0].axes) == 1


def test_plot_zeno_sweep_draws_exact_curves_and_difference_panel(tmp_path, monkeypatch):
    figures = _capture_figure(monkeypatch)
    counts = [0, 2, 4]
    simulated = [1.0, 0.45, 0.32]
    out = tmp_path / "zeno.png"
    plot_zeno_sweep(
        counts, simulated, str(out), reset_probabilities=[1.0, 0.25, 0.1], shots=4096, n_steps=100
    )
    assert out.stat().st_size > 0
    main, difference = figures[0].axes

    curves = {line.get_label(): line for line in main.get_lines()}
    for label, reset in [
        ("Measurement only, exact", False),
        ("Measurement + reset (comparison), exact", True),
    ]:
        x, y = curves[label].get_data()
        assert list(x) == [0, 1, 2, 3, 4]
        assert y == pytest.approx([exact_zeno_probability(100, m, reset=reset) for m in x])

    points = difference.containers[0]
    exact = [exact_zeno_probability(100, m) for m in counts]
    assert points[0].get_ydata() == pytest.approx(np.array(simulated) - exact)
    for segment, p, e in zip(points[2][0].get_segments(), simulated, exact):
        assert segment[:, 1] == pytest.approx(np.array(wilson_interval(p, 4096)) - e)
