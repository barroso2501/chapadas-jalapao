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

**Resultado preliminar (2026-12-16, tabela de cobertura C11 por unidade)** — *consistente com H1*:
silvicultura é a classe antrópica dominante nas Chapadas do Jequitinhonha (83% da área antrópica em 2025) e nas
Cimeiras do Jequitinhonha (54%); pesa também em Jequitaí–Verde Grande (38%) e Alto São Francisco (23%). Soja domina
em 21 das 41 unidades (Mangabeiras 86%, Parecis 83%, São Gabriel 81%). Um terceiro tipo, **não previsto**: chapadas
do Nordeste (Araripe, Tonã–Serra Talhada, Morro do Chapéu, Tabatinga, Bom Jesus do Gurguéia) com pouca conversão e
pastagem como uso dominante. Silvicultura já em ~9% das Chapadas do Jequitinhonha em 1985 — a censura à esquerda
prevista se confirma.

---

## H2a — Retenção de vegetação nativa dentro × fora de áreas protegidas

**Previsão**: a fração de vegetação nativa retida é maior dentro de UCs de proteção integral e TIs do que fora;
APAs retêm pouco mais que o entorno.

**Ajuste de 2026-12-16 (Mario)**: APA é analisada **separadamente** de todas as outras categorias, inclusive das
demais de uso sustentável. Categorias: proteção integral | APA | outra de uso sustentável | TI | fora de AP.

**Distinção obrigatória**: "onde está a maior parte do remanescente" (absoluto) ≠ "quanto se retém dentro × fora"
(relativo). Expectativa adicional, não do Mario: em valor absoluto, a maior parte do remanescente pode estar
**fora** das áreas protegidas, que cobrem fração pequena das chapadas.

**Explicação concorrente**: o relevo. No piloto do Jalapão, a conversão evitou superfícies rugosas. Retenção alta
pode refletir terreno dissecado/escarpado, não proteção. **Teste**: estratificar por modelado do IBGE
(aplanamento P.. × dissecação D..).

**Resultado preliminar (2026-12-16; WDPA + MapBiomas C11, anos a cada 5)**
- *Relativo — consistente com H2a*: perda 1985→2025 de 1,2 pp em proteção integral, ~0 em TI, 9 pp em outras de
  uso sustentável, 30 pp em APA e 35 pp fora de AP. APA retém pouco mais que o entorno, como previsto.
- *Contrafactual simples* (taxa do entorno fora de AP, mesma unidade, mesmo modelado, desde a criação): perda
  observada 0,9% × esperada 23% em proteção integral; 0% × 42% em TI; 24% × 28% em APA.
- *Absoluto — contraria a leitura "remanescentes principalmente em APs"*: **72%** da vegetação nativa das chapadas
  em 2025 está **fora** de áreas protegidas; proteção integral 12%, TI 8%, APA 8%.
- *Relevo como explicação concorrente — confirmado em escala nacional*: fora de AP, aplanamento perdeu 41 pp e
  dissecação 20 pp. Dentro de proteção integral e TI, a diferença some.

---

## H2b — Inversão de valor da terra e localização das áreas protegidas

**Origem**: hipótese histórica de Mario. Antes da expansão da soja no Cerrado (meados dos anos 1970), os topos de
chapadão eram as terras menos valorizadas (restrição à pecuária). Áreas protegidas criadas nos anos 1960–70
ocuparam essas áreas por serem as mais baratas. Com a soja, o valor se inverteu: os topos planos passaram a ser
os mais valorizados.

**Reformulação de 2026-12-16 (Mario)** — o marco não é uma data fixa (1975), e sim a **chegada da soja em cada
chapadão**. No MA e no PI a soja chega nos anos 2000; UCs criadas ali nos anos 1990 ainda foram criadas no cenário
de "terra barata". "Barata" significa **menor conflito pelo uso da terra**, não necessariamente preço.

**Previsões**
1. UCs criadas **antes** da chegada da soja no seu chapadão ficam majoritariamente sobre **aplanamento** (topos).
2. UCs criadas **depois** da chegada ficam relativamente mais sobre **dissecação/escarpas** (o que sobrou).
3. UCs pré-soja sobre topos estão hoje sob maior pressão no entorno (maior fração convertida ao redor).

**Como datar a chegada da soja** (a decidir na análise; ambas exportadas):
- *por unidade de chapada*: primeiro ano em que a soja (classe 39) atinge um limiar da área da unidade —
  testar 1% e 5% (sensibilidade);
- *no entorno de cada UC*: mesmo critério num anel de 30 km — mais local, útil em unidades grandes e
  heterogêneas (ex.: Chapadão Ocidental Baiano, 65 mil km², com frentes de chegada em décadas diferentes).

**Teste**: posição da criação em relação à chegada (antes / depois / indeterminada) × fração de aplanamento sob a
UC; cobertura no anel de 10 km.

