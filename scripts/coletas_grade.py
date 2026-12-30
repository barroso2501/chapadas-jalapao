#!/usr/bin/env python3
"""
coletas_grade.py
----------------
Leva a densidade de coletas de flora (por hexágono de 40 mil ha) para a grade do relevo, para a camada
"Coletas" dos mapas do Atlas.

Mesma regra de contabilidade da ficha (scripts/especies_por_chapada.py): um hexágono só vale para a
chapada em que tem ≥ 50% da área. Assim, a célula de relevo recebe o valor do hexágono que a contém
apenas se (1) é célula de chapada e (2) esse hexágono foi atribuído à MESMA unidade. As demais células de
chapada ficam "sem dado" (255) — bordas e unidades pequenas aparecem sem cor, como na ficha.

Classes (logarítmicas):
  eventos   0 = nenhum registro · 1 = 1–9 · 2 = 10–99 · 3 = 100–999 · 4 = ≥ 1.000
  espécies  0 = nenhum registro · 1 = 1–9 · 2 = 10–49 · 3 = 50–199 · 4 = ≥ 200
  255 = sem dado (hexágono com < 50% da área na unidade, ou célula fora de chapada)

Entradas:  dados/gee/grade_atlas_chapadas.tif · saida/especies_hex_chapadas.csv ·
           hex_40k_albers.gpkg (argumento; grade D5 do projeto especies)
Saída:     saida/coletas_grade.npz  (cev, csp: uint8 na grade 0,01°, sem a coluna de borda do GEE)
Uso:       python scripts/coletas_grade.py <hex_40k_albers.gpkg>
"""
import os, sys, json
import numpy as np, pandas as pd, geopandas as gpd, rasterio
from rasterio import features

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRADE = os.path.join(BASE, "dados", "gee", "grade_atlas_chapadas.tif")
HEXCSV = os.path.join(BASE, "saida", "especies_hex_chapadas.csv")
SAIDA = os.path.join(BASE, "saida", "coletas_grade.npz")
LIM_EV = [1, 10, 100, 1000]       # limites inferiores das classes 1–4
LIM_SP = [1, 10, 50, 200]

def classe(v, lim):
    return np.where(v <= 0, 0, np.searchsorted(lim, v, side="right")).astype("uint8")

with rasterio.open(GRADE) as r:
    uid = r.read(2).astype("int32"); tr = r.transform
if (uid[:, -1] == 0).all():       # mesma correção de borda dos scripts ridgeline_*
    uid = uid[:, :-1]
H, W = uid.shape

# nomes das unidades na ordem do uid (igual aos scripts do GEE: nomes distintos em ordem alfabética)
nomes = [u["nome"] for u in sorted(json.load(open(os.path.join(BASE, "web_atlas", "dados_atlas.json")))["unidades"],
                                   key=lambda u: u["uid"])]
uid_de = {n: i for i, n in enumerate(nomes)}

h = pd.read_csv(HEXCSV)
h["uid"] = h.nm_unidade.map(uid_de)
assert h.uid.notna().all(), "unidade do CSV sem uid correspondente"
hexg = gpd.read_file(sys.argv[1])[["hex_id", "geometry"]].merge(h, on="hex_id").to_crs(4326)
hexg["k"] = np.arange(1, len(hexg) + 1)      # índice de rasterização (0 = sem hexágono)

kr = features.rasterize(((g, k) for g, k in zip(hexg.geometry, hexg.k)), out_shape=(H, W), transform=tr,
                        dtype="int32", all_touched=False)
tab_uid = np.r_[-9, hexg.uid.values].astype("int32")
tab_ev = np.r_[255, classe(hexg.eventos.values, LIM_EV)].astype("uint8")
tab_sp = np.r_[255, classe(hexg.especies.values, LIM_SP)].astype("uint8")
valido = (kr > 0) & (uid >= 0) & (tab_uid[kr] == uid)       # mesma unidade do hexágono atribuído
cev = np.where(valido, tab_ev[kr], 255).astype("uint8")
csp = np.where(valido, tab_sp[kr], 255).astype("uint8")
np.savez_compressed(SAIDA, cev=cev, csp=csp)
print(f"células de chapada: {(uid >= 0).sum():,} · com dado de coletas: {valido.sum():,} "
      f"({100 * valido.sum() / (uid >= 0).sum():.0f}%)")
