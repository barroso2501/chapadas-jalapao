/**
 * 03_gradiente_chuva_ocidental_baiano.js — Google Earth Engine (Code Editor)
 * --------------------------------------------------------------------------
 * Testa a hipótese de Mario para o Chapadão Ocidental Baiano: um gradiente oeste→leste de redução das
 * chuvas reduz a aptidão para soja, e por isso a vegetação nativa persiste no leste, fora de APs.
 *
 * Saída (CSV longo):  faixa | tipo_faixa | modelado | dentro_ap | grupo | area_ha
 *   tipo_faixa = 'lon'  → faixas de 0,1° de longitude (oeste → leste)
 *   tipo_faixa = 'chuva'→ faixas de 50 mm de chuva média anual (normal 1991–2020, TerraClimate)
 *   grupo      = nativa | soja | outras_lavouras | pastagem | outros
 * Mais um CSV com a chuva média por faixa de longitude, para desenhar o gradiente.
 *
 * Por que as duas faixas: longitude é o que a hipótese descreve; chuva é o mecanismo proposto. Se o padrão
 * acompanhar a chuva melhor que a longitude, o mecanismo ganha suporte (sem provar causalidade — solo, relevo,
 * acesso e distância de Luís Eduardo Magalhães/Barreiras também variam no mesmo sentido).
 */

// =========================== PARÂMETROS ===========================
var ASSET_CHAPADAS = 'projects/ee-barroso2501/assets/chapadas_brasil_ibge2026';
var UNIDADE = 'Chapadão Ocidental Baiano';
var ASSET_MAPBIOMAS = 'projects/mapbiomas-public/assets/brazil/lulc/v1';
var COLECAO = 11, VERSAO = 'v1', ANO = 2025;
var PASSO_LON = 0.1, PASSO_CHUVA = 50;
var NATIVAS = [3, 4, 5, 6, 7, 49, 10, 12, 77, 11, 84, 50, 32, 29, 13];   // igual às análises em Python
var OUTRAS_LAVOURAS = [19, 20, 40, 41, 62, 36, 46, 47, 35, 48];
var TESTE = true;              // true = resultado resumido no Console (só faixas de longitude)
var PASTA_DRIVE = 'chapadas_gee';
var TILE_SCALE = 4;

// =========================== DADOS ===========================
var unidade = ee.FeatureCollection(ASSET_CHAPADAS).filter(ee.Filter.eq('unidade', UNIDADE));
unidade = unidade.map(function (f) {
  var ini = ee.String(ee.Algorithms.If(f.get('letra_simb'), f.get('letra_simb'), '-')).slice(0, 1);
  return f.set('mod', ee.Algorithms.If(ini.equals('P'), 1, ee.Algorithms.If(ini.equals('D'), 2, 3)));
});
var regiao = unidade.geometry().bounds();
var mascara = unidade.reduceToImage(['mod'], ee.Reducer.first()).rename('mod');

var cls = ee.ImageCollection(ASSET_MAPBIOMAS).filter(ee.Filter.eq('collection_id', COLECAO))
  .filter(ee.Filter.eq('version', VERSAO)).filter(ee.Filter.eq('year', ANO)).first().select('classification');
var proj = cls.projection();
// grupo: 1 nativa, 2 soja, 3 outras lavouras, 4 pastagem, 5 outros
var grupo = ee.Image(5)
  .where(cls.remap(NATIVAS, ee.List.repeat(1, NATIVAS.length), 0).eq(1), 1)
  .where(cls.eq(39), 2)
  .where(cls.remap(OUTRAS_LAVOURAS, ee.List.repeat(1, OUTRAS_LAVOURAS.length), 0).eq(1), 3)
  .where(cls.eq(15), 4).rename('grupo');

// chuva: normal 1991–2020 do TerraClimate (mm/ano) = média dos totais anuais
var pr = ee.ImageCollection('IDAHO_EPSCOR/TERRACLIMATE').filterDate('1991-01-01', '2021-01-01').select('pr');
var chuva = ee.ImageCollection(ee.List.sequence(1991, 2020).map(function (y) {
  return pr.filter(ee.Filter.calendarRange(y, y, 'year')).sum();
})).mean().rename('chuva');

// áreas protegidas (mesma regra do script 02; aqui só dentro/fora, TIs incluídas como "dentro")
var aps = ee.FeatureCollection('WCMC/WDPA/current/polygons').filter(ee.Filter.eq('ISO3', 'BRA'))
  .filter(ee.Filter.neq('STATUS', 'Proposed')).filter(ee.Filter.neq('DESIG_TYPE', 'International'))
  .filterBounds(regiao);
