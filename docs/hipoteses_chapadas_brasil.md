# Hipóteses da fase nacional — chapadas brasileiras

Registro feito em **2026-12-16**, **antes** de ver qualquer resultado de cobertura e uso por chapada.
Objetivo: separar o que se esperava do que os dados mostrarem, para não ajustar a interpretação ao resultado.
Cada hipótese traz a previsão, o teste, o que a contrariaria e as armadilhas conhecidas.

Unidade de análise: as 41 unidades geomorfológicas do compartimento "Chapadas" do IBGE (1:250.000, v2026).
Cobertura e uso: MapBiomas Coleção 11 (1985–2025), versão v1.

---

## H1 — Ocupação diferenciada: soja × silvicultura

**Origem**: conhecimento de campo e regional de Mario (Jequitinhonha com eucalipto; chapadões do oeste baiano e
do Centro-Oeste com soja).

**Previsão**: as chapadas se separam em dois tipos dominantes de conversão — soja (classe 39) e silvicultura
(classe 9) — com as Chapadas do Jequitinhonha (e Cimeiras do Jequitinhonha) dominadas por silvicultura.

**Teste**: fração da área convertida em cada classe de uso, por unidade, no último ano; trajetória anual.

**Contrariaria**: Jequitinhonha com silvicultura minoritária na área convertida; ou ausência de separação nítida
(mosaicos de pastagem dominando ambos os grupos).

**Armadilhas**
- 1985 não é linha de base natural: a silvicultura do Jequitinhonha começou nos anos 1970. A série mede
  "conversão desde 1985", não conversão total.
- Confusão de classes nos primeiros anos (silvicultura × formações naturais) — consultar acurácia por classe
  do MapBiomas antes de interpretar trajetórias antigas.

---

## H2a — Retenção de vegetação nativa dentro × fora de áreas protegidas

**Previsão**: a fração de vegetação nativa retida é maior dentro de UCs de proteção integral e TIs do que fora;
APAs retêm pouco mais que o entorno.

**Distinção obrigatória**: "onde está a maior parte do remanescente" (absoluto) ≠ "quanto se retém dentro × fora"
(relativo). Expectativa adicional, não do Mario: em valor absoluto, a maior parte do remanescente pode estar
**fora** das áreas protegidas, que cobrem fração pequena das chapadas.

**Explicação concorrente**: o relevo. No piloto do Jalapão, a conversão evitou superfícies rugosas. Retenção alta
pode refletir terreno dissecado/escarpado, não proteção. **Teste**: estratificar por modelado do IBGE
(aplanamento P.. × dissecação D..).

---

## H2b — Inversão de valor da terra e localização das áreas protegidas

**Origem**: hipótese histórica de Mario. Antes da expansão da soja no Cerrado (meados dos anos 1970), os topos de
chapadão eram as terras menos valorizadas (restrição à pecuária). Áreas protegidas criadas nos anos 1960–70
ocuparam essas áreas por serem as mais baratas. Com a soja, o valor se inverteu: os topos planos passaram a ser
os mais valorizados.

**Previsões**
1. UCs criadas até ~1975 nas chapadas ficam majoritariamente sobre **aplanamento** (topos).
2. UCs criadas depois ficam relativamente mais sobre **dissecação/escarpas**, ou em chapadões ainda periféricos
   à fronteira agrícola na data de criação.
3. As UCs antigas sobre topos estão hoje sob maior pressão no entorno (maior fração convertida ao redor).

**Teste**: período de criação × fração de aplanamento sob a UC; cobertura em faixas ao redor das UCs.

**Contrariaria**: nenhuma diferença de modelado entre períodos de criação; ou UCs antigas majoritariamente em
terreno dissecado.

**Armadilhas**
- `STATUS_YR` do WDPA é o ano do status atual, que pode não ser o da criação original (recategorizações).
  Conferir datas das UCs-chave no CNUC/atos de criação.
- Limites atuais ≠ limites originais (reduções/ampliações): geometria atual com data original mistura os dois.
- O padrão de localização não prova a motivação ("porque era barato"). Motivação pede fontes documentais;
  outras razões pesaram (paisagem, nascentes, oportunidade política).
- Poucas UCs antigas → amostra pequena; tratar como estudo de casos, não estatística.

---

## H3 — Chapadões como áreas de recarga de aquíferos

**Origem**: Mario. Ex.: Urucuia (Chapadão Ocidental Baiano), Guarani e Bauru (chapadões da Bacia do Paraná:
Emas–Taquari, Rio Verde–Alto Garças, São Gabriel do Oeste).

**Previsão**: parte substancial da área de chapadões coincide com zonas de afloramento/recarga de sistemas
aquíferos sedimentares; a conversão nessas zonas é alta.

**Teste**: sobreposição chapada × zonas de afloramento (mapa hidrogeológico SGB/CPRM; sistemas aquíferos ANA —
[a verificar]); cobertura e irrigação (pivôs) nas zonas de recarga.

**Armadilhas**
- Recarga ocorre principalmente na zona aflorante, não em toda a extensão do aquífero.
- O efeito da conversão e da irrigação sobre a recarga e a vazão é debatido na literatura (ex.: oeste baiano):
  tratar como contexto e pergunta, não como afirmação.

---

## Fora do escopo desta fase
Discussão de habitats (trilha separada: compartimentos do Cerrado).
