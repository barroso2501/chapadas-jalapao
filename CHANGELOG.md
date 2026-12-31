# Changelog

## v0.20.1 — 2026-12-31
- `dados/gee/areas_protegidas_chapadas.csv` exportado de novo com a lista completa de vegetação nativa (entram as
  classes 7, 77 e 84). Conferência contra a versão anterior: mesmas 189 áreas, áreas totais e série de soja; só
  mudam as colunas de nativa, sempre para mais, em 10 áreas. A exportação A, rodada junto, é igual à versionada.
- Efeito: em 2025, até 0,35 ponto dentro da área e 1,5 ponto no anel de 10 km (TI Kantaruré). Quatro linhas de
  `saida/h2b_ucs.csv` mudam (até 0,3 ponto); `h2b_resumo.csv` e as tabelas de H2a ficam idênticas. Nenhuma conclusão muda, e
  nenhum número visível no Atlas.

## v0.20.0 — 2026-12-30
- Flora refeita com a base de ocorrências válida do projeto especies (a _6, decisão D12). As versões 0.18.0 e 0.19.0
  usavam a _5, que contava como eventos separados as cópias da mesma coleta publicadas por mais de um herbário.
  No conjunto das chapadas: eventos de 172.381 para 144.658 (−16%); hexágonos padronizáveis de 29,2% para 16,9%
  (referência nacional de 25,4% para 14,6%); mediana de eventos por hexágono de 17 para 15. Espécies (8.715) e
  ameaçadas (370) não mudam. A mediana da riqueza padronizada por unidade sobe por dois motivos: as cópias
  inflavam a cobertura, e o corte de 0,7 era atingido com menos coletas (nos 151 hexágonos padronizáveis nas duas
  versões, aumento mediano de 18%); e só restam os hexágonos mais bem amostrados. Não é ganho de espécies. Cinco unidades deixam de ter riqueza na ficha, por
  ficarem com menos de três hexágonos padronizáveis.
- `especies_por_chapada.py` recusa uma base que não seja a válida e confere o total nacional (3.186). Ele e
  `coletas_grade.py` passam a rodar sem os insumos não versionados, reaproveitando a atribuição hexágono → chapada.
- Novo `scripts/atualizar_camada_coletas.py`: troca só a camada "Coletas" do Atlas. Conferido com os dados da v0.19.0:
  reproduz as camadas antigas sem nenhuma célula diferente.
- `publicar_pages.py`: deixou de apagar os documentos .md de docs/.
- `gee/02`: lista de vegetação nativa igual à dos outros scripts (faltavam 7, 77 e 84). O CSV correspondente ainda é da
  lista antiga e precisa de nova exportação.
- Atlas: fontes informam a versão da base e a janela (todos os anos); limites dizem que registro não indica persistência.
- `docs/relacao_com_projeto_especies.md`: o que é comum, o que difere de propósito e o que está em aberto.
- `requirements.txt`: acrescentadas pandas, geopandas, shapely, pyarrow e pillow, que os scripts já usavam.

## v0.19.0 — 2026-12-30
- Atlas: o painel ao lado do mapa nacional passa a mostrar o conjunto das chapadas (área, biomas, nativa,
  perda, fora de AP, composição da área convertida e flora total, com espécies contadas uma vez só).
  Ficha e flora da chapada escolhida foram para baixo do mapa de detalhe; a lista de ameaçadas virou tabela
  ordenável. Clique na tabela leva ao detalhe.
- Nova camada "Coletas" nos dois mapas, com opção Eventos ou Espécies: classes logarítmicas por hexágono,
  mesma regra de atribuição da ficha (≥ 50% da área na unidade); células fora dessa regra ficam sem cor.
  `scripts/coletas_grade.py` gera `saida/coletas_grade.npz`; `ridgeline_nacional.py` e `ridgeline_detalhe.py`
  incorporam as camadas cev/csp quando o arquivo existe.
