/**
 * 02_areas_protegidas_chapadas.js — Google Earth Engine (Code Editor)
 * --------------------------------------------------------------------
 * Base para as hipóteses H2a e H2b (docs/hipoteses_chapadas_brasil.md).
 *
 * Exportação A — tabela longa por pixel agregado:
 *     ano | uid | unidade | modelado | cat_ap | ano_ap | classe | area_ha
 *   modelado : 1 = aplanamento (letra_simb P..), 2 = dissecação (D..), 3 = outro/sem
 *   cat_ap   : 0 = fora de AP, 1 = proteção integral, 2 = APA, 3 = outra de uso sustentável
 *              (FLONA, RESEX, RDS, ARIE, RPPN...), 4 = terra indígena, 5 = AP sem categoria reconhecida
 *   ano_ap   : ano do status da AP (0 = fora de AP, 1 = desconhecido). O ano EXATO é exportado porque a
 *              comparação de H2b é com a chegada da soja em cada chapada (calculada depois, em Python),
 *              não com um corte fixo.
 *   (onde APs se sobrepõem, vale a de maior proteção — integral > TI > uso sustentável > APA > outra —
 *    e, entre elas, a mais antiga)
 *
 * Exportação B — uma linha por área protegida que toca as chapadas:
 *   atributos do WDPA + área sobre chapada por modelado + vegetação nativa dentro e num anel de
 *   0–10 km ao redor (1º e último ano) + área de SOJA por ano num anel de 0–30 km, que permite
 *   datar a chegada da soja no entorno de cada AP (alternativa local à data por unidade).
 *
 * Fonte das APs: WDPA (WCMC/WDPA/current/polygons) — uso permitido para pesquisa não comercial.
 * ATENÇÃO: STATUS_YR é o ano do status atual, que pode não ser o da criação original.
 */

// =========================== PARÂMETROS ===========================
var ASSET_CHAPADAS = 'projects/ee-barroso2501/assets/chapadas_brasil_ibge2026';
var ASSET_MAPBIOMAS = 'projects/mapbiomas-public/assets/brazil/lulc/v1';
var COLECAO = 11, VERSAO = 'v1';
var ANOS = [1985, 1990, 1995, 2000, 2005, 2010, 2015, 2020, 2025];   // a cada 5 anos (H2 não precisa de todos)
// classes de vegetação nativa — mesma lista dos scripts 03, 04 e 05 e das análises em Python
// ATENÇÃO: até a v0.19.0 faltavam aqui as classes 7, 77 e 84. O CSV versionado (dados/gee/areas_protegidas_chapadas.csv)
// ainda é da lista antiga: só as colunas ha_nativa_* e anel_ha_nativa_* da exportação B mudam ao rodar de novo.
// A exportação A traz a classe de cada pixel e não é afetada.
var NATIVAS = [3, 4, 5, 6, 7, 49, 10, 12, 77, 11, 84, 50, 32, 29, 13];
var ANEL_M = 10000;               // largura do anel ao redor de cada AP (pressão do entorno)
var ANEL_SOJA_M = 30000;          // anel para datar a chegada da soja no entorno de cada AP
var CLASSE_SOJA = 39;
var ANOS_SOJA = ee.List.sequence(1985, 2025);   // série anual de soja no anel (Exportação B)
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
  // designações internacionais (ex.: Sítio do Patrimônio Mundial) repetem áreas nacionais já presentes
  // e entrariam como "sem categoria" (IUCN Not Applicable): excluídas
  .filter(ee.Filter.neq('DESIG_TYPE', 'International'))
  .filterBounds(regiao);

