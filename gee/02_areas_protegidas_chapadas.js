/**
 * 02_areas_protegidas_chapadas.js — Google Earth Engine (Code Editor)
 * --------------------------------------------------------------------
 * Base para as hipóteses H2a e H2b (docs/hipoteses_chapadas_brasil.md).
 *
 * Exportação A — tabela longa por pixel agregado:
 *     ano | uid | unidade | modelado | cat_ap | periodo_ap | classe | area_ha
 *   modelado  : 1 = aplanamento (letra_simb P..), 2 = dissecação (D..), 3 = outro/sem
 *   cat_ap    : 0 = fora de AP, 1 = proteção integral, 2 = uso sustentável, 3 = terra indígena,
 *               4 = AP sem categoria IUCN reconhecida
 *   periodo_ap: 0 = fora de AP, 1 = até 1975, 2 = 1976–1999, 3 = 2000 em diante, 4 = ano desconhecido
 *   (onde APs se sobrepõem, vale a de maior proteção — integral > TI > uso sustentável > outra —
 *    e, entre elas, a mais antiga)
 *
 * Exportação B — uma linha por área protegida que toca as chapadas:
 *   atributos do WDPA + área sobre chapada por modelado + vegetação nativa dentro e num anel de
 *   0–10 km ao redor, no primeiro e no último ano. É a base dos estudos de caso de H2b.
 *
 * Fonte das APs: WDPA (WCMC/WDPA/current/polygons) — uso permitido para pesquisa não comercial.
 * ATENÇÃO: STATUS_YR é o ano do status atual, que pode não ser o da criação original.
 */

// =========================== PARÂMETROS ===========================
var ASSET_CHAPADAS = 'projects/ee-barroso2501/assets/chapadas_brasil_ibge2026';
var ASSET_MAPBIOMAS = 'projects/mapbiomas-public/assets/brazil/lulc/v1';
var COLECAO = 11, VERSAO = 'v1';
var ANOS = [1985, 1990, 1995, 2000, 2005, 2010, 2015, 2020, 2025];   // a cada 5 anos (H2 não precisa de todos)
// classes de vegetação nativa — CONFERIR com a legenda da Coleção 11 antes da exportação final
var NATIVAS = [3, 4, 5, 6, 49, 11, 12, 32, 29, 50, 13];
var ANEL_M = 10000;               // largura do anel ao redor de cada AP (pressão do entorno)
var TESTE = true;                 // true = diagnóstico + 2 anos numa unidade pequena, no Console
var UNIDADE_TESTE = 'Chapadas do Distrito Federal';
var PASTA_DRIVE = 'chapadas_gee';
var TILE_SCALE = 4;

// =========================== 1. CHAPADAS e MODELADO ===========================
var chapadas = ee.FeatureCollection(ASSET_CHAPADAS);
var nomes = ee.List(chapadas.aggregate_array('unidade').distinct().sort());
chapadas = chapadas.map(function (f) {
  var letra = ee.String(ee.Algorithms.If(f.get('letra_simb'), f.get('letra_simb'), '-'));
  var ini = letra.slice(0, 1);
  var mod = ee.Algorithms.If(ini.equals('P'), 1, ee.Algorithms.If(ini.equals('D'), 2, 3));
  return f.set({uid: nomes.indexOf(f.get('unidade')), mod: mod});
});
var uidImg = chapadas.reduceToImage(['uid'], ee.Reducer.first()).rename('uid');
var modImg = chapadas.reduceToImage(['mod'], ee.Reducer.first()).rename('mod');
var regiao = chapadas.geometry().bounds();

// =========================== 2. ÁREAS PROTEGIDAS (WDPA) ===========================
var wdpa = ee.FeatureCollection('WCMC/WDPA/current/polygons')
  .filter(ee.Filter.eq('ISO3', 'BRA'))
  .filter(ee.Filter.neq('STATUS', 'Proposed'))
  .filterBounds(regiao);