- `especies_por_chapada.py` grava `saida/especies_total.json`; `dados_atlas.py` soma composição e biomas do
  conjunto.

## v0.18.0 — 2026-12-30
- Flora no Atlas, a partir do projeto Espécies Ameaçadas (github.com/barroso2501/especies):
  `scripts/especies_por_chapada.py` agrega a base integrada de ocorrências (GBIF + speciesLink; plantas
  terrestres nativas, D8/D9) na grade hexagonal de 40 mil ha (D5). Um hexágono pertence a uma unidade quando
  ≥ 50% da sua área está nela (32 de 41 unidades têm dado). Métricas: eventos, espécies, ameaçadas
  (MMA 1.783/2026, via FFB) com lista de nomes, % de hexágonos padronizáveis e riqueza a cobertura 0,7
  (Chao & Jost 2012). Conferência: 5.552 hexágonos padronizáveis no Brasil, igual à D10 do projeto
  na época (base _5; substituída na v0.20.0).
  Saídas em `saida/especies_*.csv` e `saida/especies_proveniencia.json` (SHA-256 das entradas).
- Atlas: bloco "Flora registrada" na ficha (com referência nacional e aviso para < 5 hexágonos), coluna
  "Ameaçadas (flora)" na tabela, textos de fontes, limites e créditos.
- `publicar_pages.py`: REPO preenchido (github.com/barroso2501/chapadas-jalapao).

## v0.17.0 — 2026-12-17
- Publicação no GitHub Pages: `scripts/publicar_pages.py` gera `docs/` a partir de `web_atlas/` (versão do
  CHANGELOG no rodapé, link opcional ao repositório, descrição/Open Graph/ícone, `.nojekyll`, conferência
  dos arquivos pedidos pela página e MANIFESTO.txt com SHA-256 de cada arquivo).
- Atlas: novo bloco "Créditos, licenças e como citar" em Método e limites (IBGE, MapBiomas CC BY 4.0,
  WDPA uso não comercial, Copernicus DEM, TerraClimate).

## v0.16.1 — 2026-12-17
- Incorporado `dados/gee/biomas_entorno_chapadas.csv` (script 05). Ficha e tabela do Atlas passam a mostrar
  bioma e entorno de 10 km.
- O recorte por geometria simplificada (500 m) no script 05 deixa a área de chapada 2–8% abaixo da do Atlas;
  a ficha usa a nativa do Atlas para a chapada e o CSV só para % por bioma e para o anel (aviso só > 10%).
- Texto da ficha: o anel inclui escarpas e terras baixas vizinhas — a diferença chapada × entorno mistura
  efeito do relevo e da região.

## v0.16.0 — 2026-12-17
- `gee/05_biomas_e_entorno_chapadas.js`: por unidade e bioma IBGE, área e vegetação nativa 1985/2025 na
  chapada e num anel de 10 km sem chapadas (linha de base do entorno). Saída: biomas_entorno_chapadas.csv.
- `scripts/dados_atlas.py`: incorpora o CSV acima quando presente (biomas por unidade, bioma dominante,
  marca de transição < 80%, nativa e perda no entorno, conferência de área ±2%); deixa de gravar as
  geometrias do mapa plano (não usadas desde v0.14) — dados_atlas.json cai de 506 para 47 kB.
- Atlas: ficha com bioma(s) e comparação chapada × entorno; tabela com colunas Bioma e Perda no entorno e
  filtro por bioma (≥ 5% da área). Os campos só aparecem depois que o CSV do script 05 for incorporado.
- Corrigido: valores arredondados a zero apareciam como "-0".

## v0.15.1 — 2026-12-17
- Atlas, janela de detalhe: espaçamento das linhas limitado a 1–5 km (passo 0,5; início 3 km). O exagero
  inicial é reescalado para 3 km a partir do valor sugerido em cada recorte (relevo ≈ 2,4 espaçamentos).