wdpa = wdpa.map(function (f) {
  var iucn = ee.String(ee.Algorithms.If(f.get('IUCN_CAT'), f.get('IUCN_CAT'), ''));
  var desig = ee.String(ee.Algorithms.If(f.get('DESIG_ENG'), f.get('DESIG_ENG'), ''));
  var desigPt = ee.String(ee.Algorithms.If(f.get('DESIG'), f.get('DESIG'), ''));
  var ehTI = desig.index('Indigenous').gte(0).or(desigPt.index('Indígena').gte(0));
  var ehAPA = desigPt.index('Proteção Ambiental').gte(0).or(desig.index('Environmental Protection').gte(0));
  var ehInt = ee.List(['Ia', 'Ib', 'II', 'III']).contains(iucn);
  var ehSust = ee.List(['IV', 'V', 'VI']).contains(iucn);
  // prioridade: integral 5 > TI 4 > outra uso sust. 3 > APA 2 > outra 1  (APA testada antes de ehSust)
  var prio = ee.Number(ee.Algorithms.If(ehInt, 5, ee.Algorithms.If(ehTI, 4,
             ee.Algorithms.If(ehAPA, 2, ee.Algorithms.If(ehSust, 3, 1)))));
  var yr = ee.Number(ee.Algorithms.If(f.get('STATUS_YR'), f.get('STATUS_YR'), 0));
  var ano = ee.Number(ee.Algorithms.If(yr.gt(1800), yr, 9999));        // 9999 = desconhecido
  // chave: maior prioridade vence; empate → ano mais antigo vence
  return f.set({prio: prio, ano_ap: ano, chave: prio.multiply(10000).add(ee.Number(9999).subtract(ano))});
});
var chave = wdpa.reduceToImage(['chave'], ee.Reducer.max()).unmask(0);
var prioImg = chave.divide(10000).floor();
var anoImg = ee.Image(9999).subtract(chave.mod(10000));
// prio → cat_ap: 5→1 integral, 2→2 APA, 3→3 outra uso sust., 4→4 TI, 1→5 sem categoria
var catImg = prioImg.remap([0, 5, 2, 3, 4, 1], [0, 1, 2, 3, 4, 5]).rename('cat');
// ano codificado: 0 = fora de AP, 1 = desconhecido, ano − 1899 (1900 → 1 evitado: anos < 1901 viram 2)
var anoCod = ee.Image(0)
  .where(prioImg.gt(0).and(anoImg.lt(9999)), anoImg.subtract(1899).max(2))
  .where(prioImg.gt(0).and(anoImg.eq(9999)), 1).rename('anocod');

// =========================== 3. MAPBIOMAS ===========================
var mbc = ee.ImageCollection(ASSET_MAPBIOMAS)
  .filter(ee.Filter.eq('collection_id', COLECAO)).filter(ee.Filter.eq('version', VERSAO));
var proj = mbc.first().select('classification').projection();
var areaHa = ee.Image.pixelArea().divide(1e4).rename('area_ha');
function classif(ano) { return mbc.filter(ee.Filter.eq('year', ano)).first().select('classification'); }

