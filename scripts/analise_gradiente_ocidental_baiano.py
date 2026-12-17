#!/usr/bin/env python3
"""
analise_gradiente_ocidental_baiano.py
-------------------------------------
Chapadão Ocidental Baiano: chuva média anual (TerraClimate, normal 1991–2020) × vegetação nativa e soja em
2025 (MapBiomas C11), a partir de gee/03_gradiente_chuva_ocidental_baiano.js.
Isola o efeito da chuva de dois confundidores já conhecidos: área protegida e relevo — o painel principal usa
só terreno FORA de AP e em APLANAMENTO.

Entradas: dados/gee/gradiente_ocidental_baiano.csv, dados/gee/chuva_por_longitude_ocidental_baiano.csv
Saídas  : saida/gradiente_ocidental_baiano_tabela.csv, saida/fig_gradiente_ocidental_baiano.png
"""
import os
import pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # raiz do repositório
GEE, SAIDA = os.path.join(BASE, "dados", "gee"), os.path.join(BASE, "saida")
MIN_KM2 = 100                         # faixas de chuva com menos área ficam fora do gráfico (proporção instável)

g = pd.read_csv(os.path.join(GEE, "gradiente_ocidental_baiano.csv"))
c = pd.read_csv(os.path.join(GEE, "chuva_por_longitude_ocidental_baiano.csv")).sort_values("lon")

def composicao(df):
    s = df.pivot_table(index="faixa", columns="grupo", values="area_ha", aggfunc="sum").fillna(0)
    t = s.sum(axis=1)
    return pd.DataFrame({"nativa_pct": 100 * s["nativa"] / t, "soja_pct": 100 * s["soja"] / t, "area_km2": t / 100})

ch = g[g.tipo_faixa == "chuva"]
tab = pd.concat({"todos": composicao(ch),
                 "fora_ap_aplanamento": composicao(ch[(ch.dentro_ap == 0) & (ch.modelado == 1)])}, axis=1).round(1)
tab.to_csv(os.path.join(SAIDA, "gradiente_ocidental_baiano_tabela.csv"))

INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4), dpi=150, gridspec_kw={"width_ratios": [1, 1.4]})

# (a) o gradiente: chuva por longitude
a1.plot(c.lon, c.chuva_mm, color="#257de0", lw=2)
a1.set_xlabel("longitude (oeste → leste)"); a1.set_ylabel("chuva média anual (mm)")
a1.set_title("(a) Chuva cai ~500 mm de oeste para leste", loc="left", fontsize=9, color=INK)
a1.grid(color=GRID, lw=.6)

# (b) nativa e soja por faixa de chuva — fora de AP, em aplanamento
d = tab["fora_ap_aplanamento"]; d = d[d.area_km2 >= MIN_KM2]
x = d.index + 25                                                       # centro da faixa de 50 mm
a2.plot(x, d.nativa_pct, color="#008a17", lw=2, marker="o", ms=4)
a2.plot(x, d.soja_pct, color="#f47230", lw=2, marker="o", ms=4)
a2.text(x[0] + 10, d.nativa_pct.iloc[0] + 3, "vegetação nativa", color=INK, fontsize=8.5)
a2.text(x[-1] - 10, d.soja_pct.iloc[-1] + 3, "soja", color=INK, fontsize=8.5, ha="right")
a2.set_ylim(0, 100); a2.set_xlabel("chuva média anual (mm, faixas de 50 mm)"); a2.set_ylabel("% da área da faixa")
a2.set_title("(b) Nativa e soja em 2025, fora de áreas protegidas e só em aplanamento", loc="left", fontsize=9, color=INK)
a2.grid(color=GRID, lw=.6)
for ax in (a1, a2):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
fig.suptitle("Chapadão Ocidental Baiano — gradiente de chuva e ocupação (TerraClimate 1991–2020; MapBiomas C11, 2025)",
             x=.01, ha="left", fontsize=10, color=INK)
fig.tight_layout(rect=(0, 0, 1, .93)); fig.savefig(os.path.join(SAIDA, "fig_gradiente_ocidental_baiano.png")); plt.close()
print(tab.to_string())
