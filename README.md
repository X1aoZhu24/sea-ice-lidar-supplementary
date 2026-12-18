# Sea-Ice LiDAR Waveform Supplementary Materials

Companion repository for the manuscript:

> **Path-Resolved Monte Carlo Modeling of Upward-Looking Underwater LiDAR Echoes from a Homogeneous Ice Slab**
> Shihao Zhu, Wenyong Guo, Zhe Wu, Zicheng Shu, Li Yu, and Jianggui Han
> Naval University of Engineering, Wuhan, China
> *Applied Sciences* (manuscript ID: applsci-4722801)

This repository contains the supplementary waveform files, the data tables, and the
viewer script that accompany the manuscript.

## Contents

| File | Description |
| --- | --- |
| `2026_12_09_16_15_02_10cm.bin` | Four-channel (A-D) lidar waveform record, nominal ice thickness 0.10 m |
| `2026_12_09_16_18_13_25cm.bin` | Four-channel (A-D) lidar waveform record, nominal ice thickness 0.25 m |
| `2026_12_09_16_16_16_40cm.bin` | Four-channel (A-D) lidar waveform record, nominal ice thickness 0.40 m |
| `Table_S1.xlsx` | Table S1: phase-function sensitivity at 532 nm (water/ice phase-function cases, return probabilities of the path classes, centroid and width changes). Sheets: `Table S1`, `Definitions` |
| `Table_S2.xlsx` | Table S2: water-path sensitivity (class probabilities over the ice-thickness / one-way water-path grid, per-seed results, and definitions). Sheets: `Table S2`, `Seed results`, `Definitions` |
| `waveform_viewer.py` | Python/Tk viewer for the four-channel BIN waveform files |
| `waveform_viewer_instructions.txt` | Short user guide for the viewer |

## Viewing the waveforms

Requirements: Python 3.10 or newer with Tk and Matplotlib, for example the
python.org Windows installer with Matplotlib installed:

```bash
python -m pip install matplotlib
```

Start the viewer with a BIN file as the argument:

```bash
python waveform_viewer.py 2026_12_09_16_15_02_10cm.bin
```

Or start it without an argument and use the **Open BIN File** button. The window
shows channels A, B, C, and D against time (ns) and AD sample value. Use
**Previous Frame** / **Next Frame**, the slider, or **Play** to browse the frames.
See `waveform_viewer_instructions.txt` for details and troubleshooting.

## Notes

- The viewer reads waveform data using the BIN frame format currently verified for
  this project. Synthetic BIN files are for visualization and testing. They are not
  measured data or calibrated ice-thickness results.
- Tables S1 and S2 report the phase-function and water-path sensitivity results,
  respectively, as described in the manuscript.
