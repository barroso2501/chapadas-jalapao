#!/usr/bin/env python3
"""
teste_limite_rugosidade.py
--------------------------
Teste de POSIÇÃO: o limite Chapadas/Patamares do IBGE (1:250.000 v2026), nos trechos SEM escarpa,
fica perto de uma isolinha de rugosidade do MDE? E mais perto do que o acaso?

Procedimento
  1. Extrai a divisa comum entre polígonos "Chapadas" e "Patamares" no recorte.
  2. Amostra a divisa a cada 90 m e separa os trechos COM escarpa (a até 1 km de escarpa detectada
     no MDE) dos trechos SEM escarpa (bordas graduais).
  3. Para limiares de rugosidade T = 2 a 7 m, traça a isolinha rug = T e mede a distância de
     cada ponto da divisa até ela.
  4. Modelo nulo: desloca a divisa inteira em direção e distância aleatórias (3–12 km), 300 vezes,
     e recalcula a distância mediana. p = fração de deslocamentos com mediana ≤ a observada.

Entradas: dados/topodata/*ZN.tif, saida/classes_topo_borda.tif, dados/ibge/geom_area_jalapao.gpkg
Saídas  : saida/teste_limite_rugosidade.csv, saida/teste_limite_rugosidade_mapa.png
"""
import os, glob, csv
import numpy as np, rasterio, geopandas as gpd
from rasterio.merge import merge
from rasterio.enums import Resampling
from shapely.ops import unary_union
from shapely.geometry import box
from scipy import ndimage as ndi
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # raiz do repositório
SAIDA = os.path.join(BASE, "saida")
BBOX = (-47.6, -11.2, -45.6, -9.8)
RES = 3 / 3600
SIGMA_M, JANELA_M = 1000, 1500                 # rugosidade: mesmos parâmetros dos scripts 2, 3 e 7
SLOPE_ESCARPA, ALCANCE_ESCARPA_M = 20.0, 800   # escarpa: mesma definição dos scripts 4 e 6
BUFFER_ESCARPA_M = 1000                        # trecho da divisa "com escarpa" se a escarpa está a ≤ 1 km
LIMIARES = (2.0, 3.0, 4.0, 5.0, 6.0, 7.0)
N_NULO, DESLOC_KM = 300, (3, 12)
rng = np.random.default_rng(20261216)          # semente fixa: resultado reprodutível

# --- 1. MDE, rugosidade e escarpa
srcs = [rasterio.open(f) for f in sorted(glob.glob(os.path.join(BASE, "dados", "topodata", "*ZN.tif")))]
z, tr = merge(srcs, bounds=BBOX, res=RES, resampling=Resampling.average, nodata=-9999)
for s in srcs: s.close()
z = z[0].astype("float64")
with rasterio.open(os.path.join(SAIDA, "classes_topo_borda.tif")) as c:
    cls = c.read(1)
H = min(z.shape[0], cls.shape[0]); W = min(z.shape[1], cls.shape[1])
z, cls = z[:H, :W], cls[:H, :W]
dy = RES * 111_320; dx = dy * np.cos(np.radians(-10.5))
resid = z - ndi.gaussian_filter(z, SIGMA_M / dy)
k = int(round(JANELA_M / dy)) | 1
m1 = ndi.uniform_filter(resid, k); m2 = ndi.uniform_filter(resid ** 2, k)
rug = np.sqrt(np.clip(m2 - m1 ** 2, 0, None))
gy, gx = np.gradient(z)
slope = 100 * np.hypot(gx / dx, gy / dy)
top = cls > 0
escarpa = (cls == 2) | ((slope >= SLOPE_ESCARPA) & ~top &
                        ndi.binary_dilation(cls == 2, iterations=int(round(ALCANCE_ESCARPA_M / dy))))
dist_esc = ndi.distance_transform_edt(~escarpa, sampling=(dy, dx))

