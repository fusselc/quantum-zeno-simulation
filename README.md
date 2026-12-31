# Quantum Zeno Effect Simulation

[![CI](https://github.com/fusselc/quantum-zeno-simulation/actions/workflows/ci.yml/badge.svg)](https://github.com/fusselc/quantum-zeno-simulation/actions/workflows/ci.yml)

Educational simulations of the **Quantum Zeno Effect** using Qiskit: frequent measurement inhibits quantum state evolution.

![Top: simulated final |1⟩ probability against the number of intermediate measurements, on the exact curves for measurement only and measurement plus reset. Bottom: simulated minus exact for measurement only, with error bars.](zeno_sweep.png)

*Simulated final |1⟩ probability (points, 4096 shots each) on the exact result (lines), with measurement plus reset for comparison. Error bars are 95% Wilson intervals for shot noise. In the top panel most are smaller than the markers, so the lower panel enlarges the difference from the exact curve for measurement only.*

## What this repository demonstrates

- **Free Rabi oscillation:** a qubit rotates from `|0⟩` toward `|1⟩` with no intermediate measurement.
- **Quantum Zeno suppression:** frequent measurement alone suppresses the transition.
- **Reset comparison:** resetting the qubit after each measurement is a different process that overstates the suppression.
- **Measurement placement:** the same measurements at uneven steps change how much of the transition survives.
- **Decoherence comparison:** ideal circuits compared against T1/T2 thermal-relaxation noise using `qiskit-aer`.

## Repository layout

```text
quantum-zeno-simulation/
├── src/
│   ├── zeno_circuit.py
│   ├── rabi_oscillation.py
│   ├── measurement_placement.py
│   ├── anti_zeno.py              # old names for measurement_placement
│   ├── decoherence.py
│   ├── analysis.py               # exact probabilities and shot-noise intervals
│   └── visualization.py
├── experiments/
│   ├── run_zeno_sweep.py
│   ├── run_measurement_placement.py
│   ├── run_anti_zeno.py          # old name for run_measurement_placement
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

The tests compare the ideal Zeno circuits (with and without reset), free Rabi evolution and the measurement-placement runs with the analytic formulas in the scientific note, within shot noise at fixed seeds. Noisy circuits are compared with the ideal simulator under weak default noise, because those formulas do not include T1/T2 relaxation.

## Run experiments

```bash
python -m experiments.run_zeno_sweep
python -m experiments.run_measurement_placement
python -m experiments.run_decoherence
```

Expected qualitative result: for a total `π` rotation, `P(|1⟩)` starts near `1.0` with no intermediate measurements and falls to about `0.18` at 10 evenly spaced measurements and `0.05` at 50.

## Notebooks

Launch Jupyter from the repository root so `src` imports resolve:

```bash
pip install jupyter
jupyter notebook notebooks/
```

- `notebooks/zeno_tutorial.ipynb` walks through free evolution, suppression by measurement, the analytic formula, and the reset comparison.
- `notebooks/results_analysis.ipynb` reruns the three experiment modules and compares ideal probabilities with the documented formulas.

The experiment scripts remain the reference entry points for the published sweep plot.

## Scientific note

A qubit starts in `|0⟩` and is rotated by a total angle $\theta$, split by $M$ evenly spaced measurements into $n = M + 1$ segments. The final readout closes the last segment. Every shot is retained; no post-selection is performed. The reported probability is calculated from the final classical bit.

**Measurement only (the main model).** A measurement removes the superposition but leaves the qubit in the state it reads, so a shot that reads 1 carries on from `|1⟩`. In Bloch-sphere terms, a segment of angle $\phi$ followed by a measurement multiplies $\langle Z\rangle$ by $\cos\phi$. After all segments:

$$P(1) = \frac{1 - \prod_j \cos\phi_j}{2} \quad\xrightarrow{\;\phi_j = \theta/n\;}\quad \frac{1 - \cos^n(\theta/n)}{2} \approx \frac{\theta^2}{4n} \text{ for large } n$$

Free evolution is $n = 1$, which gives $\sin^2(\theta/2)$. When $n$ does not divide the number of rotation steps, segments differ by one step and the product form is the exact one. For $\theta = \pi$ this is the formula tested with trapped ions by [Itano et al. (1990)](https://doi.org/10.1103/PhysRevA.41.2295), who also count the final measurement in $n$.

**Measurement plus reset (comparison only).** Passing `reset=True` puts the qubit back in `|0⟩` after every intermediate measurement. This is a different process: it erases transitions that already happened, so only the last segment matters. If that segment has $k$ of $N$ rotation steps, $P(1) = \sin^2(k\theta/(2N))$, which falls as $1/n^2$ instead of $1/n$ and overstates the effect of measurement.

| Intermediate measurements (100 steps, $\theta = \pi$) | 0 | 2 | 10 | 20 | 50 |
| --- | --- | --- | --- | --- | --- |
| Exact $P(1)$, measurement only | 1.000 | 0.438 | 0.183 | 0.106 | 0.047 |
| Exact $P(1)$, measurement plus reset | 1.000 | 0.245 | 0.020 | 0.004 | 0.0002 |

**Survival is a third quantity.** The probability that every readout, including the last, gives 0 is $\cos^{2n}(\theta/(2n))$ for equal segments. It is not $1 - P(1)$, because a shot can flip to `|1⟩` and back. The scripts do not report it.

**Error bars.** Each point is a fraction of independent shots, so its only uncertainty is binomial shot noise. The plot shows 95% Wilson score intervals, which keep a sensible width when every shot, or no shot, reads 1; the usual $\sqrt{p(1-p)/\text{shots}}$ is zero there. About 1 point in 20 should miss the exact value by chance. Every point in the sweep has its own random seed, because circuits that share a seed share random numbers and their errors then move together.

**Measurement placement is not the Anti-Zeno Effect.** That experiment (formerly named `anti_zeno`) moves the same measurements to chosen steps. For a total rotation of up to $\pi$, no schedule gives a larger $P(1)$ than free evolution, so nothing is sped up. The [Anti-Zeno Effect](https://doi.org/10.1038/35014537) is faster decay under frequent measurement, usually studied in systems that decay into many states rather than in a single driven qubit.

These are ideal finite-shot simulations, not evidence of suppression on physical hardware. The sweep returns even measurement counts and the requested endpoint if odd. The effect was named in [Misra and Sudarshan (1977)](https://doi.org/10.1063/1.523304).

## Project status

The Python experiments are the runnable entry points today. The notebooks call the same modules and can be executed from the repository root. Tests include analytic checks for both Zeno protocols, free Rabi oscillation, and measurement placement. The sweep plot shows shot-noise error bars; uncertainty estimates beyond shot noise are still future work.

## License

MIT
