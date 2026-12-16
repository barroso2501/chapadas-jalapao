/**
 * 01_lulc_por_chapada.js — Google Earth Engine (Code Editor)
 * ----------------------------------------------------------
 * Área (ha) de cada classe do MapBiomas, por ANO e por UNIDADE geomorfológica do compartimento
 * "Chapadas" do IBGE (1:250.000, v2026). Gera uma tabela longa:
 *     ano | uid | unidade | classe | area_ha
 * que serve de base para todos os indicadores de estado e dinâmica (calculados depois, em Python).
 *
 * Por que uma tabela longa e não indicadores prontos: o GEE faz só a parte pesada (somar pixels);
 * agrupamentos de classes (natural/antrópico), taxas e cronologias ficam reprodutíveis e
 * revisáveis fora do GEE, sem reprocessar 40 anos de mapas.
 *
 * COMO USAR
 *   1. Rode com TESTE = true: imprime o diagnóstico da coleção e calcula 2 anos para UMA unidade pequena
 *      (o Console do GEE tem limite de tempo; o Brasil inteiro só roda em exportação).
 *   2. Confira no Console: "Imagens por ano" deve ser 1. Se for maior, defina VERSAO (ver diagnóstico).
 *   3. Mude para TESTE = false e rode de novo: dispara a exportação de todos os anos (aba Tasks → RUN).
 */

// =========================== PARÂMETROS ===========================
var ASSET_CHAPADAS = 'projects/ee-barroso2501/assets/chapadas_brasil_ibge2026';
var ASSET_MAPBIOMAS = 'projects/mapbiomas-public/assets/brazil/lulc/v1';
var COLECAO = null;          // null = usa a coleção mais recente encontrada; ou fixe, ex.: 10
var VERSAO = null;           // null = não filtra por versão; defina se houver >1 imagem por ano
var TESTE = true;            // true = só 1º e último ano, só UNIDADE_TESTE, resultado no Console
var UNIDADE_TESTE = 'Chapadas do Distrito Federal';   // ~2.400 km²: cabe no limite do Console
var PASTA_DRIVE = 'chapadas_gee';
var TILE_SCALE = 4;          // aumente (8, 16) se der erro de memória

// =========================== 1. CHAPADAS ===========================
var chapadas = ee.FeatureCollection(ASSET_CHAPADAS);
// índice numérico estável por unidade (ordem alfabética), para virar valor de pixel
var nomes = ee.List(chapadas.aggregate_array('unidade').distinct().sort());
chapadas = chapadas.map(function (f) {
  return f.set('uid', nomes.indexOf(f.get('unidade')));
});
print('Unidades de chapada:', nomes.size(), nomes);

// raster das unidades: cada pixel recebe o uid da unidade cujo polígono contém seu centro
var uidImg = chapadas.reduceToImage(['uid'], ee.Reducer.first()).rename('uid');
var regiao = chapadas.geometry().bounds();

// =========================== 2. MAPBIOMAS ===========================
var mb = ee.ImageCollection(ASSET_MAPBIOMAS);
print('Propriedades de uma imagem MapBiomas:', mb.first().propertyNames());
print('Coleções disponíveis (collection_id):', mb.aggregate_array('collection_id').distinct());

var colecao = COLECAO === null ? ee.Number(mb.aggregate_max('collection_id')) : ee.Number(COLECAO);
var mbc = mb.filter(ee.Filter.eq('collection_id', colecao));
if (VERSAO !== null) mbc = mbc.filter(ee.Filter.eq('version', VERSAO));
var anos = ee.List(mbc.aggregate_array('year').distinct().sort());
print('Coleção usada:', colecao, '— anos:', anos);

// diagnóstico: deve haver exatamente 1 imagem por ano; senão, o .first() abaixo seria arbitrário
var ultimo = anos.get(-1);
print('Imagens por ano (último ano):', mbc.filter(ee.Filter.eq('year', ultimo)).size());
print('Versões nesta coleção:', mbc.aggregate_array('version').distinct());
print('Territórios / regiões:', mbc.aggregate_array('territory').distinct(), mbc.aggregate_array('region').distinct());

var proj = mbc.first().select('classification').projection();
var areaHa = ee.Image.pixelArea().divide(1e4).rename('area_ha');

