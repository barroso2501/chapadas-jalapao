# chapadas-jalapao

Teste exploratório para delimitar **chapadas** a partir de MDE no Jalapão (TO): topo plano elevado, classificação da
**borda** (escarpada × gradual), **rugosidade** dos topos e verificação de artefato de cobertura do solo com MapBiomas.

Motivação: avaliar se a representação em *ridgeline* (estilo Atlas das Montanhas do Brasil) poderia mostrar chapadas
com duas classes visuais — topo e escarpa — e qual critério operacional sustenta essa delimitação.

> Status: **exploratório**. Todos os limiares são provisórios. Nada aqui é número de área reportável.

## Estrutura

```
scripts/
  chapadas_bordas.py          1. topos planos elevados + borda escarpada/gradual + sensibilidade
  rugosidade_topos.py         2. rugosidade no interior dos topos + perfis O–L
  rugosidade_x_mapbiomas.py   3. testes T1–T3: a rugosidade é artefato da cobertura?
  ridgeline_chapadas.py       4. mapa de linhas de crista com topos (amarelo) e escarpas (magenta)
  ridgeline_rotacao.py        5. azimute variável: dados da página interativa + PDF com 12 vistas
  comparacao_ibge.py          6. bordas do MDE × formas lineares/pontuais do IBGE 1:250.000 (v2026)
  compartimentos_ibge.py      7. topos e rugosidade × compartimentos/unidades/modelados do IBGE
  teste_limite_rugosidade.py  8. teste de posição: divisa Chapadas/Patamares do IBGE × rugosidade
  inventario_chapadas_brasil.py 9. inventário nacional do compartimento Chapadas (IBGE v2026)
  analise_lulc_chapadas.py    10. estado e dinâmica por unidade de chapada (MapBiomas C11 via GEE)
  analise_areas_protegidas.py 11. H2a e H2b: áreas protegidas, relevo e chegada da soja
  analise_gradiente_ocidental_baiano.py 12. chuva × nativa e soja no Chapadão Ocidental Baiano
  especies_por_chapada.py     13. flora registrada por chapada (base do projeto especies)
  coletas_grade.py            14. camada "Coletas" na grade do relevo
  atualizar_camada_coletas.py 15. troca só essa camada nos pacotes do Atlas, sem refazer o relevo
gee/
  01_lulc_por_chapada.js      (GEE) área por classe MapBiomas C11 × ano × unidade de chapada
  02_areas_protegidas_chapadas.js (GEE) chapada × modelado × AP (WDPA) × período; tabela por AP
  03_gradiente_chuva_ocidental_baiano.js (GEE) chuva × uso por faixas de longitude e de chuva
  04_grade_atlas_chapadas.js  (GEE) grade ~1 km para as linhas de crista nacionais do Atlas
  05_biomas_e_entorno_chapadas.js (GEE) biomas por chapada e nativa no anel de 10 km (linha de base)
web_atlas/
  index.html + dados_atlas.json   Atlas das Chapadas do Brasil (PT/EN); dados gerados por scripts/dados_atlas.py
  relevo_nacional.json            relevo e camadas do mapa de linhas de crista; gerado por scripts/ridgeline_nacional.py
  detalhe/u{uid}.json             recortes a ~1,1 km para a janela de detalhe; gerados por scripts/ridgeline_detalhe.py
web/
  index.html + dados_ridgeline.json   página interativa (girar a visada); abrir via servidor local
notebooks/
  recorte_mapbiomas_jalapao.ipynb   (Colab) recorta MapBiomas 1999/2000/2001/2023 do Drive
dados/
  topodata/    folhas ZN do Topodata (baixadas pelo script 1; NÃO versionadas)
  mapbiomas/   recortes mb_jalapao_{ano}.tif (gerados pelo notebook; NÃO versionados)
  ibge/        geom_linha_simbolizada/, geom_ponto_simbolizado/ (Brasil; NÃO versionados) e
               geom_area_jalapao.gpkg (recorte de geom_area.shp, bbox -48,-12,-45,-9; NÃO versionado)
               geom_area_chapadas_brasil.gpkg (where compartime='Chapadas'; NÃO versionado)
saida/         resultados (CSV, PNG, GeoTIFF de classes, proveniência)
docs/          Atlas publicado (gerado) e documentos .md escritos à mão: notas metodológicas, hipóteses e
               relação com o projeto especies
```

## Como reproduzir

