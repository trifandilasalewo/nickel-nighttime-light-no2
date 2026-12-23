# Files of version 1.0: data and code for "Nighttime Light and Industrial Enclaves: Regency Evidence from Indonesia's Nickel Downstreaming Region"

This file describes the files that version 2.0 keeps from version 1.0. The scripts and tables from Google Earth Engine of version 1.0 are in `gee/version_1.0/`.

## Contents
- `NTL_industrial_regencies_analysis.ipynb` (only in the record of version 1.0): the full analysis notebook (executed). It reads the files in `data/`, applies every data correction in code while keeping the original values, and reproduces all tables and figures. Comments and variable names in the code are partly in Indonesian.
- `data/panel_gabungan_2015_2025_FINAL.csv`: balanced panel of 79 regencies and cities, 2015–2025 (GRDP, nighttime light, controls, industrial classification).
- `data/PDRB_17_Lapangan_Usaha_ADHB_2015_2025.csv`: GRDP at current prices by 17 industries for each regency-year, compiled from 90 BPS publications, with source file, page and correction notes for every row.
- `data/VNL_annual_masked_5prov_2015_2025.csv`: annual VIIRS VNL v2 (average_masked) sum of lights per regency, extracted in Google Earth Engine.
- `data/PDRB_ADHB-ADHK_2015-2025.xlsx`, `data/PDRB_Sektoral_Sulawesi_Share_BC.xlsx`: official GRDP and B+C shares (BPS).
- `data/Data_Curah_Hujan_Suhu_2015-2025.csv`, `data/cropland_*.csv`, `data/Kepadatan_Penduduk_2015-2025.xlsx`, `data/Klasifikasi_Urban-Rural_2025.csv`, `data/Data_VIIRS-NTL_2015-2025.csv`: control variables and earlier light extraction.
- `data/batas_administrasi_5provinsi.geojson`: regency boundaries (FAO GAUL 2024, level 2, harmonized names).
- `Preanalysis_plan_S1_S2.md`, `Preanalysis_plan_H3a_H3b.md`: analysis plans written before the corresponding estimates were computed (see the numbering note at the top of each file).

## Sources
VIIRS Nighttime Lights (Earth Observation Group, via Google Earth Engine); Statistics Indonesia (BPS) regional accounts; Dynamic World; ERA5-Land; FAO GAUL 2024.
