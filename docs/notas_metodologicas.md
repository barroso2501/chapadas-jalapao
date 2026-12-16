# Notas metodológicas e questões em aberto

Registro das escolhas feitas até 2026-12-14. Cada item traz o status e o que um revisor cético atacaria.

## 1. Definição operacional de chapada
- **Referência**: Manual Técnico de Geomorfologia do IBGE (2009) — topo plano, rochas sedimentares, *em geral*
  limitado por escarpas; chapadas em altitudes mais elevadas que tabuleiros.
- **Proposta em discussão**: exigir pelo menos um trecho de borda escarpada.
- **Status**: em aberto. O critério elimina 63 de 76 topos candidatos (interflúvios da depressão), o que é um
  argumento operacional a favor.
- **Crítica**: (a) "em geral" no Manual indica que a escarpa não é condição necessária — o critério é mais restritivo
  que a referência e precisa ser declarado como escolha própria; (b) a componente litológica (rocha sedimentar) não é
  observável no MDE; (c) "pelo menos um trecho" exige um mínimo (fração ou comprimento) que ainda não foi fixado e é o
  parâmetro mais influente; (d) a classe "chapada" não está no 1º táxon proposto pelo SBCR, e pode mudar de definição.

## 2. Topo
- Declive < 5% **e** altura sobre a base local (mínimo em janela de raio 15 km) > 120 m, área ≥ 5 km².
- Calculado em domínio maior que o recorte para evitar efeito de borda.
- **Crítica**: raio de 5 km classificou interflúvios da depressão como topo (rodada descartada); 15 km resolveu para
  o chapadão, mas o limiar de altura controla a área total de forma muito forte.

## 3. Borda
- Escarpada: declive ≥ 20% fora do topo a até 500 m do limite **e** desnível ≥ 50 m em ~1 km.
- Gradual: o restante do perímetro válido.
- **Crítica**: "gradual" mistura rampa e cabeceiras de vale; falta a classe "dissecada". Onde não há ruptura, a
  posição da borda é arbitrária — tratar como pertinência gradual (0–1), não como polígono rígido.

## 4. Rugosidade
- Desvio-padrão do relevo residual (MDE − gaussiana σ = 1 km) em janela de 1,5 km, medido no interior dos topos.
- **Crítica**: escala única; mesas estreitas contaminadas pela escarpa; o corte alto/baixo em 700 m é operacional e
  divide a rampa do topo 974.

## 5. Verificação com MapBiomas
- Ano do imageamento do SRTM: fevereiro de 2000 → cobertura 2000; 1999/2001 para máscara de estabilidade
  (88% das células interiores estáveis); 2023 como controle de causalidade invertida.
- **Crítica**: o mapa anual é composto do ano todo, não fevereiro; composição de cobertura difere entre níveis
  (alto: savana 75%; baixo: campo 81%) — por isso o teste relevante é o estratificado (T1).

## 6. Comparação com o IBGE 1:250.000 (v2026)
- Definições do Manual Técnico de Geomorfologia (IBGE, 2009) relevantes:
  *escarpa erosiva* = desnível abrupto que limita um modelado, por recuo erosivo das vertentes;
  *borda de patamar estrutural* = rebordo erosivo que limita superfície tabular formando degrau, com topo
  coincidente (total ou parcialmente) com um plano estratigráfico exumado;
  *ressalto* = ruptura de declive entre modelados ou níveis altimétricos;
  *morro testemunho (mesa)* = relevo residual de topo plano, limitado por escarpas.
- Resultado: alta concordância nas escarpas; o rebordo oeste do topo 1484 é "borda de patamar estrutural".
- **Crítica**: (a) não é validação independente em sentido estrito: o IBGE também interpretou relevo
  (imagens e MDE), então a concordância mostra coerência entre leituras, não acerto contra campo;
  (b) tolerâncias de 0,5–2 km são da ordem da precisão posicional de 1:250.000 — concordância a 500 m é o
  número mais exigente; (c) ressaltos não captados podem ser justamente as bordas graduais que interessam,
  e merecem teste próprio; (d) morros testemunho ausentes mostram o limite de área mínima/resolução.