```bash
pip install -r requirements.txt
python scripts/chapadas_bordas.py        # baixa 6 folhas ZN do INPE (~400 MB) se faltarem; ~1 min
python scripts/rugosidade_topos.py       # depende de saida/classes_topo_borda.tif
# MapBiomas: rode notebooks/recorte_mapbiomas_jalapao.ipynb no Colab e
# descompacte mb_jalapao.zip em dados/mapbiomas/
python scripts/rugosidade_x_mapbiomas.py
python scripts/ridgeline_chapadas.py     # gera PNG e PDF vetorial (PDF não versionado, ~10 MB)
python scripts/ridgeline_rotacao.py      # web/dados_ridgeline.json + saida/ridgeline_rotacao_jalapao.pdf (~1 min)
python scripts/comparacao_ibge.py         # requer dados/ibge/ (shapefiles do BDiA)
python scripts/compartimentos_ibge.py     # requer dados/ibge/geom_area_jalapao.gpkg
python scripts/teste_limite_rugosidade.py # idem; modelo nulo com semente fixa
cd web && python -m http.server 8000     # abrir http://localhost:8000 (fetch não funciona com file://)
```

A ordem importa: 2 e 3 usam a máscara de topos gerada por 1.
Reprodução verificada em 2026-12-14: rodada limpa a partir dos insumos gerou CSVs idênticos à rodada original.

## Insumos

