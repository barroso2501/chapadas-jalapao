#!/usr/bin/env python3
"""
comparacao_ibge.py
------------------
Compara as bordas escarpadas detectadas no MDE (scripts 1 e 4) com as formas de relevo
LINEARES e PONTUAIS do mapeamento geomorfológico 1:250.000 do IBGE (versão 2026).

Perguntas
  P1 (cobertura): quanto do comprimento das escarpas/ressaltos do IBGE no recorte tem uma
     escarpa detectada no MDE por perto?
  P2 (precisão): quanto da borda escarpada detectada no MDE tem uma linha do IBGE por perto?
  P3 (mesas): os "morros testemunho (mesa)" do IBGE caem sobre topos detectados?

Entradas : dados/topodata/*ZN.tif, saida/classes_topo_borda.tif,
           dados/ibge/geom_linha_simbolizada/*.shp, dados/ibge/geom_ponto_simbolizado/*.shp
Saídas   : saida/ibge_comparacao.csv, saida/ibge_mesas.csv, saida/ibge_comparacao_mapa.png
"""
import os, glob, csv
import numpy as np, rasterio, geopandas as gpd
from rasterio.merge import merge
from rasterio.enums import Resampling
from scipy import ndimage as ndi
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # raiz do repositório
SAIDA, IBGE = os.path.join(BASE, "saida"), os.path.join(BASE, "dados", "ibge")
BBOX = (-47.6, -11.2, -45.6, -9.8)
RES = 3 / 3600
SLOPE_ESCARPA, ALCANCE_ESCARPA_M = 20.0, 800     # mesma definição de escarpa do script 4
TOLERANCIAS_M = (500, 1000, 2000)                # 1:250.000 → 1 mm no mapa = 250 m no terreno
PASSO_AMOSTRA_M = 45                             # densificação das linhas para medir distância

# grupos de formas lineares do IBGE (nomes exatamente como no campo forma_simb)
GRUPOS = {
    "escarpa (erosiva, monoclinal, de falha)": ["escarpa erosiva", "escarpa em relevo monoclinal",
                                                "escarpa adaptada à falha"],
    "borda de patamar estrutural": ["borda de patamar estrutural"],
    "ressalto": ["ressalto"],
}
CORES = {"escarpa (erosiva, monoclinal, de falha)": "#ffffff", "borda de patamar estrutural": "#3fa7ff",
         "ressalto": "#ff9f1c"}

# --- 1. camadas do MDE no recorte (~90 m)
srcs = [rasterio.open(f) for f in sorted(glob.glob(os.path.join(BASE, "dados", "topodata", "*ZN.tif")))]
z, tr = merge(srcs, bounds=BBOX, res=RES, resampling=Resampling.average, nodata=-9999)
for s in srcs: s.close()
z = z[0].astype("float64")
with rasterio.open(os.path.join(SAIDA, "classes_topo_borda.tif")) as c:
    cls = c.read(1)
H = min(z.shape[0], cls.shape[0]); W = min(z.shape[1], cls.shape[1])
z, cls = z[:H, :W], cls[:H, :W]
dy = RES * 111_320; dx = dy * np.cos(np.radians(-10.5))
gy, gx = np.gradient(z)
slope = 100 * np.hypot(gx / dx, gy / dy)
top = cls > 0
borda_esc = cls == 2
escarpa = (slope >= SLOPE_ESCARPA) & ~top & ndi.binary_dilation(
    borda_esc, iterations=int(round(ALCANCE_ESCARPA_M / dy)))
mde_esc = borda_esc | escarpa                                        # borda + face escarpada
# distância (m) de cada pixel até a escarpa detectada (EDT anisotrópico: dx ≠ dy)
dist_mde = ndi.distance_transform_edt(~mde_esc, sampling=(dy, dx))

def rc(lon, lat):
    """lon/lat → linha/coluna fracionárias da grade."""
    return (lat - tr.f) / tr.e - 0.5, (lon - tr.c) / tr.a - 0.5

# --- 2. formas lineares do IBGE no recorte (SIRGAS 2000 ≈ WGS84 nesta escala)
lin = gpd.read_file(os.path.join(IBGE, "geom_linha_simbolizada", "geom_linha_simbolizada.shp"), bbox=BBOX)
lin = lin.clip(gpd.GeoSeries.from_xy([BBOX[0], BBOX[2]], [BBOX[1], BBOX[3]], crs=lin.crs).total_bounds)
lin = lin.explode(index_parts=False)
lin_m = lin.to_crs(5880)                                             # Policônica SIRGAS: comprimentos em m