// =========================== 3. REDUÇÃO POR ANO ===========================
function porAno(ano) {
  ano = ee.Number(ano);
  var cls = mbc.filter(ee.Filter.eq('year', ano)).first().select('classification');
  // código combinado = uid*1000 + classe → um único agrupamento resolve unidade × classe
  var codigo = uidImg.multiply(1000).add(cls).rename('codigo').toInt();
  var r = areaHa.addBands(codigo).updateMask(uidImg.mask()).reduceRegion({
    reducer: ee.Reducer.sum().group({groupField: 1, groupName: 'codigo'}),
    geometry: regiao, crs: proj, scale: 30, maxPixels: 1e13, tileScale: TILE_SCALE
  });
  var grupos = ee.List(r.get('groups'));
  return ee.FeatureCollection(grupos.map(function (g) {
    g = ee.Dictionary(g);
    var cod = ee.Number(g.get('codigo'));
    var uid = cod.divide(1000).floor();
    return ee.Feature(null, {
      ano: ano, uid: uid, unidade: nomes.get(uid),
      classe: cod.mod(1000), area_ha: g.get('sum'), colecao: colecao
    });
  }));
}

if (TESTE) {
  // restringe a região e o raster de unidades a uma unidade pequena
  var sel = chapadas.filter(ee.Filter.eq('unidade', UNIDADE_TESTE));
  regiao = sel.geometry().bounds();
  uidImg = sel.reduceToImage(['uid'], ee.Reducer.first()).rename('uid');
  var anosTeste = ee.List([anos.get(0), anos.get(-1)]);
  var teste = ee.FeatureCollection(anosTeste.map(porAno)).flatten();
  print('TESTE — linhas:', teste.size());
  print('TESTE — amostra:', teste.limit(40));
  print('TESTE — área total por ano (ha):', teste.reduceColumns(ee.Reducer.sum().group(0, 'ano'), ['ano', 'area_ha']));
  print('Referência: área da unidade no IBGE ≈ 241.900 ha (Chapadas do Distrito Federal)');
} else {
  var tabela = ee.FeatureCollection(anos.map(porAno)).flatten();
  Export.table.toDrive({
    collection: tabela,
    description: 'lulc_por_chapada_unidade',
    folder: PASTA_DRIVE,
    fileNamePrefix: 'lulc_por_chapada_unidade',
    fileFormat: 'CSV',
    selectors: ['ano', 'uid', 'unidade', 'classe', 'area_ha', 'colecao']
  });
  print('Exportação criada: aba Tasks → RUN.');
}

// =========================== 4. CONFERÊNCIA VISUAL ===========================
Map.centerObject(chapadas, 5);
Map.addLayer(mbc.filter(ee.Filter.eq('year', anos.get(-1))).first().select('classification')
  .updateMask(uidImg.mask()).randomVisualizer(), {}, 'MapBiomas último ano (dentro das chapadas)');
Map.addLayer(chapadas.style({color: 'ff00ff', fillColor: '00000000', width: 1}), {}, 'Chapadas IBGE');

/*
 * O QUE PODE QUEBRAR E COMO PERCEBER
 * - Console mostra erro em 'collection_id' ou 'year': os nomes das propriedades mudaram.
 *   Veja a lista impressa em "Propriedades de uma imagem MapBiomas" e ajuste os dois filtros.
 * - "Coleções disponíveis" não inclui a 11: a Coleção 11 ainda não está nesse asset; o script usa
 *   a mais recente que houver (provavelmente 10, até 2024). Anote no relatório qual foi usada.
 * - "Imagens por ano" > 1: a coleção tem versões/territórios paralelos. Escolha a versão oficial
 *   (lista impressa) em VERSAO; sem isso, os números misturariam imagens diferentes.
 * - Teste ainda estoura o tempo: troque UNIDADE_TESTE por uma menor (ex.: 'Chapadas de Cristalina').
 * - Erro de memória ("User memory limit exceeded"): aumente TILE_SCALE para 8 ou 16.
 * - A exportação completa pode levar algumas horas (Brasil, 30 m, ~40 anos). Se falhar por tempo,
 *   divida os anos em blocos (ex.: 1985–2004 e 2005–fim) filtrando a lista `anos`.
 * - Pixels são atribuídos pela posição do centro: bordas de polígonos têm erro de ~meio pixel (15 m),
 *   irrelevante na escala 1:250.000 do IBGE.
 */