wdpa = wdpa.map(function (f) {
  var iucn = ee.String(ee.Algorithms.If(f.get('IUCN_CAT'), f.get('IUCN_CAT'), ''));
  var desig = ee.String(ee.Algorithms.If(f.get('DESIG_ENG'), f.get('DESIG_ENG'), ''));
  var ehTI = desig.index('Indigenous').gte(0);
  var ehInt = ee.List(['Ia', 'Ib', 'II', 'III']).contains(iucn);
  var ehSust = ee.List(['IV', 'V', 'VI']).contains(iucn);
  // prioridade: integral 4 > TI 3 > uso sustentável 2 > outra 1
  var prio = ee.Number(ee.Algorithms.If(ehInt, 4, ee.Algorithms.If(ehTI, 3, ee.Algorithms.If(ehSust, 2, 1))));
  var yr = ee.Number(ee.Algorithms.If(f.get('STATUS_YR'), f.get('STATUS_YR'), 0));
  var ano = ee.Number(ee.Algorithms.If(yr.gt(1800), yr, 9999));        // 9999 = desconhecido
  // chave: maior prioridade vence; empate → ano mais antigo vence
  return f.set({prio: prio, ano_ap: ano, chave: prio.multiply(10000).add(ee.Number(9999).subtract(ano))});
});
var chave = wdpa.reduceToImage(['chave'], ee.Reducer.max()).unmask(0);
var prioImg = chave.divide(10000).floor();
var anoImg = ee.Image(9999).subtract(chave.mod(10000));
var catImg = prioImg.remap([0, 4, 3, 2, 1], [0, 1, 3, 2, 4]).rename('cat');
var perImg = ee.Image(0)
  .where(prioImg.gt(0).and(anoImg.lte(1975)), 1)
  .where(prioImg.gt(0).and(anoImg.gt(1975)).and(anoImg.lte(1999)), 2)
  .where(prioImg.gt(0).and(anoImg.gt(1999)).and(anoImg.lt(9999)), 3)
  .where(prioImg.gt(0).and(anoImg.eq(9999)), 4).rename('per');

// =========================== 3. MAPBIOMAS ===========================
var mbc = ee.ImageCollection(ASSET_MAPBIOMAS)
  .filter(ee.Filter.eq('collection_id', COLECAO)).filter(ee.Filter.eq('version', VERSAO));
var proj = mbc.first().select('classification').projection();
var areaHa = ee.Image.pixelArea().divide(1e4).rename('area_ha');
function classif(ano) { return mbc.filter(ee.Filter.eq('year', ano)).first().select('classification'); }

// Exportação A: código = uid*100000 + mod*10000 + cat*1000 + per*100 + classe
function porAno(ano) {
  ano = ee.Number(ano);
  var codigo = uidImg.multiply(100000).add(modImg.multiply(10000)).add(catImg.multiply(1000))
    .add(perImg.multiply(100)).add(classif(ano)).rename('codigo').toInt();
  var r = areaHa.addBands(codigo).updateMask(uidImg.mask()).reduceRegion({
    reducer: ee.Reducer.sum().group({groupField: 1, groupName: 'codigo'}),
    geometry: regiao, crs: proj, scale: 30, maxPixels: 1e13, tileScale: TILE_SCALE
  });
  return ee.FeatureCollection(ee.List(r.get('groups')).map(function (g) {
    g = ee.Dictionary(g);
    var c = ee.Number(g.get('codigo'));
    var uid = c.divide(100000).floor();
    return ee.Feature(null, {
      ano: ano, uid: uid, unidade: nomes.get(uid),
      modelado: c.mod(100000).divide(10000).floor(), cat_ap: c.mod(10000).divide(1000).floor(),
      periodo_ap: c.mod(1000).divide(100).floor(), classe: c.mod(100), area_ha: g.get('sum')
    });
  }));
}

// Exportação B: por AP — área sobre chapada por modelado + nativa dentro e no anel (1º e último ano)
var ano0 = ANOS[0], anoN = ANOS[ANOS.length - 1];
var nat0 = classif(ano0).remap(NATIVAS, ee.List.repeat(1, NATIVAS.length), 0);
var natN = classif(anoN).remap(NATIVAS, ee.List.repeat(1, NATIVAS.length), 0);
var emChapada = uidImg.mask().gt(0);
var bandasAP = ee.Image.cat([
  areaHa.updateMask(emChapada.and(modImg.eq(1))).rename('ha_chapada_aplanamento'),
  areaHa.updateMask(emChapada.and(modImg.eq(2))).rename('ha_chapada_disseccao'),
  areaHa.updateMask(emChapada.and(modImg.eq(3))).rename('ha_chapada_outro'),
  areaHa.rename('ha_total'),
  areaHa.multiply(nat0).rename('ha_nativa_' + ano0),
  areaHa.multiply(natN).rename('ha_nativa_' + anoN)
]);
var bandasAnel = ee.Image.cat([
  areaHa.rename('anel_ha_total'),
  areaHa.multiply(nat0).rename('anel_ha_nativa_' + ano0),
  areaHa.multiply(natN).rename('anel_ha_nativa_' + anoN)
]);
function porAP(apFc) {
  var dentro = bandasAP.reduceRegions({collection: apFc, reducer: ee.Reducer.sum(), crs: proj, scale: 30, tileScale: TILE_SCALE});
  return dentro.map(function (f) {
    var g = f.geometry();
    var anel = g.buffer(ANEL_M, 100).difference(g, 100);
    var s = bandasAnel.reduceRegion({reducer: ee.Reducer.sum(), geometry: anel, crs: proj, scale: 30,
                                     maxPixels: 1e12, tileScale: TILE_SCALE});
    return f.set(s).setGeometry(null);
  });
}
var colunasAP = ['WDPAID', 'NAME', 'DESIG', 'DESIG_ENG', 'IUCN_CAT', 'STATUS', 'STATUS_YR', 'GOV_TYPE',
  'GIS_AREA', 'prio', 'ano_ap', 'ha_chapada_aplanamento', 'ha_chapada_disseccao', 'ha_chapada_outro',
  'ha_total', 'ha_nativa_' + ano0, 'ha_nativa_' + anoN, 'anel_ha_total', 'anel_ha_nativa_' + ano0,
  'anel_ha_nativa_' + anoN];