var dentroAp = ee.Image(0).paint(aps, 1).rename('ap');

var lon = ee.Image.pixelLonLat().select('longitude');
var faixaLon = lon.subtract(-47).divide(PASSO_LON).floor().toInt();        // 0 = -47,0 ... (oeste → leste)
var faixaChuva = chuva.divide(PASSO_CHUVA).floor().toInt();
var areaHa = ee.Image.pixelArea().divide(1e4);

function tabela(faixa, nome) {
  // código = faixa*1000 + mod*100 + ap*10 + grupo
  var cod = faixa.multiply(1000).add(mascara.multiply(100)).add(dentroAp.multiply(10)).add(grupo).toInt();
  var r = areaHa.addBands(cod).updateMask(mascara.mask()).reduceRegion({
    reducer: ee.Reducer.sum().group({groupField: 1, groupName: 'cod'}),
    geometry: regiao, crs: proj, scale: 30, maxPixels: 1e13, tileScale: TILE_SCALE});
  return ee.FeatureCollection(ee.List(r.get('groups')).map(function (g) {
    g = ee.Dictionary(g); var c = ee.Number(g.get('cod'));
    var f = c.divide(1000).floor();
    return ee.Feature(null, {
      tipo_faixa: nome,
      faixa: ee.Algorithms.If(ee.String(nome).equals('lon'), f.multiply(PASSO_LON).add(-47), f.multiply(PASSO_CHUVA)),
      modelado: c.mod(1000).divide(100).floor(), dentro_ap: c.mod(100).divide(10).floor(),
      grupo: ee.List(['', 'nativa', 'soja', 'outras_lavouras', 'pastagem', 'outros']).get(c.mod(10)),
      area_ha: g.get('sum')});
  }));
}
// chuva média por faixa de longitude (para o gráfico do gradiente)
var chuvaLon = chuva.addBands(faixaLon.rename('f')).updateMask(mascara.mask()).reduceRegion({
  reducer: ee.Reducer.mean().group({groupField: 1, groupName: 'f'}), geometry: regiao, scale: 1000, maxPixels: 1e12});
var chuvaLonFc = ee.FeatureCollection(ee.List(chuvaLon.get('groups')).map(function (g) {
  g = ee.Dictionary(g);
  return ee.Feature(null, {lon: ee.Number(g.get('f')).multiply(PASSO_LON).add(-47), chuva_mm: g.get('mean')});
}));

if (TESTE) {
  print('Chuva média anual por faixa de longitude:', chuvaLonFc);
  var t = tabela(faixaLon, 'lon');
  print('Linhas (faixas de longitude):', t.size());
  print('Área por faixa × grupo (ha):', t.reduceColumns(ee.Reducer.sum().group(1, 'grupo').group(2, 'faixa'), ['area_ha', 'grupo', 'faixa']));
} else {
  Export.table.toDrive({collection: tabela(faixaLon, 'lon').merge(tabela(faixaChuva, 'chuva')),
    description: 'gradiente_ocidental_baiano', folder: PASTA_DRIVE, fileNamePrefix: 'gradiente_ocidental_baiano',
    fileFormat: 'CSV', selectors: ['tipo_faixa', 'faixa', 'modelado', 'dentro_ap', 'grupo', 'area_ha']});
  Export.table.toDrive({collection: chuvaLonFc, description: 'chuva_por_longitude_ocidental_baiano',
    folder: PASTA_DRIVE, fileNamePrefix: 'chuva_por_longitude_ocidental_baiano', fileFormat: 'CSV',
    selectors: ['lon', 'chuva_mm']});
  print('Duas exportações criadas: aba Tasks → RUN.');
}

Map.centerObject(unidade, 7);
Map.addLayer(chuva.updateMask(mascara.mask()), {min: 800, max: 1600, palette: ['f7fbff', '6baed6', '08306b']}, 'Chuva média anual (mm)');
Map.addLayer(grupo.updateMask(mascara.mask()), {min: 1, max: 5, palette: ['1f8d49', 'f5b3c8', 'e974ed', 'edde8e', 'cccccc']}, 'Uso 2025');

/*
 * O QUE PODE QUEBRAR E COMO PERCEBER
 * - TerraClimate tem ~4 km de resolução: faixas de 0,1° (~11 km) são mais largas que o pixel de chuva, ok;
 *   faixas de chuva de 50 mm podem ficar com poucos pixels nos extremos (área pequena → proporção instável).
 * - Se o Console estourar memória no teste, aumente TILE_SCALE para 8.
 * - A longitude de referência (-47°) só define a numeração das faixas; a coluna 'faixa' já sai em graus.
 */
