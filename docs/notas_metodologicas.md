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

## Próximos testes sugeridos
1. Orientação das cristas no setor rugoso × direção de mergulho da superfície (drenagem consequente × formas eólicas).
2. Cruzamento com geologia (CPRM) e pedologia (IBGE 1:250.000): litologia × dissecação.
3. Comparação com o mapeamento geomorfológico 1:250.000 do IBGE (compartimento "Chapada" e campos de escarpa)
   quando o geoftp estiver disponível.
4. Classe "borda dissecada" e definição do mínimo de borda escarpada.