// =========================== 4. EXECUÇÃO ===========================
var apsChapada = wdpa.filterBounds(chapadas);
print('APs (WDPA) que tocam as chapadas:', apsChapada.size());
print('Designações (DESIG_ENG):', apsChapada.aggregate_histogram('DESIG_ENG'));
print('Categorias IUCN:', apsChapada.aggregate_histogram('IUCN_CAT'));
print('APs com status até 1975:', apsChapada.filter(ee.Filter.and(ee.Filter.gt('STATUS_YR', 0), ee.Filter.lte('STATUS_YR', 1975)))
  .reduceColumns(ee.Reducer.toList(3), ['NAME', 'DESIG', 'STATUS_YR']));

if (TESTE) {
  var sel = chapadas.filter(ee.Filter.eq('unidade', UNIDADE_TESTE));
  regiao = sel.geometry().bounds();
  uidImg = sel.reduceToImage(['uid'], ee.Reducer.first()).rename('uid');
  var t = ee.FeatureCollection(ee.List([ano0, anoN]).map(porAno)).flatten();
  print('TESTE A — linhas:', t.size());
  print('TESTE A — área por ano × categoria de AP (ha):',
        t.reduceColumns(ee.Reducer.sum().group(1, 'cat_ap').group(2, 'ano'), ['area_ha', 'cat_ap', 'ano']));
  var apTeste = wdpa.filterBounds(sel).limit(3);
  print('TESTE B — até 3 APs da unidade de teste:', porAP(apTeste).select(colunasAP));
} else {
  Export.table.toDrive({
    collection: ee.FeatureCollection(ee.List(ANOS).map(porAno)).flatten(),
    description: 'lulc_chapada_modelado_ap', folder: PASTA_DRIVE, fileNamePrefix: 'lulc_chapada_modelado_ap',
    fileFormat: 'CSV',
    selectors: ['ano', 'uid', 'unidade', 'modelado', 'cat_ap', 'periodo_ap', 'classe', 'area_ha']
  });
  Export.table.toDrive({
    collection: porAP(apsChapada), description: 'areas_protegidas_chapadas', folder: PASTA_DRIVE,
    fileNamePrefix: 'areas_protegidas_chapadas', fileFormat: 'CSV', selectors: colunasAP
  });
  print('Duas exportações criadas: aba Tasks → RUN em cada uma.');
}

Map.centerObject(chapadas, 5);
Map.addLayer(catImg.updateMask(catImg.gt(0)), {min: 1, max: 4, palette: ['1a9850', 'fee08b', 'd73027', '999999']}, 'Categoria de AP');
Map.addLayer(perImg.updateMask(perImg.gt(0)), {min: 1, max: 4, palette: ['440154', '31688e', '35b779', 'cccccc']}, 'Período de criação', false);
Map.addLayer(chapadas.style({color: 'ff00ff', fillColor: '00000000', width: 1}), {}, 'Chapadas IBGE');

/*
 * O QUE PODE QUEBRAR E COMO PERCEBER
 * - "Designações" sem nenhuma com "Indigenous": o WDPA não traz as TIs com esse rótulo. Veja o histograma
 *   impresso e ajuste a regra ehTI (ou suba as TIs da FUNAI como asset).
 * - Muitas APs com IUCN "Not Reported": caem em cat_ap = 4. Confira no histograma; se forem numerosas,
 *   a classificação deve passar a usar DESIG (texto em português) em vez de IUCN_CAT.
 * - NATIVAS: a legenda da Coleção 11 pode ter classes novas. Confira antes da exportação final.
 * - Exportação B lenta ou com erro: os anéis são o passo caro. Reduza ANEL_M ou exporte por blocos
 *   (filtre apsChapada por IUCN_CAT, por exemplo).
 * - "STATUS_YR" = ano do status atual: UCs recategorizadas aparecem com data recente. Conferir as UCs-chave
 *   de H2b no CNUC antes de concluir.
 */