## v0.15.0 — 2026-12-16
- Atlas: cores de uso e cobertura passam a seguir a legenda oficial do MapBiomas (Coleção 11,
  mapbiomas/user-toolkit). "Nativa" usa a cor da Formação Savânica; "outros antrópicos", a de outras áreas
  não vegetadas; mosaico de usos ganha hachura (sem ela fica indistinguível da pastagem).
- Mapa nacional fixo (olhando para o norte, linhas a cada 20 km, exagero 50×); a rotação, o exagero e o
  espaçamento foram para a nova janela de detalhe da chapada escolhida.
- `scripts/ridgeline_detalhe.py`: um recorte por unidade a 0,01° (~1,1 km) em `web_atlas/detalhe/u{uid}.json`
  (3,9 MB no total, carregado sob demanda), com espaçamento e exagero iniciais ajustados a cada chapada.
  Unidades fragmentadas mostram o maior agrupamento.
- Corrigido: a última coluna da grade do GEE (lon −35,00) vinha preenchida com uid 0 (artefato de borda).

## v0.14.0 — 2026-12-16
- Atlas: mapa nacional de linhas de crista girável (substitui o mapa plano provisório), com quatro camadas
  — só relevo, chapadas (topo plano, chapada dissecada, escarpa IBGE), ocupação 2025 e proteção —, mini-mapa
  com a direção do olhar, arrastar para girar e clique numa chapada para abrir a ficha.
- `scripts/ridgeline_nacional.py`: gera `web_atlas/relevo_nacional.json` (grade 0,02°, 1,9 MB) a partir de
  `dados/gee/grade_atlas_chapadas.tif` (script 04 do GEE; não versionado, SHA-256 gravado no JSON) e das
  linhas de escarpa do IBGE (escarpa erosiva, adaptada à falha, em relevo monoclinal, de falha, cuesta;
  só a até ~4 km de uma chapada).

## v0.13.0 — 2026-12-16
- `web_atlas/`: primeira versão do Atlas das Chapadas do Brasil (PT/EN) — mapa plano provisório das 41 unidades
  com ficha, ranking ordenável, ocupação e chegada da soja, áreas protegidas (H2a/H2b), quatro histórias e
  método/limites. `scripts/dados_atlas.py` gera `web_atlas/dados_atlas.json` a partir das saídas do repositório.
- `gee/04_grade_atlas_chapadas.js`: grade nacional ~1 km (relevo + estado da cobertura) para o mapa de linhas
  de crista do Atlas.

## v0.12.0 — 2026-12-16
- `gee/03_gradiente_chuva_ocidental_baiano.js` + `scripts/analise_gradiente_ocidental_baiano.py`: chuva
  (TerraClimate 1991–2020) × nativa e soja 2025 no Chapadão Ocidental Baiano, fora de AP e em aplanamento.
- Análise de concentração do remanescente fora de AP por unidade (exclusão de unidades) registrada nas hipóteses.

## v0.11.0 — 2026-12-16
- Exportações do GEE 02 em `dados/gee/` (WDPA versão do dia da exportação; MapBiomas C11 a cada 5 anos).
- `scripts/analise_areas_protegidas.py`: H2a (retenção por categoria × modelado, onde está o remanescente, perda
  evitada com contrafactual do entorno) e H2b (chegada local da soja por AP, posição da criação, fração de
  aplanamento); 2 figuras. Resultados preliminares registrados nas hipóteses.

## v0.10.0 — 2026-12-16
- `dados/gee/lulc_por_chapada_unidade.csv`: exportação do script GEE 01 (MapBiomas C11, 1985–2025, 41 unidades).
- `scripts/analise_lulc_chapadas.py`: indicadores líquidos por unidade (nativa 1985/2025, década de maior perda,
  composição antrópica 2025, chegada de soja e silvicultura com limiares 1%/5% e persistência de 3 anos) e 3 figuras.
- `docs/hipoteses_chapadas_brasil.md`: resultado preliminar de H1.

