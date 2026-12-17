/**
 * 04_grade_atlas_chapadas.js — Google Earth Engine (Code Editor)
 * --------------------------------------------------------------
 * Grade nacional (~1 km) para o mapa de linhas de crista do Atlas das Chapadas.
 * Um único GeoTIFF multibanda (Int16), na área das chapadas + margem:
 *
 *   elev        altitude média (m) — Copernicus GLO-30 agregado a ~1 km
 *   uid         unidade de chapada IBGE (0–40; −1 fora de chapada) — moda
 *   modelado    1 aplanamento, 2 dissecação, 3 outro, 0 fora — moda
 *   cat_ap      0 fora, 1 integral, 2 APA, 3 outra uso sust., 4 TI — moda (mesma regra do script 02)
 *   nat1985     % de vegetação nativa em 1985 (0–100)
 *   nat2025     % de vegetação nativa em 2025
 *   soja2025    % de soja em 2025
 *   silv2025    % de silvicultura em 2025
 *   past2025    % de pastagem em 2025
 *
 * As frações vêm da média dos pixels de 30 m dentro de cada célula (reduceResolution), não de um pixel só.
 */

// =========================== PARÂMETROS ===========================
var ASSET_CHAPADAS = 'projects/ee-barroso2501/assets/chapadas_brasil_ibge2026';
var ASSET_MAPBIOMAS = 'projects/mapbiomas-public/assets/brazil/lulc/v1';
var COLECAO = 11, VERSAO = 'v1';
var GRAU = 0.01;                      // tamanho da célula (~1,1 km)
var MARGEM_GRAUS = 0.5;
var NATIVAS = [3, 4, 5, 6, 7, 49, 10, 12, 77, 11, 84, 50, 32, 29, 13];
var PASTA_DRIVE = 'chapadas_gee';

// =========================== REGIÃO E GRADE ===========================
var chapadas = ee.FeatureCollection(ASSET_CHAPADAS);
var nomes = ee.List(chapadas.aggregate_array('unidade').distinct().sort());
chapadas = chapadas.map(function (f) {
  var ini = ee.String(ee.Algorithms.If(f.get('letra_simb'), f.get('letra_simb'), '-')).slice(0, 1);
  return f.set({uid: nomes.indexOf(f.get('unidade')),
                mod: ee.Algorithms.If(ini.equals('P'), 1, ee.Algorithms.If(ini.equals('D'), 2, 3))});
});
var b = ee.List(chapadas.geometry().bounds().coordinates().get(0));
var xs = b.map(function (p) { return ee.List(p).get(0); }), ys = b.map(function (p) { return ee.List(p).get(1); });
var regiao = ee.Geometry.Rectangle([
  ee.Number(xs.reduce(ee.Reducer.min())).subtract(MARGEM_GRAUS).floor(),
  ee.Number(ys.reduce(ee.Reducer.min())).subtract(MARGEM_GRAUS).floor(),
  ee.Number(xs.reduce(ee.Reducer.max())).add(MARGEM_GRAUS).ceil(),
  ee.Number(ys.reduce(ee.Reducer.max())).add(MARGEM_GRAUS).ceil()], 'EPSG:4326', false);
var grade = ee.Projection('EPSG:4326').scale(GRAU, GRAU);

function media(img) {   // média dos pixels finos dentro de cada célula da grade
  return img.reduceResolution({reducer: ee.Reducer.mean(), maxPixels: 65535}).reproject(grade);
}
function moda(img) {
  return img.reduceResolution({reducer: ee.Reducer.mode(), maxPixels: 65535}).reproject(grade);
}

// =========================== CAMADAS ===========================
var dem = ee.ImageCollection('COPERNICUS/DEM/GLO30').select('DEM').mosaic()
  .setDefaultProjection('EPSG:4326', null, 30);
var elev = media(dem).rename('elev');

var proj30 = ee.ImageCollection(ASSET_MAPBIOMAS).first().projection();
var uid = chapadas.reduceToImage(['uid'], ee.Reducer.first()).reproject(proj30);
var mod = chapadas.reduceToImage(['mod'], ee.Reducer.first()).reproject(proj30);
var uidG = moda(uid).unmask(-1).rename('uid');
var modG = moda(mod).unmask(0).rename('modelado');