| Dado | Fonte | Versão / identificação |
|---|---|---|
| Altimetria ZN (~1", refinada do SRTM 3", EGM96) | Topodata/INPE, `data.inpe.br/bdc/data/topodata/v001/` | folhas 09S48_, 09S465, 10S48_, 10S465, 11S48_, 11S465; SHA-256 em `saida/proveniencia.json` |
| Cobertura e uso 30 m | MapBiomas, pasta compartilhada "MapBiomas Downloads/Brazil/coverage/coverage-30m" | anos 1999, 2000, 2001, 2023; ID Drive e MD5 em `dados/mapbiomas/proveniencia_mapbiomas.json` (gerado pelo notebook) |
| Ocorrências de flora | projeto [especies](https://github.com/barroso2501/especies), base _6 (GBIF doi:10.15468/dl.4qrtve + speciesLink) | não publicada; SHA-256 em `saida/especies_proveniencia.json` |
| Grade de hexágonos de 40 mil ha | projeto especies, `dados/biomas_2025/grade_regenerada/hex_40k_albers.parquet` | decisão D5; SHA-256 no mesmo arquivo |
| Flora e Funga do Brasil, com categoria de ameaça (Portaria GM/MMA nº 1.783/2026) | projeto especies, `dados/ffb_393.434_flora_nomes_aceitos.csv` | DwC-A 393.434 |
| Declividade CPRM (SC-23) | CPRM/CEDES 2010 | usada só na inspeção inicial; não entra nos scripts |

Domínio de cálculo: 48°–45° W, 9°–12° S. Recorte reportado: 47,6°–45,6° W, 9,8°–11,2° S. Grade de trabalho ~90 m
(resolução efetiva do SRTM; o refinamento do Topodata não acrescenta informação abaixo disso).

## Resultados até aqui (com nível de evidência)

**Bem sustentado pelos dados deste recorte**
- Mesas residuais (topos 1710, 1998, 2035, 1078) a ~780–790 m, 300–400 m acima da base, borda 93–100% escarpada —
  estáveis nas 9 combinações de limiares testadas.
- O chapadão do Urucuia (~760–780 m) tem borda mista (43–55% escarpada): escarpado ao norte e nos vales encaixados;
  a oeste desce em rampa sem ruptura (~460 → ~790 m em ~55 km).
- A rugosidade dos topos separa dois padrões: liso (~1 m, nível ≥ 700 m) e rugoso (~6–8 m, níveis < 650 m).
- **O contraste de rugosidade não é artefato de cobertura**: persiste dentro de savana pura em 2000 (1,1 × 6,3 m) e
  de campo puro (4,0 × 7,2 m); a fração florestal não altera a rugosidade nos topos baixos.
- **Causalidade invertida confirmada**: áreas naturais em 2000 convertidas até 2023 já eram mais lisas em 2000
  (0,9 × 3,4 m nos topos altos) — a agricultura seguiu o relevo.

- **Concordância com o IBGE 1:250.000**: 94% da borda escarpada detectada no MDE está a até 1 km de uma
  forma linear do IBGE; 79% do comprimento das escarpas do IBGE tem escarpa detectada a até 1 km. Os
  ressaltos do IBGE quase não são captados (20%), o que é esperado pela definição (ruptura de declive, não escarpa).
- O rebordo oeste do topo 1484 é mapeado pelo IBGE como **borda de patamar estrutural** (96% a até 1 km).
- Os 9 morros testemunho do IBGE no recorte não caem em topos detectados (91 m a 9,8 km): mesas pequenas
  ficam abaixo da área mínima e da resolução do método.

- **Compartimentos IBGE**: 84% da área de "Chapadas" do IBGE no recorte é topo no MDE; os topos do MDE caem
  60% em Chapadas e 38% em Patamares. O topo 1484 é 100% **Patamares** (unidade Patamares das Mangabeiras).
- **Rugosidade × compartimento**: dentro do topo 974, a parte classificada como Chapadas é lisa (mediana 1,2 m,
  ~770 m) e a parte classificada como Patamares é rugosa (7,4 m, ~620 m).
- **Teste de posição (negativo para isolinha)**: nos 574 km de divisa Chapadas/Patamares sem escarpa, nenhuma
  isolinha de rugosidade (2–7 m) fica mais perto da divisa do que o acaso (p ≥ 0,2; 300 deslocamentos).
  O perfil transversal mostra por quê: sem escarpa, a transição rugoso→liso é uma **faixa de ~6 km** do lado
  Chapadas (7,5 → 2,5 m), e o IBGE traçou a divisa na **borda rugosa** dessa faixa. Com escarpa, a transição é
  abrupta (< 3 km) e centrada na divisa.
- O modelado do IBGE explica pouco: "Pgi" (pediplano degradado inumado) é liso no nível alto (1,0 m) e
  rugoso no baixo (6,6 m). A rugosidade acompanha o nível/compartimento, não a classe de modelado.

**Hipóteses em aberto (não testadas)**
- Origem do padrão rugoso: superfície dissecada × litologia × formas eólicas.
- Topo 1484: chapada de nível intermediário ou cuesta (mergulho ~0,5% para NE, escarpa voltada a W; ajuste fraco).
- Coincidência entre limite campo/savana e limite rugoso/liso como indicador do mesmo substrato.

## Limitações principais
- Área total de topos instável com o limiar de altura sobre a base (39 mil → 11,7 mil km²): não reportável.
- "Borda gradual" mistura rampa verdadeira e cabeceiras de drenagem (falta a classe "borda dissecada").
- Rugosidade não confiável em mesas com menos de ~10 km de largura (janela alcança a escarpa).
- Células de 90 m autocorrelacionadas: resumos por mediana/quartis, sem testes de significância.
- SRTM é modelo de superfície (banda C, penetração parcial no dossel).

## Nível de reprodutibilidade aplicado
Scripts reexecutáveis, parâmetros em bloco único, download com URL registrada, SHA-256/MD5 dos insumos, versões de
bibliotecas em `saida/proveniencia.json`, `requirements.txt` fixado. **Falta**: ambiente congelado (conda/Docker),
dados versionados (DVC ou equivalente) e orquestração (ex.: Makefile) — não adicionados por proporcionalidade.

## Publicação (GitHub Pages)

```
python scripts/especies_por_chapada.py <ocorrencias_flora_integrada_6.parquet> <hex_40k_albers.parquet> <ffb_nomes_aceitos.csv>
python scripts/coletas_grade.py <hex_40k_albers.parquet>   # camada Coletas (antes dos ridgeline_*)
python scripts/dados_atlas.py          # números do Atlas (depois da flora, que ele lê)
python scripts/ridgeline_nacional.py   # relevo do mapa nacional (precisa de dados/gee/grade_atlas_chapadas.tif)
python scripts/ridgeline_detalhe.py    # recortes da janela de detalhe
python scripts/publicar_pages.py       # monta docs/ (não edite à mão o que não for .md)
```
Se só a base de ocorrências mudar, troque os dois `ridgeline_*` por `python scripts/atualizar_camada_coletas.py`:
ele dispensa a grade do GEE e as linhas do IBGE, que não são versionadas.

No GitHub: Settings → Pages → Source "Deploy from a branch" → branch `main`, pasta `/docs`.
O Atlas fica em `https://<usuario>.github.io/chapadas-jalapao/`.
