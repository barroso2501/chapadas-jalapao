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

## Próximos testes sugeridos
1. Orientação das cristas no setor rugoso × direção de mergulho da superfície (drenagem consequente × formas eólicas).
2. Cruzamento com geologia (CPRM) e pedologia (IBGE 1:250.000): litologia × dissecação.
3. Polígonos de compartimento do IBGE (`geom_area`): como o 1484 e a rampa do 974 foram classificados
   (chapada × patamar × planalto).
5. Ressaltos do IBGE × transição rugoso/liso: o ressalto pode ser o marcador da borda gradual.
4. Classe "borda dissecada" e definição do mínimo de borda escarpada.