## 7. Compartimentos IBGE (polígonos)
- O 1484 é Patamares no IBGE; seu rebordo oeste é "borda de patamar estrutural". A leitura "chapada formando
  patamar" não é a do IBGE, que separa os dois como compartimentos distintos.
- Dentro do topo 974, o limite Chapadas/Patamares do IBGE coincide com a transição liso/rugoso
  (1,2 m × 7,4 m) em mediana. **Candidato a critério para borda gradual**: limite de rugosidade —
  ver seção 8, que rejeita a forma simples (isolinha de limiar fixo).
- Observação sobre o dado: polígonos da unidade "Patamares das Mangabeiras" aparecem com compartimento
  "Chapadas" (as mesas altas ~780 m). O compartimento parece seguir nível/forma e a unidade, a região —
  hipótese, não verificada na documentação.
- **Crítica**: (a) não é independente: o intérprete do IBGE provavelmente usou a textura da imagem/MDE, que é a
  própria rugosidade — a coincidência pode ser circular; (b) a comparação é por mediana dentro de cada parte,
  não posição do limite; falta medir a distância entre o limite IBGE e uma isolinha de rugosidade;
  (c) o corte de rugosidade (ex.: 3 m) ainda é arbitrário.

## 8. Teste de posição: divisa IBGE × rugosidade (2026-12-16)
- Divisa Chapadas/Patamares no recorte: ~1.840 km, 31% sem escarpa a até 1 km (574 km).
- Isolinhas rug = 2…7 m: nenhuma mais próxima da divisa que o nulo (p 0,21 a 1,0). Limiares baixos ficam
  longe (mediana 3–6 km); limiares altos ficam perto, mas também ficam perto de qualquer linha deslocada,
  porque cortam o interior rugoso dos patamares.
- Perfil transversal: com escarpa, pico na divisa e queda para < 1 m em ~3 km; sem escarpa, patamar ~7,5–8 m,
  pequeno pico na divisa (~10,6 m) e rampa de ~6 km até ~2,5 m. O lado Chapadas junto a bordas graduais nunca
  fica tão liso quanto junto a escarpas (2,3 × 0,8 m a 8–10 km).
- **Decisão**: rejeitar "isolinha de rugosidade de limiar fixo" como critério de borda gradual.
- **Crítica**: (a) o nulo por deslocamento preserva a forma da divisa mas a leva para terrenos diferentes —
  é conservador onde a paisagem é heterogênea; (b) a rugosidade tem janela de 1,5 km e σ de 1 km, o que já
  espalha a transição — parte dos ~6 km pode ser suavização do próprio índice; testar com janela menor antes de
  concluir que a transição é larga no terreno; (c) o IBGE pode ter traçado a divisa por outro critério
  (ressalto, litologia, nível altimétrico) — a rugosidade não precisa ser o critério dele;
  (d) o pico na divisa sem escarpa sugere uma feição linear (ressalto ou cabeceiras) — não verificado.
- **Alternativas a testar**: (i) borda rugosa da faixa de transição (onde a rugosidade sobe ao nível típico do
  patamar), (ii) ressaltos do IBGE como marcadores, (iii) rugosidade em janela menor (500–750 m).

## Próximos testes sugeridos
1. Orientação das cristas no setor rugoso × direção de mergulho da superfície (drenagem consequente × formas eólicas).
2. Cruzamento com geologia (CPRM) e pedologia (IBGE 1:250.000): litologia × dissecação.
3. Repetir o teste de posição com rugosidade em janela menor e com a "borda rugosa" da faixa de transição.
5. Ressaltos do IBGE × transição rugoso/liso: o ressalto pode ser o marcador da borda gradual.
4. Classe "borda dissecada" e definição do mínimo de borda escarpada.
