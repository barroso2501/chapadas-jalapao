#!/usr/bin/env python3
"""
inventario_chapadas_brasil.py
-----------------------------
Inventário descritivo do compartimento "Chapadas" do IBGE (Geomorfologia 1:250.000, v2026) no Brasil:
área por unidade geomorfológica, domínio morfoestrutural e modelado, e um mapa de ocorrência.
Também lista as unidades cujo NOME sugere outro compartimento (Patamar, Serra, Planalto, Cuesta...),
para checagem de consistência entre unidade e compartimento.

Entrada : dados/ibge/geom_area_chapadas_brasil.gpkg
          (extraído de geom_area.shp com where="compartime = 'Chapadas'")
Saídas  : saida/chapadas_brasil_unidades.csv, saida/chapadas_brasil_modelados.csv,
          saida/chapadas_brasil_mapa.png
"""
import os
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # raiz do repositório
SAIDA = os.path.join(BASE, "saida")
AREA_BRASIL_KM2 = 8_510_000                     # ordem de grandeza, só para o percentual

g = gpd.read_file(os.path.join(BASE, "dados", "ibge", "geom_area_chapadas_brasil.gpkg"))
g["km2"] = g.to_crs(5880).area / 1e6            # Policônica SIRGAS 2000: áreas em km²
g["unidade"] = g["legenda"].str.lstrip("0123456789")
nomes_outros = r"Patamar|Serra|Planalto|Cuesta|Depress|Tabuleiro|Superf|Crista"
g["nome_sugere_outro_compartimento"] = g["unidade"].str.contains(nomes_outros, case=False)

# --- tabela por unidade
u = (g.groupby(["unidade", "nm_dominio", "nome_sugere_outro_compartimento"])
       .agg(poligonos=("km2", "size"), km2=("km2", "sum")).reset_index()
       .sort_values("km2", ascending=False))
u["frac_do_total"] = (u["km2"] / u["km2"].sum()).round(4)
u["km2"] = u["km2"].round(0)
# centroide da unidade (para localizar no mapa)
cent = g.dissolve("unidade").to_crs(5880).centroid.to_crs(4326)
u["lon"] = u["unidade"].map(cent.x).round(2); u["lat"] = u["unidade"].map(cent.y).round(2)
u.to_csv(os.path.join(SAIDA, "chapadas_brasil_unidades.csv"), index=False)

m = (g.groupby(["letra_simb", "categoria", "natureza"]).km2.sum().reset_index()
       .sort_values("km2", ascending=False))
m["frac"] = (m["km2"] / m["km2"].sum()).round(3); m["km2"] = m["km2"].round(0)
m.to_csv(os.path.join(SAIDA, "chapadas_brasil_modelados.csv"), index=False)

# --- mapa de ocorrência: cor por domínio morfoestrutural, rótulo nas 15 maiores unidades
cores = {"Bacias e Coberturas Sedimentares Fanerozóicas": "#e9a23b",
         "Crátons Neoproterozóicos": "#6a4c93",
         "Cinturões Móveis Neoproterozóicos": "#1982c4",
         "Depósitos Sedimentares Quaternários": "#8ac926"}
fig, ax = plt.subplots(figsize=(11, 11), dpi=150)
for dom, cor in cores.items():
    sub = g[g["nm_dominio"] == dom]
    if len(sub): sub.plot(ax=ax, color=cor, linewidth=0, label=dom)
for _, r in u.head(15).iterrows():
    ax.annotate(r["unidade"], (r["lon"], r["lat"]), fontsize=6.5, ha="center",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=.75))
ax.set_xlim(-62, -34); ax.set_ylim(-22, 0)
ax.set_title(f"Compartimento Chapadas (IBGE 1:250.000, v2026): {g['km2'].sum():,.0f} km², "
             f"{len(g)} polígonos, {g['unidade'].nunique()} unidades".replace(",", "."), fontsize=10)
ax.legend(loc="lower left", fontsize=8, title="Domínio morfoestrutural", title_fontsize=8)
ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude"); ax.grid(alpha=.2)
fig.tight_layout(); fig.savefig(os.path.join(SAIDA, "chapadas_brasil_mapa.png")); plt.close()

tot = g["km2"].sum()
print(f"total {tot:,.0f} km² ({tot / AREA_BRASIL_KM2:.1%} do Brasil), {len(g)} polígonos, {g['unidade'].nunique()} unidades")
print("área em unidades cujo nome sugere outro compartimento:",
      round(g.loc[g.nome_sugere_outro_compartimento, "km2"].sum()), "km²")
print(m.head(8).to_string())
