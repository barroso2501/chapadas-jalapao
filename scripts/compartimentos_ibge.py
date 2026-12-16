#!/usr/bin/env python3
"""
compartimentos_ibge.py
----------------------
Cruza os topos detectados no MDE (e sua rugosidade) com os POLÍGONOS do mapeamento
geomorfológico IBGE 1:250.000 v2026: compartimento de relevo (Chapadas, Patamares, ...),
unidade geomorfológica e modelado (letra_simb: Pgi, Pri, Dt, DEc...).

Perguntas
  Q1: em que compartimentos caem os topos do MDE? E quanto das "Chapadas" do IBGE é topo no MDE?
  Q2: como o IBGE classificou o topo 1484 e os setores liso/rugoso do topo 974?
  Q3 (teste da hipótese "preservado × dissecado"): a rugosidade dos topos acompanha o
      modelado do IBGE — aplanamento (P..) liso e dissecação (D..) rugoso?

Entradas : dados/topodata/*ZN.tif, saida/classes_topo_borda.tif,
           dados/ibge/geom_area_jalapao.gpkg (recorte de geom_area.shp, bbox -48,-12,-45,-9)
Saídas   : saida/ibge_compartimentos_*.csv, saida/ibge_compartimentos_mapa.png
"""
import os, glob, csv
import numpy as np, pandas as pd, rasterio, geopandas as gpd
from rasterio.merge import merge
from rasterio.enums import Resampling
from rasterio.features import rasterize
from scipy import ndimage as ndi
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # raiz do repositório
SAIDA = os.path.join(BASE, "saida")
BBOX = (-47.6, -11.2, -45.6, -9.8)
RES = 3 / 3600
SIGMA_M, JANELA_M, Z_CORTE = 1000, 1500, 700     # mesmos de rugosidade_topos.py
MIN_PX = 600                                     # ~5 km² na grade de 90 m

# --- 1. MDE, topos e rugosidade (mesma receita dos scripts 2 e 3)
srcs = [rasterio.open(f) for f in sorted(glob.glob(os.path.join(BASE, "dados", "topodata", "*ZN.tif")))]
z, tr = merge(srcs, bounds=BBOX, res=RES, resampling=Resampling.average, nodata=-9999)
for s in srcs: s.close()
z = z[0].astype("float64")
with rasterio.open(os.path.join(SAIDA, "classes_topo_borda.tif")) as c:
    cls = c.read(1)
H = min(z.shape[0], cls.shape[0]); W = min(z.shape[1], cls.shape[1])
z, cls = z[:H, :W], cls[:H, :W]
tr = rasterio.Affine(tr.a, 0, tr.c, 0, tr.e, tr.f)
dy = RES * 111_320
resid = z - ndi.gaussian_filter(z, SIGMA_M / dy)
k = int(round(JANELA_M / dy)) | 1
m1 = ndi.uniform_filter(resid, k); m2 = ndi.uniform_filter(resid ** 2, k)
rug = np.sqrt(np.clip(m2 - m1 ** 2, 0, None))
top = cls > 0
interior = ndi.binary_erosion(top, iterations=k // 2 + 1)

# --- 2. polígonos do IBGE rasterizados na mesma grade
g = gpd.read_file(os.path.join(BASE, "dados", "ibge", "geom_area_jalapao.gpkg")).to_crs("EPSG:4326")
g["unidade"] = g["legenda"].str.lstrip("0123456789")
g["modelado"] = g["letra_simb"].fillna("—") + " · " + g["categoria"].fillna("sem modelado")
def raster_de(campo):
    cats = sorted(g[campo].fillna("—").unique())
    cod = {c: i + 1 for i, c in enumerate(cats)}
    arr = rasterize(((geom, cod[v]) for geom, v in zip(g.geometry, g[campo].fillna("—"))),
                    out_shape=(H, W), transform=tr, fill=0, dtype="uint16")
    return arr, ["(fora)"] + cats
comp, comp_n = raster_de("compartime")
unid, unid_n = raster_de("unidade")
mod, mod_n = raster_de("modelado")

def tabela(mask, arr, nomes, nome_col):
    v, c = np.unique(arr[mask], return_counts=True)
    tot = c.sum()
    return sorted(({nome_col: nomes[i], "frac": round(n / tot, 3), "km2": round(n * 0.0083, 0)}
                   for i, n in zip(v, c)), key=lambda r: -r["frac"])

def salvar(nome, linhas):
    with open(os.path.join(SAIDA, nome), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0])); w.writeheader(); w.writerows(linhas)

# Q1a: topos do MDE por compartimento; Q1b: Chapadas do IBGE cobertas por topo
q1 = [dict(recorte="topo MDE", **r) for r in tabela(top, comp, comp_n, "compartimento")]
q1 += [dict(recorte="fora de topo", **r) for r in tabela(~top, comp, comp_n, "compartimento")]
for i, nome in enumerate(comp_n):
    if i == 0: continue
    m = comp == i
    q1.append(dict(recorte=f"{nome} (IBGE): fração que é topo no MDE", compartimento=nome,
                   frac=round(float(top[m].mean()), 3), km2=round(m.sum() * 0.0083, 0)))
salvar("ibge_compartimentos_q1.csv", q1)

