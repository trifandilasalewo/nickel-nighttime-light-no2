# Data dictionary

Files from version 1.0 keep their Indonesian file and column names, because the notebook reads them. This file gives the English meaning. `outputs/tables/analysis_panel.csv` has the main data with English names.

Common keys: `provinsi` = province. `kabupaten_kota`, `kabupaten_kota_standar` = regency or city (kabupaten or kota). `tahun` = year. `key` = regency name in lower case letters without spaces.

## outputs/tables/analysis_panel.csv (869 rows)

| Column | Meaning | Unit |
|---|---|---|
| industrial | 1 = industrial unit (37) | 0/1 |
| nickel_host | 1 = hosts a nickel smelter or smelter estate (10) | 0/1 |
| other_industrial | 1 = other industrial unit (27) | 0/1 |
| grdp_current_bn_idr | GRDP at current prices | billion IDR |
| grdp_constant2010_bn_idr | GRDP at constant 2010 prices | billion IDR |
| ln_grdp_bc | Log of GRDP in mining and manufacturing (sectors B and C), current prices | log of million IDR |
| ln_grdp_other | Log of GRDP in all other sectors, current prices | log of million IDR |
| sol | Sum of lights from regency statistics in Google Earth Engine (main variable) | nW/cm2/sr |
| population_density_km2 | Population density | persons/km2 |
| cropland_fraction | Share of cropland, Dynamic World | 0-1 |
| precipitation_mm | Annual precipitation, ERA5-Land | mm |
| tmin_c, tmax_c | Mean daily minimum and maximum temperature, ERA5-Land | deg C |
| sol_total | Sum of lights from the native VIIRS grid | nW/cm2/sr |
| sol_estate, sol_settlement, sol_remote | Light of each pixel class after the halo correction | nW/cm2/sr |
| sol_remote_before_halo | Light of remote pixels before the halo correction | nW/cm2/sr |

## data/industrial_units.csv (37 rows)

`type_code`: NS = nickel smelter, NE = nickel estate, MN = mine, IE = industrial estate, PR = processing plant, CM = cement, AS = asphalt, AG = agro-industry, PP = power plant. `start` = start year. `evidence` = level of evidence, as in Table S1 of the paper.

## data/nickel_sites.csv (10 rows)

`fid` = site code. `lon`, `lat` = point for the NO2 and distance data. `estate_lon`, `estate_lat` = centre for the estate outline. Both points are the same except at Sorowako (NS2). `start_year` = start of commercial operation.

## data/satellite/

| File | Content |
|---|---|
| viirs_vnl_v2_2015_2025.tif | 11 bands, one per year. Band `average_masked` of VNL V2.1 (2015-2021) and V2.2 (2022-2025). Unit nW/cm2/sr. EPSG:4326, 15 arc-seconds |
| built_2020.tif | Same grid. Band 1 = built-up fraction (GHSL). Band 2 = non-residential share of built-up surface (GHSL). Band 3 = building presence (Open Buildings) |
| regency_id.tif | GAUL 2024 level-2 code on a grid four times finer than VIIRS. 0 = outside |
| regency_codes.csv | GAUL code, regency and province |
| estate_patches.geojson | Developed land near each site. `fid` = site. `area_km2` = patch area. `legacy` = site where land built before 2010 is kept. The analysis uses patches of at least 0.1 km2 |
| s5p_sites_monthly.csv | `zone`: core = 0-10 km, ring = 10-30 km, background = 50-100 km. `no2`, `so2` = mean column in umol/m2. `no2_n`, `so2_n` = number of valid pixels |
| s5p_regency_annual.csv | Annual mean columns per regency, same units |
| light_rings_sites.csv | `spec` = radii, for example c5_r20 = core 0-5 km and ring 5-20 km. `sol` = sum of lights. `sol_ge10` = sum over pixels of at least 10 nW/cm2/sr. `n_lit`, `n_px` = lit pixels and all pixels |
| accuracy_labels_300.csv | See below |
| sentinel2_chips_300.csv.gz | One row per pixel. `r`, `g`, `b`, `nir` = 2025 median reflectance as a nested list, scaled to 0-255. `n_images` = scenes used |

### accuracy_labels_300.csv

`label_AI`, `author_first`, `author_final`: E = estate, S = settlement, R = remote, X = cannot be labelled. An AI model gave the labels in `label_AI` for all 300 pixels. One author gave the labels in `author_first` and `author_final` for 60 pixels. `AI_doubtful` = 1 for a doubtful label. `map_class` = class in the map before the halo correction. `halo` = 1 for a remote pixel next to a built pixel. `light_2025` = radiance. `stratum_pixels`, `stratum_light` = number of lit pixels and their light in the class.

## data/, files of version 1.0

| File | Content |
|---|---|
| panel_gabungan_2015_2025_FINAL.csv | Main panel. `viirs_mean_radiance` = mean radiance. `kepadatan_penduduk_per_km2` = population density. `pdrb_adhb_miliar`, `pdrb_adhk_miliar` = GRDP at current and constant prices, billion IDR. `persen_perkotaan` = share of urban villages, %. `klasifikasi_dominan` = main urban or rural class. `industri_dummy` = industrial (before the correction for Pulau Morotai). `klasifikasi_industri` = industrial class. `tahun_mulai_operasi` = start year |
| PDRB_17_Lapangan_Usaha_ADHB_2015_2025.csv | GRDP at current prices by industry, in million IDR. `A` to `R_S_T_U` = industry codes of BPS. `sum17` = sum of the 17 industries. `total_tabel` = printed total. `status_angka` = status: `tetap` = final, `sementara` = preliminary, `sangat sementara` = very preliminary. `file`, `halaman` = source file and page. `koreksi` = correction |
| VNL_annual_masked_5prov_2015_2025.csv | Light per regency. `ntl_sum_masked` = sum of lights. `ntl_lit_pixels` = lit pixels. `sumber_koleksi` = VNL collection |
| Data_VIIRS-NTL_2015-2025.csv | Earlier extraction of mean radiance |
| Data_Curah_Hujan_Suhu_2015-2025.csv | Precipitation and temperature |
| cropland_*.csv | Cropland fraction by province |
| PDRB_ADHB-ADHK_2015-2025.xlsx | Official GRDP. ADHB = current prices. ADHK = constant prices |
| PDRB_Sektoral_Sulawesi_Share_BC.xlsx | Share of sectors B and C |
| Kepadatan_Penduduk_2015-2025.xlsx | Population density |
| Klasifikasi_Urban-Rural_2025.csv | Number of urban villages (`jumlah_desa_perkotaan`) and rural villages (`jumlah_desa_perdesaan`) |
| batas_administrasi_5provinsi.geojson | Regency boundaries |
