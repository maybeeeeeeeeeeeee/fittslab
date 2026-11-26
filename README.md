# FittsLab — a pointing experiment in the browser

FittsLab measures how fast and how accurately people point at targets, the most classic experiment in human-computer interaction. It follows the ISO 9241-9 multi-directional tapping task and the throughput method described by MacKenzie, and it works with a mouse, a touchpad, a touchscreen or a pen.

**Try it:** open `index.html` (or the GitHub Pages link of this repository), enter a participant ID and a device, press **Start**, and click the highlighted target each time.

## The task

13 circular targets are arranged on a circle. The highlighted target jumps across the circle after each click, so every movement has the same amplitude A. Six conditions are run in random order: amplitudes 250 and 450 px × target widths 20, 40 and 80 px, which gives nominal difficulties from 2.0 to 4.5 bits (ID = log2(A/W + 1)).

For every click the app records the movement time, whether the target was hit, the distance actually travelled and the offset of the click along the movement axis. A live table shows movement time, error rate and throughput per condition, and the trials can be downloaded as CSV.

## Why "effective" measures

People who aim carefully and people who go fast trade speed for accuracy. To compare them fairly, the analysis replaces the nominal width with the **effective width** We = 4.133 × SD of the click offsets (the width that contains 96 % of the clicks), and the nominal amplitude with the mean distance actually travelled. Throughput = IDe / MT, in bits per second, then averaged per participant.

## Analysis (`analysis/fitts_analysis.py`)

```bash
pip install numpy pandas scipy matplotlib
python analysis/fitts_analysis.py data/*.csv --out results     # your real CSV files
python analysis/fitts_analysis.py --simulate --out results     # demo on simulated participants
```

It writes per-condition tables, the throughput per device, the Fitts' law regression MT = a + b·IDe with R², a paired t-test when two devices are compared, and a plot.

The files currently in `analysis/results/` come from **simulated participants** generated to test the pipeline (mouse vs touchpad with plausible parameters). They show what the output looks like and are not measurements of real people.

## Next steps

Run it with real participants (mouse vs touchpad), add a version for VR controllers in WebXR, and compare raycasting with direct touch.

## Tools

HTML canvas and JavaScript for the experiment; Python, pandas, SciPy and Matplotlib for the analysis.