# Q2: cada topo do MDE (≥5 km² no recorte): compartimento, unidade e modelado dominantes
lab, n = ndi.label(top, np.ones((3, 3)))
q2 = []
for i in range(1, n + 1):
    m = lab == i
    if m.sum() < MIN_PX: continue
    yy, xx = np.nonzero(m)
    def dom(arr, nomes):
        v, c = np.unique(arr[m], return_counts=True); j = c.argmax()
        return nomes[v[j]], round(c[j] / c.sum(), 2)
    cn, cf = dom(comp, comp_n); un, uf = dom(unid, unid_n); mn, mf = dom(mod, mod_n)
    mi = interior & m
    q2.append(dict(lon=round(tr.c + xx.mean() * tr.a, 3), lat=round(tr.f + yy.mean() * tr.e, 3),
                   area_km2=round(m.sum() * 0.0083, 0), z_med=round(float(np.median(z[m]))),
                   rug_med=round(float(np.median(rug[mi if mi.sum() > 50 else m])), 1),
                   compartimento=cn, frac_comp=cf, unidade=un, frac_unid=uf, modelado=mn, frac_mod=mf))
q2.sort(key=lambda r: -r["area_km2"])
salvar("ibge_compartimentos_q2_topos.csv", q2)

# Q3: rugosidade no interior dos topos por modelado (e por nível)
q3 = []
for i, nome in enumerate(mod_n):
    for nivel, mk in (("alto ≥700 m", z >= Z_CORTE), ("baixo <700 m", z < Z_CORTE)):
        m = interior & (mod == i) & mk
        if m.sum() < 300: continue
        v = rug[m]
        q3.append(dict(modelado=nome, nivel=nivel, km2=round(m.sum() * 0.0083, 0),
                       rug_mediana=round(float(np.median(v)), 2), rug_p25=round(float(np.percentile(v, 25)), 2),
                       rug_p75=round(float(np.percentile(v, 75)), 2)))
q3.sort(key=lambda r: (r["nivel"], r["rug_mediana"]))
salvar("ibge_compartimentos_q3_rugosidade.csv", q3)

# Q4: dentro de cada topo grande que cruza mais de um compartimento, a rugosidade muda junto com ele?
q4 = []
for i in range(1, n + 1):
    m = lab == i
    if m.sum() < 20 * MIN_PX: continue                      # só topos ≥ ~100 km²
    for j, nome in enumerate(comp_n):
        mm = interior & m & (comp == j)
        if mm.sum() < 300: continue
        yy, xx = np.nonzero(m)
        q4.append(dict(topo_lon=round(tr.c + xx.mean() * tr.a, 3), topo_lat=round(tr.f + yy.mean() * tr.e, 3),
                       compartimento=nome, km2=round(mm.sum() * 0.0083, 0), z_med=round(float(np.median(z[mm]))),
                       rug_mediana=round(float(np.median(rug[mm])), 2),
                       rug_p25=round(float(np.percentile(rug[mm], 25)), 2), rug_p75=round(float(np.percentile(rug[mm], 75)), 2)))
salvar("ibge_compartimentos_q4_dentro_do_topo.csv", q4)

# --- 3. mapa: compartimentos + contorno dos topos do MDE
cores = {"Chapadas": "#e9c46a", "Patamares": "#f4a261", "Planaltos": "#c08497", "Depressões": "#8ab17d",
         "Serras": "#7b5e57", "Planícies": "#4ea8de", "Tabuleiros": "#d4a373", "Corpo d'água continental": "#1d3557"}
rgb = np.zeros((H, W, 4))
for i, nome in enumerate(comp_n):
    if nome in cores:
        rgb[comp == i] = matplotlib.colors.to_rgba(cores[nome], .75)
gy, gx = np.gradient(z)
shade = np.clip(0.6 + 0.4 * (-gx - gy) / (np.hypot(gx, gy) + 5), 0, 1)
ext = [BBOX[0], BBOX[2], BBOX[1], BBOX[3]]
fig, ax = plt.subplots(figsize=(14, 10), dpi=150)
ax.imshow(shade, cmap="gray", extent=ext)
ax.imshow(rgb, extent=ext, interpolation="nearest")
ax.contour(top.astype(int), levels=[.5], colors="k", linewidths=.7, extent=ext, origin="upper")
ax.contour((cls == 2).astype(int), levels=[.5], colors="#d1145a", linewidths=.9, extent=ext, origin="upper")
ax.legend(handles=[Patch(color=c, label=n) for n, c in cores.items() if n in comp_n] +
          [Patch(facecolor="none", edgecolor="k", label="topo detectado no MDE"),
           Patch(facecolor="none", edgecolor="#d1145a", label="borda escarpada (MDE)")],
          loc="lower left", fontsize=8, framealpha=.92)
ax.set_title("Compartimentos de relevo IBGE 1:250.000 (v2026) × topos detectados no MDE — Jalapão", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(SAIDA, "ibge_compartimentos_mapa.png")); plt.close()

pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 45)
print(pd.DataFrame(q1).to_string()); print(pd.DataFrame(q2).head(25).to_string()); print(pd.DataFrame(q3).to_string()); print(pd.DataFrame(q4).to_string())
