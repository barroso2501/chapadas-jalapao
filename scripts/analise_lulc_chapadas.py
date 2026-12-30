#!/usr/bin/env python3
"""
analise_lulc_chapadas.py
------------------------
Indicadores de ESTADO e DINÂMICA por unidade de chapada (IBGE 1:250.000 v2026), a partir da tabela
exportada do GEE por gee/01_lulc_por_chapada.js (MapBiomas Coleção 11, 1985–2025).

Indicadores (todos LÍQUIDOS — a tabela tem área por classe e ano, não transições pixel a pixel):
  - vegetação nativa (% da unidade) em 1985 e 2025, perda em pontos percentuais e relativa
  - década de maior perda líquida de vegetação nativa
  - composição do uso antrópico em 2025 (soja, silvicultura, pastagem, outras lavouras, mosaico, outros)
  - classe antrópica dominante (teste de H1: soja × silvicultura)
  - ano de "chegada" de soja e de silvicultura: 1º ano com a classe ≥ 1% (e ≥ 5%) da unidade por
    3 anos seguidos; "≤1985" quando já estava acima em 1985 (censura à esquerda)

Entrada : dados/gee/lulc_por_chapada_unidade.csv
Saídas  : saida/indicadores_chapadas.csv, saida/fig_nativa_1985_2025.png, saida/fig_uso_antropico_2025.png,
          saida/fig_trajetorias_soja_silvicultura.png
"""
import os
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # raiz do repositório
SAIDA = os.path.join(BASE, "saida")

# Legenda MapBiomas Coleção 11 (códigos conferidos na tabela oficial de 21/08/2026). 77 = Formação Herbácea e
# Arbustiva (só Caatinga) e 91 = Parque Eólico (beta) batem com a legenda usada no projeto especies
# (kb/mapbiomas/metricas_col11_hexagonos.md, seção da legenda).
# "nativa" = as 13 classes da decisão D11 do projeto especies + 10 e 13, códigos que não ocorrem nos dados da
# Coleção 11 e por isso não mudam nenhum número.
GRUPOS = {
    "nativa": [3, 4, 5, 6, 7, 49, 10, 12, 77, 11, 84, 50, 32, 29, 13],
    "soja": [39],
    "silvicultura": [9],
    "pastagem": [15],
    "outras lavouras": [19, 20, 40, 41, 62, 36, 46, 47, 35, 48],
    "mosaico de usos": [21],
    "outros antrópicos": [24, 30, 31, 75, 91],          # urbano, mineração, aquicultura, energia
    "não vegetado natural / água / outros": [23, 25, 33, 26, 27],
}
ANTROPICOS = ["soja", "silvicultura", "pastagem", "outras lavouras", "mosaico de usos", "outros antrópicos"]
LIMIARES_CHEGADA = (0.01, 0.05)
PERSISTENCIA = 3
# paleta categórica de referência (skill dataviz), slots 1–5 em ordem fixa + cinza para "outros"
CORES = {"soja": "#257de0", "silvicultura": "#f47230", "pastagem": "#00b894", "outras lavouras": "#f2a600",
         "mosaico de usos": "#ee7fac", "outros antrópicos": "#9a9a9a"}

d = pd.read_csv(os.path.join(BASE, "dados", "gee", "lulc_por_chapada_unidade.csv"))
d["ano"] = d["ano"].astype(int)
mapa = {c: g for g, cs in GRUPOS.items() for c in cs}
desconhecidas = sorted(set(d["classe"]) - set(mapa))
assert not desconhecidas, f"classes sem grupo: {desconhecidas}"
d["grupo"] = d["classe"].map(mapa)

tot = d.groupby(["unidade", "ano"]).area_ha.sum()
g = d.groupby(["unidade", "ano", "grupo"]).area_ha.sum().unstack(fill_value=0)
frac = g.div(tot, axis=0)                                  # fração da unidade, por ano e grupo
soja_ano = d[d.classe == 39].groupby(["unidade", "ano"]).area_ha.sum().unstack(fill_value=0)

