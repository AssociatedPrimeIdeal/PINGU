<div align="center">

<img src="pingu/ui/assets/pingu-logo.png" alt="PINGU" width="76">

# PINGU

**4D flow MRI analysis**

</div>

PINGU segments vessels, extracts centerlines and places measurement planes automatically. Review flow curves and 3D streamlines in the GUI or process multiple scans from the command line.

## Installation

**Windows** · Download the [Windows x64 package (v0.0.1)](https://github.com/AssociatedPrimeIdeal/PINGU/releases/tag/v0.0.1) with the model included. For a split ZIP, download all parts, `release-manifest.json` and `Join-Portable.ps1`. Run the script to join the parts, then extract the ZIP.

**From source (v0.0.2)** · Run this command from the project root with Git and Python 3.11 installed.

```bash
python -m pip install -e ".[all]"
```

For automatic segmentation, download the [v1 model](https://github.com/AssociatedPrimeIdeal/PINGU/releases/tag/models-v1). Extract `pingu-joint-v1-inference.zip` and copy `models/joint-v1` into `pingu/segmodel/`.

## GUI

Launch `PINGU.exe` or run `pingu-gui`. Use **Open H5…** to load the [demo scan](data/demo_data.h5), then choose **Analyze case**. Select **AAO 1** to view the flow curve in the ascending aorta.

## CLI

With the source package installed, inspect the demo scan and run the analysis.

```bash
pingu-run inspect data/demo_data.h5
pingu-run run data/demo_data.h5 --output-dir results --joint-inference-engine pytorch --no-cache-write
```

Open `results/demo_data/analysis_report.html` to review the measurements.

[PINGU Handbook](https://associatedprimeideal.github.io/pingu-docs/)
