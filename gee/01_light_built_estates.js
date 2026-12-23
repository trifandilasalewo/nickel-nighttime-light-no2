/*  ============================================================================
    Version 5 (light) - exports raw layers only; no heavy step in Earth Engine
    Cancel the v4 tasks first. Press Run, then start the 4 tasks in Tasks.
    The estate mask, blooming correction and regency sums are computed offline
    from these files, so the thresholds can be changed without a new export.

    Outputs (Drive folder NTL_BigEarthData)
      1. v5_viirs_2015_2025.tif  11 bands, VNL average_masked, native VIIRS grid
      2. v5_built_2020.tif       built fraction, non-residential share, Open Buildings
      3. v5_regency_id.tif       GAUL 2024 regency code, VIIRS grid divided by 4
      4. v5_estate_patches.geojson  candidate estate patches of the ten sites
    ============================================================================ */
var FOLDER = 'NTL_BigEarthData';
var PROVINCES = ['Sulawesi Utara', 'Sulawesi Tengah', 'Sulawesi Selatan',
                 'Sulawesi Tenggara', 'Maluku Utara'];
var adm2 = ee.FeatureCollection('projects/sat-io/open-datasets/FAO/GAUL/GAUL_2024_L2')
  .filter(ee.Filter.eq('gaul0_name', 'Indonesia'))
  .filter(ee.Filter.inList('gaul1_name', PROVINCES))
  .filter(ee.Filter.neq('gaul2_name', 'Danau'));
var REGION = ee.Geometry.Rectangle([116.99, -7.81, 129.71, 5.62], 'EPSG:4326', false);

// ---------------- 1. VIIRS stack ----------------
var v21 = ee.ImageCollection('NOAA/VIIRS/DNB/ANNUAL_V21').select('average_masked');
var v22 = ee.ImageCollection('NOAA/VIIRS/DNB/ANNUAL_V22').select('average_masked');
var VPROJ = ee.Image(v22.first()).projection();
var T = VPROJ.getInfo().transform;                 // native VIIRS grid
print('VIIRS grid:', T);
var bands = [];
for (var y = 2015; y <= 2025; y++) {
  bands.push(ee.Image((y <= 2021 ? v21 : v22).filterDate(y + '-01-01', (y + 1) + '-01-01').first())
    .unmask(0).rename('y' + y).toFloat());
}
Export.image.toDrive({image: ee.Image.cat(bands), description: 'v5_viirs_2015_2025', folder: FOLDER,
  region: REGION, crs: 'EPSG:4326', crsTransform: T, maxPixels: 1e10});

// ---------------- 2. Built-up layers, 2020 ----------------
var g = ee.Image('JRC/GHSL/P2023A/GHS_BUILT_S/2020').select(['built_surface', 'built_surface_nres'])
  .reduceResolution({reducer: ee.Reducer.mean(), maxPixels: 1024}).reproject(VPROJ);
var ob = ee.ImageCollection('GOOGLE/Research/open-buildings-temporal/v1')
  .filterBounds(REGION).filterDate('2020-01-01', '2021-01-01').select('building_presence')
  .mosaic().unmask(0).reproject({crs: 'EPSG:4326', scale: 40})
  .reduceResolution({reducer: ee.Reducer.mean(), maxPixels: 1024}).reproject(VPROJ);
var built = ee.Image.cat([
  g.select('built_surface').divide(10000).rename('built_frac'),
  g.select('built_surface_nres').divide(g.select('built_surface').max(1)).rename('nres_share'),
  ob.rename('ob_frac')]).unmask(0).toFloat();
Export.image.toDrive({image: built, description: 'v5_built_2020', folder: FOLDER,
  region: REGION, crs: 'EPSG:4326', crsTransform: T, maxPixels: 1e10});

// ---------------- 3. Regency codes ----------------
Export.image.toDrive({image: ee.Image(0).toInt32().paint(adm2, 'gaul2_code').toInt32().rename('gaul2_code'),
  description: 'v5_regency_id', folder: FOLDER, region: REGION, crs: 'EPSG:4326',
  crsTransform: [T[0] / 4, 0, T[2], 0, T[4] / 4, T[5]], maxPixels: 1e10});

// ---------------- 4. Estate patches, computed only inside each site ----------------
// developed land 2024 (built or bare), slope <= 10 degrees, gaps closed at 100 m;
// greenfield sites also exclude land already built up in 2010 (GHSL).
var SITES = [
  ['NE1', 122.1551372, -2.8295432, 5, false], ['NE2', 128.0081471,  0.4761609, 5, false],
  ['NE3', 127.4210337, -1.5614331, 5, false], ['NE4', 122.419265,  -3.907537,  5, false],
  ['NS1', 121.592935,  -4.179865,  2, true],  ['NS2', 121.378,     -2.570,     2, true],
  ['NS3', 128.285273,   0.832508,  5, false], ['NS4', 121.4373,    -2.0059,    5, false],
  ['NE5', 120.0567,    -5.5633,    3, false], ['NS5', 120.2367,    -3.1328,    2, false]];
var slope = ee.Terrain.slope(ee.Image('USGS/SRTMGL1_003')).unmask(0);
var old2010 = ee.Image('JRC/GHSL/P2023A/GHS_BUILT_S/2010').select('built_surface').unmask(0).gte(500);
var patches = ee.FeatureCollection(SITES.map(function (r) {
  var zone = ee.Geometry.Point([r[1], r[2]]).buffer(r[3] * 1000, 20);
  var label = ee.ImageCollection('GOOGLE/DYNAMICWORLD/V1').filterBounds(zone)
    .filterDate('2024-01-01', '2025-01-01').select('label').mode();
  var dev = label.eq(6).or(label.eq(7)).unmask(0).and(slope.lte(10));
  if (!r[4]) dev = dev.and(old2010.not());
  var closed = dev.focalMax({radius: 100, kernelType: 'circle', units: 'meters'})
                  .focalMin({radius: 100, kernelType: 'circle', units: 'meters'});
  return closed.selfMask().toByte().rename('site').reduceToVectors({
    geometry: zone, crs: 'EPSG:4326', scale: 20, geometryType: 'polygon', eightConnected: true,
    maxPixels: 1e8, tileScale: 4})
    .map(function (f) {
      return ee.Feature(f.geometry(), {fid: r[0], legacy: r[4], area_km2: f.geometry().area(5).divide(1e6)});
    });
})).flatten();
Export.table.toDrive({collection: patches, description: 'v5_estate_patches', folder: FOLDER,
  fileFormat: 'GeoJSON', selectors: ['fid', 'legacy', 'area_km2', '.geo']});
print('Ready: start the 4 tasks in the Tasks tab.');
