/*  ============================================================================
    Sentinel-5P TROPOMI SO2 and NO2 around the ten nickel smelters and estates
    and for all regencies and cities of the five provinces, 2019-2025
    ----------------------------------------------------------------------------
    Purpose
      A second, independent satellite signal of industrial activity. RKEF nickel
      smelters run on captive coal power plants, so their sites emit SO2 and NO2.
      The output is used to test whether emissions and nighttime light rise
      together at start-up and which of the two tracks sector B+C output.

    Data
      COPERNICUS/S5P/OFFL/L3_SO2  band SO2_column_number_density           (mol/m2)
      COPERNICUS/S5P/OFFL/L3_NO2  band tropospheric_NO2_column_number_density (mol/m2)
      Pixels with cloud_fraction > MAX_CLOUD are removed before averaging.
      Full years 2019-2025 are used (SO2 OFFL starts Dec 2018, NO2 OFFL Jul 2018).

    Zones per facility (same points as ntl_facility_rings_v2)
      core       0-10 km  (the TROPOMI footprint is about 5.5 x 3.5 km)
      ring      10-30 km
      background 50-100 km annulus, land and sea, used as the local reference
      The "enhancement" = core minus background is the quantity to analyse,
      because it removes regional and seasonal variation.

    Outputs (Tasks tab, folder NTL_BigEarthData)
      1. s5p_facility_monthly.csv  fid, zone, year, month, so2, no2, so2_n, no2_n
      2. s5p_regency_annual.csv    gaul2_code, gaul2_name, gaul1_name, year, so2, no2
      so2/no2 are means in umol/m2 (mol/m2 x 1e6); *_n = number of valid pixels.

    How to run
      Paste into code.earthengine.google.com, press Run, then start both tasks
      in the Tasks tab. Expected run time: 10-30 minutes per task.
    ============================================================================ */

// ---------------- Settings ----------------
var YEAR_START = 2019, YEAR_END = 2025;
var MAX_CLOUD = 0.3;          // drop pixels with cloud fraction above this
var SCALE = 1113.2;           // native grid of the GEE L3 products (0.01 deg)
var CORE_KM = 10, RING_KM = 30, BG_IN_KM = 50, BG_OUT_KM = 100;
var FOLDER = 'NTL_BigEarthData';

var PROVINCES = ['Sulawesi Utara', 'Sulawesi Tengah', 'Sulawesi Selatan',
                 'Sulawesi Tenggara', 'Maluku Utara'];
var adm2 = ee.FeatureCollection('projects/sat-io/open-datasets/FAO/GAUL/GAUL_2024_L2')
  .filter(ee.Filter.eq('gaul0_name', 'Indonesia'))
  .filter(ee.Filter.inList('gaul1_name', PROVINCES));

// ---------------- Facilities (identical to facility_points_v2.csv) ----------------
var FAC = [
  ['NE1', 'Morowali',          'IMIP, Bahodopi',                   122.1551372, -2.8295432],
  ['NE2', 'Halmahera Tengah',  'IWIP, Weda Bay (Lelilef)',         128.0081471,  0.4761609],
  ['NE3', 'Halmahera Selatan', 'Harita Nickel, Kawasi (Obi)',      127.4210337, -1.5614331],
  ['NE4', 'Konawe',            'VDNI / OSS, Morosi',               122.419265,  -3.907537],
  ['NS1', 'Kolaka',            'Antam Pomalaa smelter',            121.592935,  -4.179865],
  ['NS2', 'Luwu Timur',        'PT Vale, Sorowako',                121.3575,    -2.52028],
  ['NS3', 'Halmahera Timur',   'Antam FeNi, Tanjung Buli',         128.285273,   0.832508],
  ['NS4', 'Morowali Utara',    'GNI, Bunta, Petasia Timur',        121.4373,    -2.0059],
  ['NE5', 'Bantaeng',          'Huadi / Bantaeng Industrial Park', 120.0567,    -5.5633],
  ['NS5', 'Luwu',              'Bumi Mineral Sulawesi, Bua',       120.2367,    -3.1328]
];

// Zones. The background excludes the cores and rings of all other facilities,
// so that a neighbouring smelter does not inflate the reference level.
var allRings = ee.FeatureCollection(FAC.map(function (r) {
  return ee.Feature(ee.Geometry.Point([r[3], r[4]]).buffer(RING_KM * 1000, 100));
})).geometry().dissolve(100);