# --- 2. divisa Chapadas/Patamares
g = gpd.read_file(os.path.join(BASE, "dados", "ibge", "geom_area_jalapao.gpkg")).to_crs("EPSG:4326")
chap = unary_union(g.loc[g["compartime"] == "Chapadas", "geometry"])
pat = unary_union(g.loc[g["compartime"] == "Patamares", "geometry"])
divisa = chap.boundary.intersection(pat.buffer(1e-4)).intersection(box(*BBOX))
linhas = [l for l in getattr(divisa, "geoms", [divisa]) if l.geom_type in ("LineString", "MultiLineString")]
pts = []
for l in linhas:
    for seg in getattr(l, "geoms", [l]):
        n = max(2, int(seg.length / RES))                     # ~1 ponto por pixel de 90 m
        for f in np.linspace(0, 1, n):
            p = seg.interpolate(f, normalized=True); pts.append((p.x, p.y))
pts = np.array(pts)
r = (pts[:, 1] - tr.f) / tr.e - 0.5; c_ = (pts[:, 0] - tr.c) / tr.a - 0.5
ok = (r >= 3) & (r <= H - 4) & (c_ >= 3) & (c_ <= W - 4)
r, c_, pts = r[ok], c_[ok], pts[ok]
ri, ci = np.round(r).astype(int), np.round(c_).astype(int)
sem_esc = dist_esc[ri, ci] > BUFFER_ESCARPA_M
print(f"divisa: {len(pts)} pontos (~{len(pts) * dy / 1000:.0f} km); sem escarpa: {sem_esc.mean():.0%}")

# --- 3. distâncias às isolinhas de rugosidade, observadas e sob o modelo nulo
linhas_csv = []
isos = {}
for T in LIMIARES:
    liso = rug < T
    iso = liso & ~ndi.binary_erosion(liso)                    # borda da região lisa = isolinha rug=T
    iso[:3, :] = iso[-3:, :] = False; iso[:, :3] = iso[:, -3:] = False
    isos[T] = iso
    d_iso = ndi.distance_transform_edt(~iso, sampling=(dy, dx))
    for nome, sel in (("sem escarpa (borda gradual)", sem_esc), ("com escarpa", ~sem_esc)):
        if sel.sum() < 30: continue
        d_obs = d_iso[ri[sel], ci[sel]]
        med_obs = float(np.median(d_obs))
        # nulo: mesma forma de divisa, deslocada
        nulos = []
        for _ in range(N_NULO):
            ang = rng.uniform(0, 2 * np.pi); dist = rng.uniform(*DESLOC_KM) * 1000
            rr = np.round(r[sel] - dist * np.cos(ang) / dy).astype(int)
            cc = np.round(c_[sel] + dist * np.sin(ang) / dx).astype(int)
            v = (rr >= 0) & (rr < H) & (cc >= 0) & (cc < W)
            if v.mean() < 0.5: continue
            nulos.append(np.median(d_iso[rr[v], cc[v]]))
        nulos = np.array(nulos)
        linhas_csv.append(dict(
            limiar_rug_m=T, trecho=nome, n_pontos=int(sel.sum()), km=round(sel.sum() * dy / 1000),
            dist_mediana_m=round(med_obs), frac_ate_500m=round(float((d_obs <= 500).mean()), 3),
            frac_ate_1km=round(float((d_obs <= 1000).mean()), 3), frac_ate_2km=round(float((d_obs <= 2000).mean()), 3),
            nulo_mediana_m=round(float(np.median(nulos))), nulo_p05_m=round(float(np.percentile(nulos, 5))),
            p_valor=round(float((nulos <= med_obs).mean()), 3), n_nulo=len(nulos)))
