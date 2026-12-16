# Changelog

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