// Exportação A: código = uid*1e7 + mod*1e6 + cat*1e5 + anocod*100 + classe   (máx. ~4,1e8 < 2^31)
function porAno(ano) {
  ano = ee.Number(ano);
  var codigo = uidImg.multiply(1e7).add(modImg.multiply(1e6)).add(catImg.multiply(1e5))
    .add(anoCod.multiply(100)).add(classif(ano)).rename('codigo').toInt();
  var r = areaHa.addBands(codigo).updateMask(uidImg.mask()).reduceRegion({
    reducer: ee.Reducer.sum().group({groupField: 1, groupName: 'codigo'}),
    geometry: regiao, crs: proj, scale: 30, maxPixels: 1e13, tileScale: TILE_SCALE
  });
  return ee.FeatureCollection(ee.List(r.get('groups')).map(function (g) {
    g = ee.Dictionary(g);
    var c = ee.Number(g.get('codigo'));
    var uid = c.divide(1e7).floor();
    var anocod = c.mod(1e5).divide(100).floor();
    var anoAp = ee.Number(ee.Algorithms.If(anocod.lte(1), anocod, anocod.add(1899)));  // 0, 1 ou o ano
    return ee.Feature(null, {
      ano: ano, uid: uid, unidade: nomes.get(uid),
      modelado: c.mod(1e7).divide(1e6).floor(), cat_ap: c.mod(1e6).divide(1e5).floor(),
      ano_ap: anoAp, classe: c.mod(100), area_ha: g.get('sum')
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
// soja por ano: uma banda por ano (soja_1985 ... soja_2025), em ha
var bandasSoja = ee.ImageCollection(ANOS_SOJA.map(function (a) {
  return areaHa.multiply(classif(a).eq(CLASSE_SOJA)).rename(ee.String('soja_').cat(ee.Number(a).format('%d')));
})).toBands().regexpRename('^[0-9]+_', '');
var colunasSoja = ANOS_SOJA.map(function (a) { return ee.String('anel30_soja_').cat(ee.Number(a).format('%d')); });

function porAP(apFc) {
  var dentro = bandasAP.reduceRegions({collection: apFc, reducer: ee.Reducer.sum(), crs: proj, scale: 30, tileScale: TILE_SCALE});
  return dentro.map(function (f) {
    var g = f.geometry();
    var anel = g.buffer(ANEL_M, 100).difference(g, 100);
    var s = bandasAnel.reduceRegion({reducer: ee.Reducer.sum(), geometry: anel, crs: proj, scale: 30,
                                     maxPixels: 1e12, tileScale: TILE_SCALE});
    var anel30 = g.buffer(ANEL_SOJA_M, 100).difference(g, 100);
    var sj = bandasSoja.reduceRegion({reducer: ee.Reducer.sum(), geometry: anel30, crs: proj, scale: 30,
                                      maxPixels: 1e12, tileScale: TILE_SCALE});
    var anel30area = areaHa.reduceRegion({reducer: ee.Reducer.sum(), geometry: anel30, crs: proj, scale: 30,
                                          maxPixels: 1e12, tileScale: TILE_SCALE}).get('area_ha');
    sj = sj.rename(sj.keys(), sj.keys().map(function (k) { return ee.String('anel30_').cat(k); }));
    return f.set(s).set(sj).set('anel30_ha_total', anel30area).setGeometry(null);
  });
}
var colunasAP = ['WDPAID', 'NAME', 'DESIG', 'DESIG_ENG', 'IUCN_CAT', 'STATUS', 'STATUS_YR', 'GOV_TYPE',
  'GIS_AREA', 'prio', 'ano_ap', 'ha_chapada_aplanamento', 'ha_chapada_disseccao', 'ha_chapada_outro',
  'ha_total', 'ha_nativa_' + ano0, 'ha_nativa_' + anoN, 'anel_ha_total', 'anel_ha_nativa_' + ano0,
  'anel_ha_nativa_' + anoN, 'anel30_ha_total'];
var colunasAPtodas = ee.List(colunasAP).cat(colunasSoja);

// =========================== 4. EXECUÇÃO ===========================
// Filtro espacial leve: as 2.984 geometrias originais das chapadas são detalhadas demais para um
// "toca/não toca" interativo (estoura a memória). Usa versões simplificadas (tolerância 1 km) só para
// SELECIONAR as APs candidatas; a área exata sobre chapada vem do raster (ha_chapada_*), e APs com
// ha_chapada_* = 0 são descartadas depois, em Python.
var chapadasSimpl = chapadas.map(function (f) { return f.simplify(1000); });
var apsChapada = wdpa.filterBounds(chapadasSimpl.geometry(1000));
print('APs (WDPA) que tocam as chapadas:', apsChapada.size());
print('Designações (DESIG_ENG):', apsChapada.aggregate_histogram('DESIG_ENG'));
print('Categorias IUCN:', apsChapada.aggregate_histogram('IUCN_CAT'));
print('Designações em português (DESIG):', apsChapada.aggregate_histogram('DESIG'));
print('APs que tocam as chapadas (nome, designação, ano):',
  apsChapada.sort('STATUS_YR').reduceColumns(ee.Reducer.toList(3), ['NAME', 'DESIG', 'STATUS_YR']));

if (TESTE) {
  var sel = chapadas.filter(ee.Filter.eq('unidade', UNIDADE_TESTE));
  regiao = sel.geometry().bounds();
  uidImg = sel.reduceToImage(['uid'], ee.Reducer.first()).rename('uid');
  var t = ee.FeatureCollection(ee.List([ano0, anoN]).map(porAno)).flatten();
  print('TESTE A — linhas:', t.size());
  print('TESTE A — área por ano × categoria de AP (ha):',
        t.reduceColumns(ee.Reducer.sum().group(1, 'cat_ap').group(2, 'ano'), ['area_ha', 'cat_ap', 'ano']));
  print('TESTE A — anos de AP encontrados:', t.aggregate_array('ano_ap').distinct().sort());
  var apTeste = wdpa.filterBounds(sel).limit(2);
  print('TESTE B — até 2 APs da unidade de teste:', porAP(apTeste).select(colunasAPtodas));
} else {
  Export.table.toDrive({
    collection: ee.FeatureCollection(ee.List(ANOS).map(porAno)).flatten(),
    description: 'lulc_chapada_modelado_ap', folder: PASTA_DRIVE, fileNamePrefix: 'lulc_chapada_modelado_ap',
    fileFormat: 'CSV',
    selectors: ['ano', 'uid', 'unidade', 'modelado', 'cat_ap', 'ano_ap', 'classe', 'area_ha']
  });
  Export.table.toDrive({
    collection: porAP(apsChapada), description: 'areas_protegidas_chapadas', folder: PASTA_DRIVE,
    fileNamePrefix: 'areas_protegidas_chapadas', fileFormat: 'CSV', selectors: colunasAPtodas.getInfo()
  });
  print('Duas exportações criadas: aba Tasks → RUN em cada uma.');
}

Map.centerObject(chapadas, 5);
Map.addLayer(catImg.updateMask(catImg.gt(0)), {min: 1, max: 5, palette: ['1a9850', 'fdae61', 'fee08b', 'd73027', '999999']}, 'Categoria de AP');
Map.addLayer(anoImg.updateMask(prioImg.gt(0).and(anoImg.lt(9999))), {min: 1960, max: 2020, palette: ['440154', '31688e', '35b779', 'fde725']}, 'Ano da AP', false);
Map.addLayer(chapadas.style({color: 'ff00ff', fillColor: '00000000', width: 1}), {}, 'Chapadas IBGE');

/*
 * O QUE PODE QUEBRAR E COMO PERCEBER
 * - "Designações" sem nenhuma com "Indigenous"/"Indígena": o WDPA não traz as TIs com esse rótulo. Veja os
 *   histogramas impressos e ajuste a regra ehTI (ou suba as TIs da FUNAI como asset).
 * - APAs não reconhecidas: confira no histograma DESIG o texto exato ("Área de Proteção Ambiental"?) e
 *   ajuste ehAPA. APA não identificada cairia em "outra de uso sustentável" (IUCN V).
 * - "User memory limit exceeded" nos diagnósticos: aumente a tolerância de simplify (ex.: 3000) ou
 *   rode os diagnósticos sobre `wdpa` (seleção só por retângulo envolvente).
 * - Exportação B com a série de soja (41 bandas × 2 anéis por AP) é a parte mais lenta. Se falhar, reduza
 *   ANOS_SOJA a cada 2 anos ou exporte as APs em blocos.
 * - Muitas APs com IUCN "Not Reported": caem em cat_ap = 4. Confira no histograma; se forem numerosas,
 *   a classificação deve passar a usar DESIG (texto em português) em vez de IUCN_CAT.
 * - NATIVAS: a legenda da Coleção 11 pode ter classes novas. Confira antes da exportação final.
 * - Exportação B lenta ou com erro: os anéis são o passo caro. Reduza ANEL_M ou exporte por blocos
 *   (filtre apsChapada por IUCN_CAT, por exemplo).
 * - "STATUS_YR" = ano do status atual: UCs recategorizadas aparecem com data recente. Conferir as UCs-chave
 *   de H2b no CNUC antes de concluir.
 */