var wdpa = ee.FeatureCollection('WCMC/WDPA/current/polygons').filter(ee.Filter.eq('ISO3', 'BRA'))
  .filter(ee.Filter.neq('STATUS', 'Proposed')).filter(ee.Filter.neq('DESIG_TYPE', 'International'))
  .filterBounds(regiao).map(function (f) {
    var iucn = ee.String(ee.Algorithms.If(f.get('IUCN_CAT'), f.get('IUCN_CAT'), ''));
    var de = ee.String(ee.Algorithms.If(f.get('DESIG_ENG'), f.get('DESIG_ENG'), ''));
    var dp = ee.String(ee.Algorithms.If(f.get('DESIG'), f.get('DESIG'), ''));
    var ti = de.index('Indigenous').gte(0).or(dp.index('Indígena').gte(0));
    var apa = dp.index('Proteção Ambiental').gte(0).or(de.index('Environmental Protection').gte(0));
    var integ = ee.List(['Ia', 'Ib', 'II', 'III']).contains(iucn);
    // prioridade de sobreposição: integral 5 > TI 4 > outra 3 > APA 2
    var prio = ee.Algorithms.If(integ, 5, ee.Algorithms.If(ti, 4, ee.Algorithms.If(apa, 2, 3)));
    return f.set('prio', prio);
  });
var prio = wdpa.reduceToImage(['prio'], ee.Reducer.max()).unmask(0).reproject(proj30);
var catAp = moda(prio.remap([0, 5, 2, 3, 4], [0, 1, 2, 3, 4])).rename('cat_ap');

var mb = ee.ImageCollection(ASSET_MAPBIOMAS).filter(ee.Filter.eq('collection_id', COLECAO))
  .filter(ee.Filter.eq('version', VERSAO));
function cls(ano) { return mb.filter(ee.Filter.eq('year', ano)).first().select('classification'); }
function pct(img, nome) { return media(img.multiply(100)).round().rename(nome); }
var nat = function (c) { return c.remap(NATIVAS, ee.List.repeat(1, NATIVAS.length), 0); };
var c85 = cls(1985), c25 = cls(2025);

var grade_atlas = ee.Image.cat([
  elev, uidG, modG, catAp,
  pct(nat(c85), 'nat1985'), pct(nat(c25), 'nat2025'),
  pct(c25.eq(39), 'soja2025'), pct(c25.eq(9), 'silv2025'), pct(c25.eq(15), 'past2025')
]).toInt16().clip(regiao);

print('Região (graus):', regiao.bounds());
print('Unidades (uid → nome):', nomes);
Map.centerObject(regiao, 5);
Map.addLayer(grade_atlas.select('elev'), {min: 0, max: 1200}, 'Altitude ~1 km');
Map.addLayer(grade_atlas.select('nat2025').updateMask(grade_atlas.select('uid').gte(0)), {min: 0, max: 100, palette: ['f47230', 'ffffbf', '1a9850']}, '% nativa 2025 nas chapadas');

Export.image.toDrive({
  image: grade_atlas, description: 'grade_atlas_chapadas', folder: PASTA_DRIVE,
  fileNamePrefix: 'grade_atlas_chapadas', region: regiao, crs: 'EPSG:4326',
  crsTransform: [GRAU, 0, -180, 0, -GRAU, 90], maxPixels: 1e10,
  formatOptions: {cloudOptimized: true}
});
print('Exportação criada: aba Tasks → RUN. Arquivo ~ dezenas de MB.');

/*
 * O QUE PODE QUEBRAR E COMO PERCEBER
 * - "Too many input pixels per output pixel": reduza GRAU para 0.008 ou aumente maxPixels (≤ 65535 é o teto
 *   de reduceResolution; 0,01° em 30 m ≈ 1.200 pixels, bem abaixo).
 * - A exportação pode levar de 30 min a algumas horas (média de 41 anos não: só 1985 e 2025, ok).
 * - Moda em células de borda: unidade/modelado/AP de cada célula é o valor mais frequente nos pixels de 30 m;
 *   bordas finas podem sumir a 1 km — esperado nessa escala de visualização.
 * - Os nomes das unidades seguem a ordem alfabética impressa no Console (uid), igual aos scripts 01–02.
 */
