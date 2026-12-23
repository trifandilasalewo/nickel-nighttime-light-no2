# Nighttime light, NO2 and regional output in the nickel regencies of Sulawesi and North Maluku, 2015-2025

Data and code, version 2.0, for the article "Nighttime light and satellite NO₂ trace Indonesia's nickel boom from smelter construction to regional output" by Trifandi Lasalewo and Gumgum Darmawan. DOI: https://doi.org/10.5281/zenodo.25557826. This version adds satellite data and a new analysis to version 1.0 (https://doi.org/10.5281/zenodo.24329824).

The data cover all 79 regencies and cities of five Indonesian provinces: North, Central, South and Southeast Sulawesi, and North Maluku.

## Quick start

1. Install Python 3.10 or later.
2. Install the packages: `pip install -r requirements.txt`
3. Run the analysis: `python run_all.py`

The notebook `NTL_NO2_Nickel_Analysis.ipynb` shows the same results step by step.

The script writes tables to `outputs/tables/` and figures to `outputs/figures/`. It then compares 27 results with the values in the paper. The result of this comparison is in `outputs/tables/check_against_paper.csv`. The run needs a few minutes on a laptop.

## Use the data without the code

Most users need one of these files:

| File | Content |
|---|---|
| `outputs/tables/analysis_panel.csv` | Panel of 869 regency-years with English column names: GRDP, light, light by pixel class, controls, regency groups |
| `data/PDRB_17_Lapangan_Usaha_ADHB_2015_2025.csv` | GRDP at current prices in 17 industries for each regency-year, with source file and page |
| `data/satellite/s5p_sites_monthly.csv` | Monthly NO2 and SO2 around ten nickel sites, 2019-2025 |
| `data/satellite/viirs_vnl_v2_2015_2025.tif` | Annual VIIRS nighttime light on the native grid, 11 bands |
| `data/satellite/estate_patches.geojson` | Developed land around the ten nickel sites |

`DATA_DICTIONARY.md` describes every column and unit.

## Which file makes which result

| Result in the paper | Output | Function |
|---|---|---|
| Figures 1-6 and S1-S8 | `outputs/figures/Figure_*.png` | `figures.py` |
| Table 3 | `table_3_*.csv` | `bed_analysis.table_3` |
| Table 4, Table S18 | `table_4_and_S18.csv`, `table_4_conley.csv` | `bed_analysis.table_4`, `conley` |
| Table 5, Table S16 | `table_5_*.csv`, `table_S16.csv` | `bed_analysis.table_5`, `table_s16` |
| Table 6 | `table_6*.csv` | `bed_analysis.table_6` |
| Tables S17, S19, S20, S21 | `table_S17.csv`, `table_S19*.csv`, `table_S20.csv`, `table_S21*.csv` | `bed_analysis.table_s17`, `table_s19`, `table_s20`, `table_s21` |
| Data of Figures 5, S2, S3, S5-S7 | `figure_*.csv`, `figures_S5_S6_event_study.csv` | `supplementary.py` |
| Tables S1-S15 | Notebook of version 1.0 | https://doi.org/10.5281/zenodo.24329824 |

Bootstrap and permutation p-values depend on random draws. The seeds are fixed. Values can differ slightly from the paper, because the paper used other seeds or fewer draws for some tests.

## Satellite data

The scripts in `gee/` export the satellite data from Google Earth Engine. You do not need them to run the analysis.

| Script | Export name | File in this record |
|---|---|---|
| `01_light_built_estates.js` | `v5_viirs_2015_2025`, `v5_built_2020`, `v5_regency_id`, `v5_estate_patches` | `viirs_vnl_v2_2015_2025.tif`, `built_2020.tif`, `regency_id.tif`, `estate_patches.geojson` |
| `02_sentinel5p_no2.js` | `s5p_facility_monthly`, `s5p_regency_annual` | `s5p_sites_monthly.csv`, `s5p_regency_annual.csv` |
| `03_sentinel2_chips.js` | `sentinel2_chips_300` | `sentinel2_chips_300.csv.gz` |
| `04_light_rings_sites.js` | `ntl_facility_rings_v2` | `light_rings_sites.csv` |

The scripts and tables of version 1.0 are in `gee/version_1.0/`. `README_v1.0.md` describes the files of version 1.0.

## Known limits

- The TROPOMI NO2 retrieval changed to version 2.2 on 1 July 2021. Columns after this date are higher. Do not read a small increase in 2021 as a real change.
- The estate outlines come from land-cover rules. They are not official boundaries. In the accuracy sample, 27 of 100 estate pixels were settlements by the AI labels.
- The position of the Sorowako plant is inferred from built-up data. The NO2 and distance data for Sorowako use the town centre.
- GRDP for 2024 and 2025 is preliminary. Luwu Utara has no GRDP by industry for 2025.
- The panel file marks Pulau Morotai as industrial. The code changes this value to zero, as in version 1.0.
- SO2 is noisy at these sites. The paper does not use it for inference.

## Sources and terms

| Data | Provider |
|---|---|
| VIIRS Nighttime Lights V2.1 and V2.2 | Earth Observation Group, Payne Institute, Colorado School of Mines |
| Sentinel-5P, Sentinel-2 | European Union, ESA, Copernicus |
| GHSL R2023A | European Commission, Joint Research Centre |
| Open Buildings 2.5D Temporal | Google Research |
| Dynamic World | Google, World Resources Institute |
| ERA5-Land | Copernicus Climate Change Service |
| Administrative boundaries | FAO GAUL 2024 |
| GRDP, population density | Statistics Indonesia (BPS) |

The terms of each provider apply to the source data. Cite the providers when you use their data.

## Licences

Data: CC BY 4.0 (`LICENSE_DATA.md`). Code: MIT (`LICENSE`).
