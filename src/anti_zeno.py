"""Old names for :mod:`src.measurement_placement`, kept so existing imports work.

The experiment never showed the Anti-Zeno Effect, so it was renamed.
"""
from . import measurement_placement

build_anti_zeno_circuit = measurement_placement.build_measurement_placement_circuit
run_anti_zeno = measurement_placement.run_measurement_placement
anti_zeno_sweep = measurement_placement.measurement_placement_sweep