def chegada(serie, lim):
    """1º ano com fração ≥ lim por PERSISTENCIA anos seguidos; '≤1985' se já no início; '—' se nunca."""
    acima = (serie >= lim).astype(int).values
    anos = serie.index.values
    for i in range(len(acima) - PERSISTENCIA + 1):
        if acima[i:i + PERSISTENCIA].all():
            return "≤1985" if anos[i] == anos[0] else str(int(anos[i]))
    return "—"

linhas = []
for u in frac.index.get_level_values(0).unique():
    f = frac.loc[u]
    area_km2 = tot.loc[u].mean() / 100
    nat = f["nativa"]
    ant25 = f.loc[2025, ANTROPICOS]
    comp = (ant25 / ant25.sum()) if ant25.sum() > 0 else ant25 * 0
    perdas = {f"{a}-{a + 10}": nat.loc[a] - nat.loc[a + 10] for a in (1985, 1995, 2005, 2015)}
    row = dict(unidade=u, area_km2=round(area_km2),
               nativa_1985_pct=round(100 * nat.loc[1985], 1), nativa_2025_pct=round(100 * nat.loc[2025], 1),
               perda_pp=round(100 * (nat.loc[1985] - nat.loc[2025]), 1),
               perda_relativa_pct=round(100 * (1 - nat.loc[2025] / nat.loc[1985]), 1) if nat.loc[1985] > 0 else None,
               decada_maior_perda=max(perdas, key=perdas.get),
               antropico_2025_pct=round(100 * ant25.sum(), 1),
               classe_antropica_dominante_2025=comp.idxmax() if ant25.sum() > 0 else "—")
    for k in ANTROPICOS:
        row[f"{k}_no_antropico_2025_pct"] = round(100 * comp[k], 1)
    for lim in LIMIARES_CHEGADA:
        row[f"chegada_soja_{int(lim * 100)}pct"] = chegada(f["soja"], lim)
        row[f"chegada_silvicultura_{int(lim * 100)}pct"] = chegada(f["silvicultura"], lim)
    linhas.append(row)
ind = pd.DataFrame(linhas).sort_values("area_km2", ascending=False)
ind.to_csv(os.path.join(SAIDA, "indicadores_chapadas.csv"), index=False)

# ---------------- figuras (imagem estática: modo claro, rótulos diretos, sem tooltip) ----------------
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK})
grandes = ind[ind.area_km2 >= 1000].copy()        # unidades ≥ 1.000 km² (as demais ficam na tabela)

# Fig. 1 — vegetação nativa 1985 → 2025 (gráfico de halteres), ordenado pela situação em 2025
f1 = grandes.sort_values("nativa_2025_pct")
fig, ax = plt.subplots(figsize=(9, 0.28 * len(f1) + 1.4), dpi=150)
y = np.arange(len(f1))
ax.hlines(y, f1.nativa_2025_pct, f1.nativa_1985_pct, color="#c9c9c9", lw=2, zorder=1)
ax.scatter(f1.nativa_1985_pct, y, s=36, color="#9a9a9a", zorder=2, label="1985", edgecolor="white", lw=1.5)
ax.scatter(f1.nativa_2025_pct, y, s=36, color="#257de0", zorder=3, label="2025", edgecolor="white", lw=1.5)
ax.set_yticks(y); ax.set_yticklabels(f1.unidade); ax.set_xlim(0, 100)
ax.set_xlabel("vegetação nativa (% da área da unidade)")
ax.grid(axis="x", color=GRID, lw=.8); ax.set_axisbelow(True)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.legend(loc="lower right", frameon=False)
fig.suptitle("Vegetação nativa nas chapadas, 1985 → 2025\nMapBiomas C11 · unidades do IBGE ≥ 1.000 km²",
             x=0.01, ha="left", fontsize=10, color=INK)
fig.tight_layout(rect=(0, 0, 1, .96)); fig.savefig(os.path.join(SAIDA, "fig_nativa_1985_2025.png")); plt.close()

