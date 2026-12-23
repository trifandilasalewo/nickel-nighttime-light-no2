# Changelog

## 2.0

Added:
- Annual VIIRS light on the native grid, building layers and regency codes as GeoTIFF files.
- Developed land around ten nickel sites as polygons.
- Sentinel-5P NO2 and SO2: monthly for ten sites and annual for all regencies, 2019-2025.
- Light by pixel class (estate, settlement, remote), with a correction for blooming.
- Labels and Sentinel-2 image chips for 300 pixels of the accuracy assessment.
- `NTL_NO2_Nickel_Analysis.ipynb`, `run_all.py`, `bed_analysis.py`, `supplementary.py` and `figures.py`, which reproduce Tables 3-6 and S16-S21 and all figures.
- A data dictionary, a list of industrial units and a list of nickel sites.

Changed:
- The main analysis compares three groups: nickel hosts, other industrial regencies and non-industrial regencies.

Not changed:
- The data and the analysis plans of version 1.0. Some file names differ. The Google Earth Engine files are in `gee/version_1.0/`.

Removed:
- The notebook of version 1.0, its figures and its results file. They stay available in the record of version 1.0. The notebook reproduces Tables S1-S15.

## 1.0

First release: panel data, GRDP in 17 industries, notebook and analysis plans.
