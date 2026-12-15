#!/usr/bin/env python3
"""
rugosidade_topos.py
-------------------
Complemento a chapadas_bordas.py. Usa o mesmo mosaico Topodata ZN (~90 m) e a máscara
de topos (saida/classes_topo_borda.tif) para:
  1. medir a RUGOSIDADE dentro dos topos (desvio-padrão do relevo residual em ~1,5 km),
  2. traçar perfis O-L que mostram a posição do topo 1484 em relação aos vizinhos.
Entradas: ./dados/topodata/*ZN.tif (baixadas por chapadas_bordas.py) e ./saida/classes_topo_borda.tif
Saídas  : ./saida/rugosidade_topos.png, ./saida/perfis_1484.png, ./saida/rugosidade_resumo.csv
"""
import os, csv, glob
import numpy as np, rasterio
from rasterio.merge import merge
from rasterio.enums import Resampling
from scipy import ndimage as ndi
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # raiz do repositório
SAIDA = os.path.join(BASE, "saida")
BBOX = (-47.6, -11.2, -45.6, -9.8)
RES = 3 / 3600
SIGMA_M = 1000     # escala do relevo "regional" removido (m)
JANELA_M = 1500    # janela onde se mede a variabilidade local (m)

# --- mosaico só do recorte (a máscara de topos já foi calculada com domínio ampliado)
srcs = [rasterio.open(f) for f in sorted(glob.glob(os.path.join(BASE, "dados", "topodata", "*ZN.tif")))]
z, tr = merge(srcs, bounds=BBOX, res=RES, resampling=Resampling.average, nodata=-9999)
for s in srcs: s.close()
z = z[0].astype("float64"); z[z < -9000] = np.nan
with rasterio.open(os.path.join(SAIDA, "classes_topo_borda.tif")) as c:
    cls = c.read(1)
H = min(z.shape[0], cls.shape[0]); W = min(z.shape[1], cls.shape[1])  # proteção a 1 px de diferença
z, cls = z[:H, :W], cls[:H, :W]
top = cls > 0
dy = RES * 111_320

# --- rugosidade: tira a tendência suave (gaussiana ~1 km) e mede o desvio-padrão local
zf = np.where(np.isnan(z), np.nanmean(z), z)
resid = zf - ndi.gaussian_filter(zf, SIGMA_M / dy)
k = int(round(JANELA_M / dy)) | 1
m1 = ndi.uniform_filter(resid, k); m2 = ndi.uniform_filter(resid ** 2, k)
rug = np.sqrt(np.clip(m2 - m1 ** 2, 0, None))           # m
gy, gx = np.gradient(zf)
slope = 100 * np.hypot(gx / (dy * np.cos(np.radians(-10.5))), gy / dy)

# --- resumo por topo (rótulos refeitos no recorte; tamanho mínimo 5 km² ~ 600 px)
lab, n = ndi.label(top, np.ones((3, 3)))
rows = []
for i in range(1, n + 1):
    m = lab == i
    if m.sum() < 600: continue
    yy, xx = np.nonzero(m)
    # interior: afasta meia janela do limite, para a escarpa não contaminar a medida
    mi = ndi.binary_erosion(m, iterations=k // 2 + 1)
    interior_ok = mi.sum() >= 50
    mm = mi if interior_ok else m
    rows.append(dict(rotulo_local=i, area_km2=round(float(m.sum()) * 0.0083, 1),
                     lon_c=round(float(tr.c + xx.mean() * tr.a), 3), lat_c=round(float(tr.f + yy.mean() * tr.e), 3),
                     z_med=round(float(np.nanmedian(z[m])), 0),
                     rug_med_m=round(float(np.median(rug[mm])), 2),
                     rug_p90_m=round(float(np.percentile(rug[mm], 90)), 2),
                     so_interior=interior_ok,
                     declive_med=round(float(np.median(slope[m])), 2)))
rows.sort(key=lambda r: -r["area_km2"])
with open(os.path.join(SAIDA, "rugosidade_resumo.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

# --- mapa de rugosidade só nos topos
ext = [BBOX[0], BBOX[2], BBOX[1], BBOX[3]]
fig, ax = plt.subplots(figsize=(13, 9.5), dpi=130)
ax.imshow(zf, cmap="gray", extent=ext, alpha=.5)
im = ax.imshow(np.where(top, rug, np.nan), cmap="magma_r", vmin=0, vmax=np.nanpercentile(rug[top], 98), extent=ext)
plt.colorbar(im, ax=ax, shrink=.7, label="rugosidade (desvio-padrão do relevo residual, m)")
ax.set_title(f"Rugosidade dentro dos topos — resíduo de gaussiana {SIGMA_M} m, janela {JANELA_M} m (Topodata ~90 m)", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(SAIDA, "rugosidade_topos.png")); plt.close()

# --- perfis O-L cruzando o topo 1484 (≈ -46.85, -10.4 a -11.0)
fig, ax = plt.subplots(figsize=(11, 5), dpi=130)
lons = tr.c + (np.arange(W) + .5) * tr.a
for lat in (-10.45, -10.7, -10.95):
    r = int((lat - tr.f) / tr.e)
    zz = ndi.uniform_filter1d(zf[r], 5)
    ax.plot(lons, zz, lw=1, label=f"{lat}°")
    ax.fill_between(lons, 250, 850, where=top[r], alpha=.06, color="goldenrod")
ax.set_xlim(-47.6, -45.6); ax.set_ylim(250, 850)
ax.set_xlabel("Longitude"); ax.set_ylabel("Altitude (m)")
ax.set_title("Perfis O–L (faixas amarelas = trechos classificados como topo em alguma das linhas)", fontsize=9)
ax.legend(title="latitude"); fig.tight_layout(); fig.savefig(os.path.join(SAIDA, "perfis_1484.png")); plt.close()
for r in rows[:12]: print(r)