## v0.9.0 — 2026-12-16
- H2a: APA separada das demais categorias. H2b: marco passa a ser a chegada da soja em cada chapadão (por unidade
  e no entorno de cada UC), com crítica registrada (censura à esquerda, proxy, acurácia, endogeneidade).
- `gee/02_areas_protegidas_chapadas.js`: categoria APA própria; ano exato da AP no lugar de períodos fixos;
  série anual de soja num anel de 30 km por AP.

## v0.8.0 — 2026-12-16
- `docs/hipoteses_chapadas_brasil.md`: hipóteses H1, H2a, H2b e H3 registradas antes dos resultados.
- `gee/01_lulc_por_chapada.js`: MapBiomas Coleção 11 (1985–2025) por unidade de chapada; teste em unidade pequena e diagnóstico de imagens por ano.
- `gee/02_areas_protegidas_chapadas.js`: cruzamento chapada × modelado × área protegida (WDPA) × período de criação; tabela por AP com anel de 10 km.

## v0.7.0 — 2026-12-16
- Início da fase nacional ("chapadas brasileiras"): `scripts/inventario_chapadas_brasil.py` com área por unidade, domínio e modelado, mapa de ocorrência e checagem de unidades cujo nome sugere outro compartimento.

## v0.6.0 — 2026-12-16
- Novo `scripts/teste_limite_rugosidade.py`: distância da divisa Chapadas/Patamares (IBGE) a isolinhas de rugosidade, com modelo nulo de deslocamento (300 réplicas, semente fixa), e perfil transversal de rugosidade.
- Resultado negativo para isolinha de limiar fixo; README corrigido (a versão 0.5 dizia que a divisa "acompanha" a transição, o que o teste de posição não sustenta).

## v0.5.0 — 2026-12-16
- Novo `scripts/compartimentos_ibge.py`: cruza topos e rugosidade com compartimento, unidade e modelado dos polígonos IBGE 1:250.000 (v2026), a partir de recorte `geom_area_jalapao.gpkg`.
- Saídas: `ibge_compartimentos_q1..q4*.csv`, `ibge_compartimentos_mapa.png`.

## v0.4.0 — 2026-12-15
- Novo `scripts/comparacao_ibge.py`: compara bordas do MDE com escarpas, bordas de patamar, ressaltos e morros testemunho do mapeamento geomorfológico IBGE 1:250.000 (v2026).
- Saídas: `ibge_comparacao.csv`, `ibge_mesas.csv`, `ibge_comparacao_mapa.png`.
- Polígonos de compartimentos (`geom_area`) ainda não incorporados: arquivo de 534 MB acima do limite de transferência.

## v0.3.0 — 2026-12-15
- Novo `scripts/ridgeline_rotacao.py`: perfis reamostrados para qualquer azimute de visada.
- `web/`: página interativa (canvas) com azimute, exagero vertical, espaçamento, camadas, seta de norte e mini-mapa; dados a ~180 m comprimidos (gzip+base64, 3,4 MB).
- PDF com 12 vistas (a cada 30°), uma por página; não versionado (regerável).
- Testado em Chromium headless: ~90–100 ms por quadro em renderização por software, sem erros de console.

## v0.2.0 — 2026-12-15
- Novo `scripts/ridgeline_chapadas.py`: mapa de linhas de crista (perfis O–L) com topo em faixa amarela que esmaece junto às bordas graduais e face de escarpa em magenta.
- PDF vetorial gerado mas excluído do versionamento (.gitignore).

## v0.1.0 — 2026-12-14
- Pipeline inicial: topos planos elevados e borda escarpada/gradual (Topodata ZN, ~90 m), com análise de sensibilidade.
- Rugosidade no interior dos topos e perfis O–L.
- Verificação de artefato de cobertura com MapBiomas 1999/2000/2001/2023 (testes T1–T3).
- Notebook Colab para recortar o MapBiomas a partir da pasta compartilhada no Drive.
- Reprodução verificada em rodada limpa (CSVs idênticos).