with open(os.path.join(SAIDA, "teste_limite_rugosidade.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(linhas_csv[0])); w.writeheader(); w.writerows(linhas_csv)
for l in linhas_csv: print(l)

# --- 4. mapa: rugosidade, isolinha T=3 m e divisa IBGE colorida por tipo de trecho
ext = [BBOX[0], BBOX[2], BBOX[1], BBOX[3]]
fig, ax = plt.subplots(figsize=(14, 10), dpi=150)
im = ax.imshow(np.clip(rug, 0, 15), cmap="magma_r", extent=ext, alpha=.85)
plt.colorbar(im, ax=ax, shrink=.6, label="rugosidade (m)")
ax.contour(rug, levels=[3.0], colors="#00b4d8", linewidths=1.0, extent=ext, origin="upper")
ax.scatter(pts[~sem_esc, 0], pts[~sem_esc, 1], s=1.5, c="#1b1b1b", lw=0)
ax.scatter(pts[sem_esc, 0], pts[sem_esc, 1], s=2.5, c="#7cfc00", lw=0)
ax.legend(handles=[Line2D([], [], color="#00b4d8", lw=1.5, label="isolinha de rugosidade 3 m (MDE)"),
                   Line2D([], [], color="#7cfc00", lw=3, label="divisa Chapadas/Patamares IBGE — sem escarpa"),
                   Line2D([], [], color="#1b1b1b", lw=3, label="divisa Chapadas/Patamares IBGE — com escarpa")],
          loc="lower left", fontsize=8, framealpha=.92)
ax.set_title("Teste de posição: divisa Chapadas/Patamares (IBGE) × isolinha de rugosidade (MDE) — Jalapão", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(SAIDA, "teste_limite_rugosidade_mapa.png")); plt.close()

# --- 5. Perfil transversal: rugosidade em função da distância ASSINADA à divisa
#        (+ = lado Chapadas, − = lado Patamares), separado por tipo de trecho.
#        Mostra se a transição liso→rugoso está centrada na divisa, deslocada ou difusa.
from rasterio.features import rasterize
lado_chap = rasterize([(chap, 1)], out_shape=(H, W), transform=tr, fill=0, dtype="uint8").astype(bool)
tipo_div = np.zeros((H, W), "uint8")                 # 1 = divisa sem escarpa, 2 = com escarpa
tipo_div[ri[sem_esc], ci[sem_esc]] = 1
tipo_div[ri[~sem_esc], ci[~sem_esc]] = 2
dist_div, (ir, ic) = ndi.distance_transform_edt(tipo_div == 0, sampling=(dy, dx), return_indices=True)
tipo_mais_prox = tipo_div[ir, ic]
assinada = np.where(lado_chap, dist_div, -dist_div)
bins = np.arange(-10000, 10001, 500)
perfil = []
for t, nome in ((1, "sem escarpa (borda gradual)"), (2, "com escarpa")):
    m = (tipo_mais_prox == t) & (np.abs(assinada) <= 10000)
    idx = np.digitize(assinada[m], bins)
    v = rug[m]
    for b in range(1, len(bins)):
        sel = idx == b
        if sel.sum() < 50: continue
        perfil.append(dict(trecho=nome, dist_centro_m=int((bins[b - 1] + bins[b]) / 2),
                           n=int(sel.sum()), rug_mediana=round(float(np.median(v[sel])), 2),
                           rug_p25=round(float(np.percentile(v[sel], 25)), 2),
                           rug_p75=round(float(np.percentile(v[sel], 75)), 2)))
with open(os.path.join(SAIDA, "teste_limite_rugosidade_perfil.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(perfil[0])); w.writeheader(); w.writerows(perfil)

fig, ax = plt.subplots(figsize=(10, 5), dpi=140)
for nome, cor in (("sem escarpa (borda gradual)", "#2a9d8f"), ("com escarpa", "#9d0208")):
    pp = [p for p in perfil if p["trecho"] == nome]
    x = [p["dist_centro_m"] / 1000 for p in pp]
    ax.plot(x, [p["rug_mediana"] for p in pp], color=cor, lw=2, label=nome)
    ax.fill_between(x, [p["rug_p25"] for p in pp], [p["rug_p75"] for p in pp], color=cor, alpha=.15)
ax.axvline(0, color="k", lw=.8)
ax.text(0.3, ax.get_ylim()[1] * .92, "lado Chapadas →", fontsize=9); ax.text(-0.3, ax.get_ylim()[1] * .92, "← lado Patamares", fontsize=9, ha="right")
ax.set_xlabel("distância à divisa IBGE Chapadas/Patamares (km)"); ax.set_ylabel("rugosidade (m) — mediana e quartis")
ax.legend(loc="center left", fontsize=9); ax.set_title("Rugosidade ao atravessar a divisa Chapadas/Patamares", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(SAIDA, "teste_limite_rugosidade_perfil.png")); plt.close()
for p in perfil:
    if p["dist_centro_m"] % 1000 == 250 or True: pass
print([(p["dist_centro_m"], p["rug_mediana"]) for p in perfil if p["trecho"].startswith("sem")])
print([(p["dist_centro_m"], p["rug_mediana"]) for p in perfil if p["trecho"].startswith("com")])