var zoneList = [];
FAC.forEach(function (r) {
  var p = ee.Geometry.Point([r[3], r[4]]);
  var props = {fid: r[0], host: r[1], facility: r[2]};
  var core = p.buffer(CORE_KM * 1000, 100);
  var ring = p.buffer(RING_KM * 1000, 100).difference(core, 100);
  var bg = p.buffer(BG_OUT_KM * 1000, 100)
            .difference(p.buffer(BG_IN_KM * 1000, 100), 100)
            .difference(allRings, 100);
  zoneList.push(ee.Feature(core, props).set('zone', 'core'));
  zoneList.push(ee.Feature(ring, props).set('zone', 'ring'));
  zoneList.push(ee.Feature(bg, props).set('zone', 'background'));
});
var zones = ee.FeatureCollection(zoneList);

// ---------------- Sentinel-5P ----------------
function clean(col, band) {
  return ee.ImageCollection(col).map(function (img) {
    return img.select(band).updateMask(img.select('cloud_fraction').lte(MAX_CLOUD))
              .multiply(1e6)                       // mol/m2 -> umol/m2
              .copyProperties(img, ['system:time_start']);
  });
}
var so2 = clean('COPERNICUS/S5P/OFFL/L3_SO2', 'SO2_column_number_density');
var no2 = clean('COPERNICUS/S5P/OFFL/L3_NO2', 'tropospheric_NO2_column_number_density');

function composite(start, end) {
  var s = so2.filterDate(start, end), n = no2.filterDate(start, end);
  return ee.Image.cat([
    s.mean().rename('so2'), n.mean().rename('no2'),
    s.count().rename('so2_n'), n.count().rename('no2_n')]);
}

var meanAndSum = ee.Reducer.mean().forEach(['so2', 'no2'])
  .combine({reducer2: ee.Reducer.sum().forEach(['so2_n', 'no2_n']), sharedInputs: false});

// ---------------- 1. Facility zones, monthly ----------------
var months = ee.List.sequence(0, (YEAR_END - YEAR_START + 1) * 12 - 1);
var monthly = ee.FeatureCollection(months.map(function (k) {
  var start = ee.Date.fromYMD(YEAR_START, 1, 1).advance(k, 'month');
  var img = composite(start, start.advance(1, 'month'));
  return img.reduceRegions({collection: zones, reducer: meanAndSum, scale: SCALE, tileScale: 4})
    .map(function (f) {
      return ee.Feature(null, f.toDictionary(['fid', 'host', 'facility', 'zone',
                                              'so2', 'no2', 'so2_n', 'no2_n']))
        .set({year: start.get('year'), month: start.get('month')});
    });
})).flatten();

Export.table.toDrive({
  collection: monthly, description: 's5p_facility_monthly', folder: FOLDER, fileFormat: 'CSV',
  selectors: ['fid', 'host', 'facility', 'zone', 'year', 'month', 'so2', 'no2', 'so2_n', 'no2_n']});

// ---------------- 2. All regencies, annual ----------------
var years = ee.List.sequence(YEAR_START, YEAR_END);
var regAnnual = ee.FeatureCollection(years.map(function (y) {
  var start = ee.Date.fromYMD(y, 1, 1);
  var img = composite(start, start.advance(1, 'year'));
  return img.reduceRegions({collection: adm2, reducer: meanAndSum, scale: SCALE, tileScale: 4})
    .map(function (f) {
      return ee.Feature(null, f.toDictionary(['gaul2_code', 'gaul2_name', 'gaul1_name',
                                              'so2', 'no2', 'so2_n', 'no2_n'])).set('year', y);
    });
})).flatten();

Export.table.toDrive({
  collection: regAnnual, description: 's5p_regency_annual', folder: FOLDER, fileFormat: 'CSV',
  selectors: ['gaul2_code', 'gaul2_name', 'gaul1_name', 'year', 'so2', 'no2', 'so2_n', 'no2_n']});

// ---------------- Quick check on the map ----------------
print('Regencies and cities in the boundary file:', adm2.size());
print('Zones (10 facilities x 3):', zones.size());
print('Monthly rows expected:', months.length().multiply(30));

var y24 = composite(ee.Date('2024-01-01'), ee.Date('2025-01-01'));
Map.setOptions('SATELLITE');
Map.centerObject(adm2, 6);
Map.addLayer(y24.select('no2'), {min: 0, max: 40, palette: ['000004', '781c6d', 'ed6925', 'fcffa4']},
             'NO2 2024 (umol/m2)', true, 0.7);
Map.addLayer(y24.select('so2'), {min: -50, max: 300, palette: ['000004', '3b0f70', 'de4968', 'fcfdbf']},
             'SO2 2024 (umol/m2)', false, 0.7);
Map.addLayer(adm2.style({color: 'white', fillColor: '00000000', width: 1}), {}, 'regencies');
Map.addLayer(zones.filter(ee.Filter.neq('zone', 'background')).style({color: 'cyan', fillColor: '00000000'}),
             {}, 'core and ring');
Map.addLayer(zones.filter(ee.Filter.eq('zone', 'background')).style({color: 'yellow', fillColor: '00000000'}),
             {}, 'background', false);