# Fig. 2 — composição do uso antrópico em 2025 (barras 100% empilhadas, 2px de respiro entre segmentos)
f2 = grandes.sort_values("soja_no_antropico_2025_pct")
fig, ax = plt.subplots(figsize=(10, 0.28 * len(f2) + 1.6), dpi=150)
esq = np.zeros(len(f2))
for k in ANTROPICOS:
    v = f2[f"{k}_no_antropico_2025_pct"].values
    ax.barh(np.arange(len(f2)), v, left=esq, color=CORES[k], height=.72, label=k, edgecolor="white", lw=1)
    esq += v
for i, (u, a) in enumerate(zip(f2.unidade, f2.antropico_2025_pct)):
    ax.text(101, i, f"{a:.0f}% da unidade", va="center", fontsize=7.5, color=INK2)
ax.set_yticks(np.arange(len(f2))); ax.set_yticklabels(f2.unidade); ax.set_xlim(0, 118)
ax.set_xticks([0, 25, 50, 75, 100]); ax.set_xlabel("composição da área antrópica em 2025 (%)")
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.legend(ncol=3, loc="lower left", bbox_to_anchor=(0, 1.0), frameon=False, fontsize=8)
ax.set_title("O que ocupa a área convertida — soja × silvicultura × pastagem (2025)", loc="left",
             fontsize=10, color=INK, pad=34)
fig.tight_layout(); fig.savefig(os.path.join(SAIDA, "fig_uso_antropico_2025.png")); plt.close()

# Fig. 3 — trajetórias: soja e silvicultura (% da unidade) — pequenos múltiplos das unidades de destaque
destaque = (grandes.assign(m=np.maximum(grandes.soja_no_antropico_2025_pct * grandes.antropico_2025_pct,
                                        grandes.silvicultura_no_antropico_2025_pct * grandes.antropico_2025_pct))
            .sort_values("m", ascending=False).unidade.head(12).tolist())
fig, axs = plt.subplots(3, 4, figsize=(12, 7.5), dpi=150, sharex=True, sharey=True)
for ax, u in zip(axs.flat, destaque):
    fu = frac.loc[u]
    ax.plot(fu.index, 100 * fu["soja"], color=CORES["soja"], lw=2)
    ax.plot(fu.index, 100 * fu["silvicultura"], color=CORES["silvicultura"], lw=2)
    ax.set_title(u, fontsize=8, loc="left", color=INK)
    ax.grid(color=GRID, lw=.6); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
axs[0, 0].set_ylabel("% da unidade"); axs[1, 0].set_ylabel("% da unidade"); axs[2, 0].set_ylabel("% da unidade")
axs[0, 0].text(1987, 0.92 * axs[0, 0].get_ylim()[1], "soja", color=INK, fontsize=8)
axs[0, 0].plot([], [], color=CORES["soja"], lw=2, label="soja")
axs[0, 0].plot([], [], color=CORES["silvicultura"], lw=2, label="silvicultura")
fig.legend(*axs[0, 0].get_legend_handles_labels(), loc="upper right", ncol=2, frameon=False)
axs[0, 0].texts[-1].remove()
fig.suptitle("Soja e silvicultura ao longo do tempo — 12 chapadas onde uma delas mais pesa (MapBiomas C11)",
             x=0.01, ha="left", fontsize=10, color=INK)
fig.tight_layout(rect=(0, 0, 1, .95)); fig.savefig(os.path.join(SAIDA, "fig_trajetorias_soja_silvicultura.png")); plt.close()

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(ind[["unidade", "area_km2", "nativa_1985_pct", "nativa_2025_pct", "perda_pp", "decada_maior_perda",
           "classe_antropica_dominante_2025", "soja_no_antropico_2025_pct", "silvicultura_no_antropico_2025_pct",
           "pastagem_no_antropico_2025_pct", "chegada_soja_1pct", "chegada_soja_5pct", "chegada_silvicultura_1pct"]].to_string())
print("\nTotal chapadas: nativa 1985 = %.1f%%, 2025 = %.1f%%" % (
    100 * g.xs(1985, level=1)["nativa"].sum() / tot.xs(1985, level=1).sum(),
    100 * g.xs(2025, level=1)["nativa"].sum() / tot.xs(2025, level=1).sum()))