def amostrar(geom_m, geom_g):
    """Pontos a cada PASSO_AMOSTRA_M ao longo da linha → (lon, lat) para ler a grade."""
    L = geom_m.length
    if L == 0: return np.empty((0, 2))
    fr = np.linspace(0, 1, max(2, int(L // PASSO_AMOSTRA_M) + 1))
    pts = [geom_g.interpolate(f, normalized=True) for f in fr]
    return np.array([[p.x, p.y] for p in pts])

linhas_rast = {g: np.zeros((H, W), bool) for g in GRUPOS}
linhas = []
resumo = []
for g, formas in GRUPOS.items():
    sel = lin["forma_simb"].isin(formas)
    dists, comp = [], 0.0
    for gg, gm in zip(lin.geometry[sel], lin_m.geometry[sel]):
        P = amostrar(gm, gg)
        if not len(P): continue
        r, c_ = rc(P[:, 0], P[:, 1])
        ok = (r >= 0) & (r <= H - 1) & (c_ >= 0) & (c_ <= W - 1)
        ri, ci = np.round(r[ok]).astype(int), np.round(c_[ok]).astype(int)
        dists.append(dist_mde[ri, ci]); linhas_rast[g][ri, ci] = True
        comp += gm.length
        linhas.append((g, gg))
    d = np.concatenate(dists) if dists else np.array([])
    row = dict(pergunta="P1 linha IBGE com escarpa do MDE por perto", grupo=g,
               comprimento_km=round(comp / 1000, 1))
    for t in TOLERANCIAS_M:
        row[f"frac_ate_{t}m"] = round(float((d <= t).mean()), 3) if d.size else None
    resumo.append(row)

# P2: fração da borda escarpada do MDE com alguma linha do IBGE por perto
qualquer = np.zeros((H, W), bool)
for g in GRUPOS: qualquer |= linhas_rast[g]
for nome, alvo in (("qualquer forma linear", qualquer),
                   ("só escarpas", linhas_rast["escarpa (erosiva, monoclinal, de falha)"]),
                   ("só ressalto", linhas_rast["ressalto"])):
    dist_ibge = ndi.distance_transform_edt(~alvo, sampling=(dy, dx))
    v = dist_ibge[borda_esc]
    row = dict(pergunta="P2 borda escarpada do MDE com linha IBGE por perto", grupo=nome,
               comprimento_km=round(float(borda_esc.sum() * dy / 1000), 1))
    for t in TOLERANCIAS_M:
        row[f"frac_ate_{t}m"] = round(float((v <= t).mean()), 3)
    resumo.append(row)

with open(os.path.join(SAIDA, "ibge_comparacao.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(resumo[0])); w.writeheader(); w.writerows(resumo)

# --- 3. P3: morros testemunho (mesa) do IBGE × topos do MDE
pts = gpd.read_file(os.path.join(IBGE, "geom_ponto_simbolizado", "geom_ponto_simbolizado.shp"), bbox=BBOX)
dist_top = ndi.distance_transform_edt(~top, sampling=(dy, dx))
mesas = []
for _, p in pts.iterrows():
    r, c_ = rc(p.geometry.x, p.geometry.y)
    if not (0 <= r <= H - 1 and 0 <= c_ <= W - 1): continue
    ri, ci = int(round(r)), int(round(c_))
    mesas.append(dict(forma=p["forma_simb"], lon=round(p.geometry.x, 4), lat=round(p.geometry.y, 4),
                      z_m=round(float(z[ri, ci])), dist_topo_m=round(float(dist_top[ri, ci])),
                      dist_escarpa_mde_m=round(float(dist_mde[ri, ci]))))
with open(os.path.join(SAIDA, "ibge_mesas.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(mesas[0])); w.writeheader(); w.writerows(mesas)

# --- 4. mapa de sobreposição
az, alt = np.radians(315), np.radians(40)
asp = np.arctan2(-gx / dx, gy / dy); sl = np.arctan(np.hypot(gx / dx, gy / dy) * 4)
shade = np.clip(np.sin(alt) * np.cos(sl) + np.cos(alt) * np.sin(sl) * np.cos(az - asp), 0, 1)
ext = [BBOX[0], BBOX[2], BBOX[1], BBOX[3]]
fig, ax = plt.subplots(figsize=(14, 10), dpi=150)
ax.imshow(shade, cmap="gray", extent=ext, vmin=.1, vmax=1)
ov = np.zeros((H, W, 4)); ov[top] = (0.95, 0.81, 0.33, 0.45); ov[ndi.binary_dilation(mde_esc)] = (0.91, 0.27, 0.56, 0.9)
ax.imshow(ov, extent=ext, interpolation="nearest")
for g, gg in linhas:
    xs, ys = gg.xy; ax.plot(xs, ys, color=CORES[g], lw=1.1 if g != "ressalto" else 1.3,
                            ls="-" if g != "ressalto" else (0, (4, 2)))
for f_, mk in (("morro testemunho", "^"), ("pontão", "o")):
    sel = pts[pts["forma_simb"] == f_]
    ax.scatter(sel.geometry.x, sel.geometry.y, marker=mk, s=36, c="#00e0c6", edgecolors="k", lw=.6, zorder=5)
ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3])
ax.legend(handles=[Patch(color=(0.95, 0.81, 0.33), alpha=.6, label="topo (MDE)"),
                   Patch(color=(0.91, 0.27, 0.56), label="escarpa (MDE)"),
                   Line2D([], [], color="#ffffff", lw=1.5, label="escarpa IBGE (erosiva/monoclinal/falha)"),
                   Line2D([], [], color="#3fa7ff", lw=1.5, label="borda de patamar estrutural IBGE"),
                   Line2D([], [], color="#ff9f1c", lw=1.5, ls=(0, (4, 2)), label="ressalto IBGE"),
                   Line2D([], [], marker="^", color="none", markerfacecolor="#00e0c6", markeredgecolor="k", label="morro testemunho (mesa) IBGE"),
                   Line2D([], [], marker="o", color="none", markerfacecolor="#00e0c6", markeredgecolor="k", label="pontão IBGE")],
          loc="lower left", fontsize=8, framealpha=.92)
ax.set_title("Bordas detectadas no MDE × formas lineares do mapeamento geomorfológico IBGE 1:250.000 (v2026) — Jalapão",
             fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(SAIDA, "ibge_comparacao_mapa.png")); plt.close()

for r_ in resumo: print(r_)
import collections
print(collections.Counter((m["forma"], m["dist_topo_m"] == 0) for m in mesas))
