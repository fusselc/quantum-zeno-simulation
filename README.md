# Quantum Zeno Effect Simulation

[![CI](https://github.com/fusselc/quantum-zeno-simulation/actions/workflows/ci.yml/badge.svg)](https://github.com/fusselc/quantum-zeno-simulation/actions/workflows/ci.yml)

Educational simulations of the **Quantum Zeno Effect** using Qiskit: frequent measurement inhibits quantum state evolution.

![Simulated final |1⟩ probability under repeated measurement and reset.](zeno_sweep.png)

*Simulated final |1⟩ probability under repeated measurement and reset.*

## What this repository demonstrates

- **Free Rabi oscillation:** a qubit rotates from `|0⟩` toward `|1⟩` with no intermediate measurement.
- **Quantum Zeno suppression:** frequent measurement plus reset suppresses the transition.
- **Anti-Zeno-style contrast:** selected mid-circuit measurements without reset can preserve projected transitions.
- **Decoherence comparison:** ideal circuits compared against T1/T2 thermal-relaxation noise using `qiskit-aer`.

## Repository layout

```text
quantum-zeno-simulation/
├── src/
│   ├── zeno_circuit.py
│   ├── rabi_oscillation.py
│   ├── anti_zeno.py
│   ├── decoherence.py
│   └── visualization.py
├── experiments/
│   ├── run_zeno_sweep.py
│   ├── run_anti_zeno.py
│   └── run_decoherence.py
├── notebooks/
│   ├── zeno_tutorial.ipynb
│   └── results_analysis.ipynb
├── tests/
├── .github/workflows/ci.yml
├── requirements.txt
└── README.md
```

## Setup

Python 3.12 is the CI-tested version. Use the commands below from the repository root.

```bash
git clone https://github.com/fusselc/quantum-zeno-simulation.git
cd quantum-zeno-simulation
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

On Windows PowerShell, activate with:

```powershell
.\venv\Scripts\Activate.ps1
```

## Run tests

```bash
python -m pytest tests/ -v
```

The tests compare the ideal reset-based Zeno circuit and free Rabi evolution with the analytic formulas in the scientific note. Anti-Zeno checks use the corresponding projective-measurement formula. Noisy circuits are compared with the ideal simulator under weak default noise, because the closed-form reset formula does not include T1/T2 relaxation.

## Run experiments

```bash
python -m experiments.run_zeno_sweep
python -m experiments.run_anti_zeno
python -m experiments.run_decoherence
```

Expected qualitative result: for a total `π` rotation, `P(|1⟩)` starts near `1.0` with no intermediate measurements and drops toward `0.0` as the number of measurements increases.

## Notebooks

Launch Jupyter from the repository root so `src` imports resolve:

```bash
pip install jupyter
jupyter notebook notebooks/
```

- `notebooks/zeno_tutorial.ipynb` walks through free evolution, reset-based suppression, and the analytic formula.
- `notebooks/results_analysis.ipynb` reruns the three experiment modules and compares ideal reset-model probabilities with the documented formula.

The experiment scripts remain the reference entry points for the published sweep plot.

## Scientific note

The main Zeno model uses intermediate measurement followed by an unconditional `reset(0)`. Every shot is retained; no post-selection is performed. The reported probability is calculated from the final classical bit. This makes the suppression mechanism clear in a circuit simulator: each short segment has small transition probability, and repeated observation/re-preparation inhibits accumulation of amplitude in `|1⟩`. For this reset protocol, if the final segment has $k$ out of $N$ total rotation steps at total angle $\theta$, its ideal transition probability is $\sin^2(k\theta/(2N))$. This is not a measurement-only survival probability or evidence of experimental suppression on physical hardware. The anti-Zeno module is an educational contrast rather than a complete open-system derivation. The sweep returns even measurement counts and the requested endpoint if odd. Results are simulated using finite shots. For the underlying measurement-induced effect rather than this specific reset model, see the [original Zeno-effect paper](https://doi.org/10.1063/1.523304).

## Project status

The Python experiments are the runnable entry points today. The notebooks call the same modules and can be executed from the repository root. Tests now include analytic checks for the ideal reset model, free Rabi oscillation, and the measurement-without-reset anti-Zeno contrast. Uncertainty estimates beyond shot noise are still future work.

## License

MIT
