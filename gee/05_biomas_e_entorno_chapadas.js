/**
 * 05_biomas_e_entorno_chapadas.js — Google Earth Engine (Code Editor)
 * -------------------------------------------------------------------
 * Contexto de bioma e linha de base do entorno para cada unidade de chapada (Atlas, ficha e tabela).
 *
 * Para cada uma das 41 unidades, e para cada bioma IBGE, mede:
 *   zona = 'chapada'  pixels da própria unidade
 *   zona = 'anel'     pixels a até ANEL_M da unidade que NÃO são chapada (de nenhuma unidade)
 * e em cada zona × bioma: área total, vegetação nativa em 1985 e em 2025 (ha).
 *
 * Saída (Google Drive, pasta PASTA_DRIVE): biomas_entorno_chapadas.csv
 *   uid | unidade | zona | bioma | area_ha | nat1985_ha | nat2025_ha
 *
 * Decisões
 * - Anel de 10 km: mesmo raio do entorno usado para as áreas protegidas (script 02).
 * - Pixels de outras chapadas ficam fora do anel: a linha de base é o "não chapada" do entorno.
 * - Mar e fora do Brasil não entram (MapBiomas sem dado = máscara).
 * - Vegetação nativa = mesma lista NATIVAS dos scripts 03/04 e das análises em Python.
 */

// =========================== PARÂMETROS ===========================
var ASSET_CHAPADAS = 'projects/ee-barroso2501/assets/chapadas_brasil_ibge2026';
var ASSET_MAPBIOMAS = 'projects/mapbiomas-public/assets/brazil/lulc/v1';
var COLECAO = 11, VERSAO = 'v1';
// Biomas IBGE 1:250.000 (2019). Se der erro de acesso neste asset, suba o shapefile do IBGE
// ("Biomas 1:250.000", lm_bioma_250) como asset seu e troque o caminho abaixo.
var ASSET_BIOMAS = 'projects/mapbiomas-workspace/AUXILIAR/biomas_IBGE_250mil';
var CAMPO_BIOMA = 'Bioma';            // nome do campo com o nome do bioma no asset acima
var ANEL_M = 10000;
var SIMPLIFICA_M = 500;               // simplificação das unidades antes do buffer (memória)
var NATIVAS = [3, 4, 5, 6, 7, 49, 10, 12, 77, 11, 84, 50, 32, 29, 13];
var ANO0 = 1985, ANON = 2025;
var PASTA_DRIVE = 'chapadas_gee';
var TESTE = false;                    // true: roda só uma unidade pequena e imprime no console

// =========================== DADOS ===========================
var chapadas = ee.FeatureCollection(ASSET_CHAPADAS);
var nomes = ee.List(chapadas.aggregate_array('unidade').distinct().sort());   // uid = posição na lista (igual ao 04)
chapadas = chapadas.map(function (f) { return f.set('uid', nomes.indexOf(f.get('unidade'))); });

var biomas = ee.FeatureCollection(ASSET_BIOMAS);
var nomesBioma = ee.List(biomas.aggregate_array(CAMPO_BIOMA).distinct().sort());
biomas = biomas.map(function (f) { return f.set('cb', nomesBioma.indexOf(f.get(CAMPO_BIOMA))); });
print('Biomas encontrados:', nomesBioma);

var mb = ee.ImageCollection(ASSET_MAPBIOMAS)
  .filter(ee.Filter.eq('collection_id', COLECAO)).filter(ee.Filter.eq('version', VERSAO))
  .filter(ee.Filter.eq('territory', 'BRAZIL'));
function classif(ano) { return mb.filter(ee.Filter.eq('year', ano)).first().select(0); }
var c0 = classif(ANO0), cN = classif(ANON);
var proj = c0.projection();

var nat0 = c0.remap(NATIVAS, ee.List.repeat(1, NATIVAS.length), 0);
var natN = cN.remap(NATIVAS, ee.List.repeat(1, NATIVAS.length), 0);
var area = ee.Image.pixelArea().divide(1e4);                                 // ha
var uidImg = chapadas.reduceToImage(['uid'], ee.Reducer.first()).reproject(proj).unmask(-1);
var biomaImg = biomas.reduceToImage(['cb'], ee.Reducer.first()).reproject(proj);
var valido = c0.mask().and(cN.mask()).and(biomaImg.mask());                  // Brasil, sem mar

// bandas: área, nativa 1985, nativa 2025 (em ha) + código do bioma para agrupar
var img = area.rename('area_ha')
  .addBands(area.multiply(nat0).rename('nat1985_ha'))
  .addBands(area.multiply(natN).rename('nat2025_ha'))
  .addBands(biomaImg.rename('cb'))
  .updateMask(valido);
var red = ee.Reducer.sum().repeat(3).group({groupField: 3, groupName: 'cb'});

// =========================== UMA UNIDADE ===========================
function porUnidade(uid) {
  uid = ee.Number(uid);
  var g = chapadas.filter(ee.Filter.eq('uid', uid)).geometry().simplify(SIMPLIFICA_M);
  var buf = g.buffer(ANEL_M, 200);
  var zonas = [['chapada', img.updateMask(uidImg.eq(uid)), g],
               ['anel', img.updateMask(uidImg.eq(-1)), buf]];
  var linhas = zonas.map(function (z) {
    var r = z[1].reduceRegion({reducer: red, geometry: z[2], crs: proj, scale: 30,
                               maxPixels: 1e13, tileScale: 8});
    return ee.List(r.get('groups')).map(function (gr) {
      gr = ee.Dictionary(gr); var s = ee.List(gr.get('sum'));
      return ee.Feature(null, {uid: uid, unidade: nomes.get(uid), zona: z[0],
                               bioma: nomesBioma.get(gr.get('cb')),
                               area_ha: s.get(0), nat1985_ha: s.get(1), nat2025_ha: s.get(2)});
    });
  });
  return ee.FeatureCollection(ee.List(linhas[0]).cat(ee.List(linhas[1])));
}

// =========================== EXECUÇÃO ===========================
if (TESTE) {
  var u = nomes.indexOf('Chapadas do Distrito Federal');
  print('Teste — Chapadas do Distrito Federal', porUnidade(u));
} else {
  var tabela = ee.FeatureCollection(ee.List.sequence(0, nomes.size().subtract(1)).map(porUnidade)).flatten();
  Export.table.toDrive({collection: tabela, description: 'biomas_entorno_chapadas',
                        folder: PASTA_DRIVE, fileFormat: 'CSV',
                        selectors: ['uid', 'unidade', 'zona', 'bioma', 'area_ha', 'nat1985_ha', 'nat2025_ha']});
  print('Exportação criada: clique em RUN na aba Tasks.');
}

/*
 * O que pode dar errado e como perceber
 * - "Asset not found" ou "permission denied" em ASSET_BIOMAS: o asset auxiliar do MapBiomas não é público
 *   para a sua conta. Suba o shapefile de biomas do IBGE e troque ASSET_BIOMAS (e CAMPO_BIOMA, se preciso).
 * - "Biomas encontrados" com nomes inesperados (ex.: códigos): ajuste CAMPO_BIOMA.
 * - Exportação lenta (dezenas de minutos) é esperada: 82 somas a 30 m, a maior no Chapadão Ocidental Baiano.
 * - Conferência: a área 'chapada' somada por unidade deve bater com area_km2 do Atlas (±1%).
 */