**Crítica ao marco escolhido (teste aplicado antes de fixar)**
- *Censura à esquerda*: o MapBiomas começa em 1985. Onde a soja chegou nos anos 1970 (Emas, Rio Verde, São
  Gabriel do Oeste), a data aparece como "≤ 1985". Para resolver, usar a **Produção Agrícola Municipal (IBGE)**,
  com área de soja por município desde os anos 1970 [a verificar: série e cobertura].
- *Soja como proxy de conflito*: em chapadas sem soja (ex.: Jequitinhonha → silvicultura; outras → pastagem
  mecanizada ou cana), o marco precisa ser "chegada da agricultura/plantio mecanizado", não da soja. Registrar
  para cada unidade qual classe definiu o marco.
- *Acurácia da classe soja nos primeiros anos*: menor; um limiar baixo (1%) pode reagir a ruído. Exigir
  persistência (ex.: 3 anos seguidos acima do limiar).
- *Endogeneidade*: a criação da UC pode ter sido **resposta** à chegada iminente da soja (corrida para proteger
  o que restava). Nesse caso "pouco depois da chegada" não é "terra cara", e sim "conflito começando". Separar
  uma faixa de ±5 anos em torno da chegada como "indeterminada".

**Contrariaria**: nenhuma diferença de modelado entre períodos de criação; ou UCs antigas majoritariamente em
terreno dissecado.

**Armadilhas**
- `STATUS_YR` do WDPA é o ano do status atual, que pode não ser o da criação original (recategorizações).
  Conferir datas das UCs-chave no CNUC/atos de criação.
- Limites atuais ≠ limites originais (reduções/ampliações): geometria atual com data original mistura os dois.
- O padrão de localização não prova a motivação ("porque era barato"). Motivação pede fontes documentais;
  outras razões pesaram (paisagem, nascentes, oportunidade política).
- Poucas UCs antigas → amostra pequena; tratar como estudo de casos, não estatística.
- **Terras indígenas ficam fora de H2b** (entram em H2a): sua localização segue a presença indígena, não a
  lógica de "terra barata" na criação de UCs, e o `STATUS_YR` do WDPA para TIs tende a ser o ano de
  homologação, não o da ocupação ou do primeiro reconhecimento.
- RPPN (43 das 191 APs que tocam as chapadas) é legalmente de uso sustentável, mas gerida na prática como
  proteção integral; fica em "outra de uso sustentável", com resultado também reportado em separado.

**Resultado preliminar (2026-12-16; chegada local da soja = 5% do anel de 30 km por 3 anos)** — *direção
consistente com H2b, evidência fraca*:
- Proteção integral criada antes da chegada (incl. anteriores à soja no Cerrado; n = 11, ≥100 ha sobre chapada):
  mediana de 92–96% sobre aplanamento. Criada depois (n = 6): mediana de 42%. Padrão igual nas APAs (84–98% × 49%).
- Previsão 3: UCs anteriores à soja no Cerrado (Emas, Águas Emendadas, Caldas Novas, Canastra) têm o entorno
  mais convertido (mediana de 31% de nativa no anel de 10 km × 64% nas criadas antes da chegada local).
- **Fraquezas**: n pequeno; o grupo "depois" é dominado por unidades pequenas, municipais/distritais e
  periurbanas (DF, Uberlândia, Paraúna), cuja lógica de criação é outra; 53 UCs sem data de chegada
  (sem soja no entorno ou ano desconhecido) ficam fora do contraste; datas do WDPA não conferidas no CNUC.

**Desdobramento (2026-12-16): concentração do remanescente desprotegido e gradiente de chuva no Ocidental Baiano**
- A parcela de 72% fora de AP **não** é puxada por uma unidade: sem o Chapadão Ocidental Baiano cai para 69,9%;
  sem as três maiores contribuições (Ocidental Baiano, Alto Parnaíba, Gurguéia), para 66,4%. Mediana por unidade:
  89% fora de AP. Mas há **concentração**: essas três unidades guardam 46% do remanescente desprotegido.
- Hipótese de Mario (gradiente O→L de chuva reduz a aptidão para soja no Ocidental Baiano) — *consistente*:
  chuva cai de ~1.300 para ~850 mm de oeste para leste; fora de AP e em aplanamento, vegetação nativa ≥ 77% e soja
  ≤ 2% abaixo de 950 mm; nativa ~22–25% e soja 54–60% acima de 1.200 mm; cruzamento perto de 1.100 mm.
- **Não prova causalidade**: solo, distância de LEM/Barreiras, infraestrutura e cronologia da fronteira variam no
  mesmo sentido. Teste mais limpo pendente: comparar mesma chuva em longitudes diferentes (tabela conjunta
  longitude × chuva) e incluir solo (textura/água disponível).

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
