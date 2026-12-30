# Relação com o projeto especies

O Atlas das Chapadas usa a base de flora do projeto [especies](https://github.com/barroso2501/especies). Este documento
registra o que é comum aos dois, o que difere de propósito e o que precisa ser conferido quando um deles muda.
Conferência feita em 30/12/2026.

## Igual nos dois

| Tema | Regra | Conferência |
|---|---|---|
| Grade (D5) | hexágonos de 40.000 ha, Albers SIRGAS 2000 | os 898 hexágonos das chapadas existem na grade do projeto especies |
| Filtro (D9) | plantas terrestres, nativas, com nome aceito na Flora e Funga do Brasil | 2.472.372 eventos no país, igual à D10 |
| Base (D12) | _6, sem cópias da mesma coleta | SHA-256 verificado pelo script, que recusa outra base |
| Padronização (D10) | cobertura 0,7; mínimo de 20 eventos e 10 espécies; todos os anos | 3.186 hexágonos padronizáveis no país, igual à D10 |
| Taxonomia e ameaça (D2) | DwC-A 393.434; Portaria GM/MMA nº 1.783/2026 | mesmo arquivo (mesmo SHA-256) |
| Vegetação nativa (D11) | 13 classes da Coleção 11 do MapBiomas | a lista daqui tem também 10 e 13, que não ocorrem nos dados |

## Diferente de propósito

- **Unidade de leitura.** Aqui os números de uso e cobertura são da própria chapada (pixels de 30 m dentro do polígono
  do IBGE). Só a flora usa hexágonos, e um hexágono de 400 km² mistura topo, escarpa e vales. Os dois conjuntos de
  números aparecem lado a lado na ficha, mas não descrevem a mesma área.
- **Ano de referência.** Aqui, 2025; no projeto especies, 2024 (D11 e D14), porque o último ano da série tem mais ruído
  dos filtros temporais. No conjunto das chapadas, a nativa é 54,2% em 2024 e 53,3% em 2025. Por unidade, a
  diferença mediana é de 0,6 ponto e a maior é de 2,0 pontos (Patamar de Porto Franco – Fortaleza dos Nogueiras).
- **Denominador da nativa.** Aqui, a área total da unidade; lá, a área sem água. Nas chapadas a diferença é menor que
  0,1 ponto no conjunto.
- **Biomas.** Aqui, limite do IBGE de 2019; lá, de 2025. Nenhum dos 898 hexágonos usados na flora muda de bioma. O anel
  de 10 km e as unidades sem hexágono não foram conferidos.

## Em aberto

- **Vegetação nativa dentro e em volta das áreas protegidas.** O CSV `dados/gee/areas_protegidas_chapadas.csv` foi
  exportado com uma lista que não tinha as classes 7, 77 e 84. A lista do script `gee/02` já está corrigida, mas a
  exportação B precisa ser rodada de novo no Earth Engine. Na área das unidades, a omissão chega a 1,9 ponto em
  Chapadas de Tonã e Serra Talhada e fica abaixo de 0,03 ponto nas demais. Nas áreas protegidas e nos anéis, o
  tamanho do efeito não foi medido.
- **Nomes de espécies ameaçadas por unidade.** O projeto especies não publica espécie ameaçada ligada a hexágono. Aqui a
  lista por chapada, junto da tabela de hexágonos, permite deduzir o hexágono em unidades muito pequenas: ocorre com
  três espécies em Chapadas do Alto Rio Maranhão, que tem um hexágono só. A base usa apenas registros sem coordenada
  oculta, já públicos no GBIF ou no speciesLink.

## Quando a base de ocorrências mudar

1. Atualize `BASE_SHA` e `BASE_PADRONIZAVEIS` em `scripts/especies_por_chapada.py` com os valores do projeto especies.
2. Rode, nesta ordem: `especies_por_chapada.py`, `coletas_grade.py`, `dados_atlas.py`, `atualizar_camada_coletas.py` e
   `publicar_pages.py`.
