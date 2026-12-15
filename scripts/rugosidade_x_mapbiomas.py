#!/usr/bin/env python3
"""
rugosidade_x_mapbiomas.py
-------------------------
Testa se a diferença de RUGOSIDADE entre topos (liso ~1 m × rugoso ~7 m) pode ser
artefato da cobertura do solo no DEM (SRTM = superfície, fev/2000).

Lógica dos testes
  T1 (estratificado): dentro de UMA mesma cobertura natural em 2000 (ex.: só savana),
     o contraste liso/rugoso persiste? Se sim, a cobertura não explica o padrão.
  T2 (dossel): a fração de formação florestal em 2000 aumenta a rugosidade, dentro de
     cada nível de topo?
  T3 (causalidade invertida): áreas naturais em 2000 convertidas até 2023 já eram
     lisas em 2000? Se sim, o uso seguiu o relevo — não o contrário.

Entradas : ./dados/topodata/*ZN.tif (Topodata), ./saida/classes_topo_borda.tif,
           ./dados/mapbiomas/mb_jalapao_{1999,2000,2001,2023}.tif (MapBiomas cobertura 30 m)
Saídas   : ./saida/rug_x_mb_*.png, ./saida/rug_x_mb_resumo.csv
"""
import os, glob, csv, json
import numpy as np, rasterio
from rasterio.merge import merge
from rasterio.enums import Resampling
from rasterio.warp import reproject
from scipy import ndimage as ndi
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # raiz do repositório
SAIDA = os.path.join(BASE, "saida")
BBOX = (-47.6, -11.2, -45.6, -9.8)
RES = 3 / 3600
SIGMA_M, JANELA_M = 1000, 1500          # mesmos parâmetros de rugosidade_topos.py
Z_CORTE = 700                           # m — separa topos "altos" (~750-790) de "baixos" (<650)
DOMINANCIA = 0.8                        # fração mínima para chamar uma célula de 90 m de "pura"

# grupos de classes MapBiomas (legenda das coleções recentes)
GRUPOS = {
    "floresta": [3],
    "savana": [4],
    "campo_umido_aflor": [11, 12, 29],
    "nao_veg_natural": [23, 25],        # no Jalapão: areias expostas/dunas (natural)
    "agua": [33],
    "antropico": [9, 15, 20, 21, 24, 30, 31, 35, 36, 39, 40, 41, 46, 47, 48, 62, 75],
}

# --- 1. DEM e rugosidade na grade de ~90 m do recorte (igual ao script anterior)
srcs = [rasterio.open(f) for f in sorted(glob.glob(os.path.join(BASE, "dados", "topodata", "*ZN.tif")))]
z, tr = merge(srcs, bounds=BBOX, res=RES, resampling=Resampling.average, nodata=-9999)
for s in srcs: s.close()
z = z[0].astype("float64"); z[z < -9000] = np.nan
with rasterio.open(os.path.join(SAIDA, "classes_topo_borda.tif")) as c:
    cls = c.read(1)
H = min(z.shape[0], cls.shape[0]); W = min(z.shape[1], cls.shape[1])
z, cls = z[:H, :W], cls[:H, :W]
tr = rasterio.Affine(tr.a, 0, tr.c, 0, tr.e, tr.f)
dy = RES * 111_320
zf = np.where(np.isnan(z), np.nanmean(z), z)
resid = zf - ndi.gaussian_filter(zf, SIGMA_M / dy)
k = int(round(JANELA_M / dy)) | 1
m1 = ndi.uniform_filter(resid, k); m2 = ndi.uniform_filter(resid ** 2, k)
rug = np.sqrt(np.clip(m2 - m1 ** 2, 0, None))
top = cls > 0
interior = ndi.binary_erosion(top, iterations=k // 2 + 1)   # longe das bordas (sem escarpa na janela)
alto = interior & (zf >= Z_CORTE)
baixo = interior & (zf < Z_CORTE)

# --- 2. MapBiomas -> frações por grupo na grade de 90 m (média de indicadores 0/1)
def fracoes(ano):
    with rasterio.open(os.path.join(BASE, "dados", "mapbiomas", f"mb_jalapao_{ano}.tif")) as s:
        a = s.read(1); st, crs = s.transform, s.crs
    out = {}
    for g, cl in GRUPOS.items():
        ind = np.isin(a, cl).astype("float32")
        dst = np.zeros((H, W), "float32")
        reproject(ind, dst, src_transform=st, src_crs=crs, dst_transform=tr, dst_crs=crs,
                  resampling=Resampling.average)
        out[g] = dst
    return out, a, st

f00, a00, st = fracoes(2000)
f23, a23, _ = fracoes(2023)
a99 = rasterio.open(os.path.join(BASE, "dados", "mapbiomas", "mb_jalapao_1999.tif")).read(1)
a01 = rasterio.open(os.path.join(BASE, "dados", "mapbiomas", "mb_jalapao_2001.tif")).read(1)
estavel30 = ((a99 == a00) & (a01 == a00)).astype("float32")      # mesma classe 1999-2000-2001
del a99, a01
estavel = np.zeros((H, W), "float32")
reproject(estavel30, estavel, src_transform=st, src_crs="EPSG:4326", dst_transform=tr,
          dst_crs="EPSG:4326", resampling=Resampling.average)
ok = estavel >= 0.9                                              # célula de 90 m estável em torno de 2000

# --- 3. Testes
linhas = []
def resumo(nome, mask):
    v = rug[mask]
    if v.size < 200:
        linhas.append(dict(teste=nome, n_celulas=int(v.size), rug_mediana=None, rug_p25=None, rug_p75=None)); return
    linhas.append(dict(teste=nome, n_celulas=int(v.size), rug_mediana=round(float(np.median(v)), 2),
                       rug_p25=round(float(np.percentile(v, 25)), 2), rug_p75=round(float(np.percentile(v, 75)), 2)))

# T0: cobertura em 2000 nos dois níveis (descritivo)
comp = {}
for nivel, m in (("alto", alto & ok), ("baixo", baixo & ok)):
    comp[nivel] = {g: round(float(f00[g][m].mean()), 3) for g in GRUPOS}

# T1: contraste dentro de uma mesma cobertura natural pura em 2000
for g in ("savana", "campo_umido_aflor", "floresta"):
    pura = (f00[g] >= DOMINANCIA) & ok
    resumo(f"T1 {g} pura 2000 | topo alto", alto & pura)
    resumo(f"T1 {g} pura 2000 | topo baixo", baixo & pura)

# T2: efeito da fração florestal dentro de savana-dominante, por nível
for nivel, m in (("alto", alto), ("baixo", baixo)):
    base = m & ok & (f00["antropico"] < 0.05)
    resumo(f"T2 {nivel} | floresta<5%", base & (f00["floresta"] < 0.05))
    resumo(f"T2 {nivel} | floresta 5-30%", base & (f00["floresta"] >= 0.05) & (f00["floresta"] < 0.30))
    resumo(f"T2 {nivel} | floresta>=30%", base & (f00["floresta"] >= 0.30))

# T3: natural em 2000 -> antrópico em 2023 (rugosidade medida no DEM de 2000)
nat00 = (f00["antropico"] < 0.05) & ok
conv = nat00 & (f23["antropico"] >= DOMINANCIA)
perm = nat00 & (f23["antropico"] < 0.05)
for nivel, m in (("alto", alto), ("baixo", baixo), ("todos", interior)):
    resumo(f"T3 {nivel} | convertido até 2023", m & conv)
    resumo(f"T3 {nivel} | natural em 2000 e 2023", m & perm)

with open(os.path.join(SAIDA, "rug_x_mb_resumo.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(linhas[0])); w.writeheader(); w.writerows(linhas)
json.dump(comp, open(os.path.join(SAIDA, "rug_x_mb_composicao2000.json"), "w"), indent=2)
for l in linhas: print(l)
print(json.dumps(comp, indent=1))
print("fração de células interiores estáveis 1999-2001:", round(float(ok[interior].mean()), 3))

# --- 4. Figuras: cobertura 2000 e 2023 com contorno dos topos + rugosidade
cores = {0: (1, 1, 1, 0), 1: "#1f6b2a", 2: "#b5c95a", 3: "#d9c07a", 4: "#f2e6c4", 5: "#4a90d9", 6: "#d1495b"}
def simplifica(f):
    stack = np.stack([f[g] for g in GRUPOS]); return np.where(stack.sum(0) > 0, stack.argmax(0) + 1, 0)
from matplotlib.colors import ListedColormap
cmap = ListedColormap([cores[i] for i in range(7)])
ext = [BBOX[0], BBOX[2], BBOX[1], BBOX[3]]
fig, axs = plt.subplots(1, 3, figsize=(20, 6.5), dpi=120)
for ax, f, t in ((axs[0], f00, "MapBiomas 2000 (ano do SRTM)"), (axs[1], f23, "MapBiomas 2023 (controle)")):
    ax.imshow(simplifica(f), cmap=cmap, vmin=0, vmax=6, extent=ext, interpolation="nearest")
    ax.contour(top.astype(int), levels=[.5], colors="k", linewidths=.4, extent=ext, origin="upper")
    ax.set_title(t, fontsize=10)
im = axs[2].imshow(np.where(top, rug, np.nan), cmap="magma_r", vmin=0, vmax=15, extent=ext)
axs[2].set_title("Rugosidade nos topos (m) — DEM de fev/2000", fontsize=10)
plt.colorbar(im, ax=axs[2], shrink=.8)
from matplotlib.patches import Patch
axs[0].legend(handles=[Patch(color=cores[i + 1], label=g) for i, g in enumerate(GRUPOS)],
              loc="lower left", fontsize=7, framealpha=.9)
fig.tight_layout(); fig.savefig(os.path.join(SAIDA, "rug_x_mb_mapas.png")); plt.close()

# boxplots T1 e T3
fig, axs = plt.subplots(1, 2, figsize=(13, 5), dpi=120)
def box(ax, pares, titulo):
    dados = [rug[m] for _, m in pares]; ax.boxplot(dados, showfliers=False)
    ax.set_xticks(range(1, len(pares) + 1)); ax.set_xticklabels([p[0] for p in pares], rotation=25, ha="right", fontsize=8)
    ax.set_ylabel("rugosidade (m)"); ax.set_title(titulo, fontsize=10)
sav = (f00["savana"] >= DOMINANCIA) & ok; cam = (f00["campo_umido_aflor"] >= DOMINANCIA) & ok
box(axs[0], [("savana · alto", alto & sav), ("savana · baixo", baixo & sav),
             ("campo · alto", alto & cam), ("campo · baixo", baixo & cam)],
    "T1 — mesma cobertura (2000), níveis diferentes")
box(axs[1], [("alto · convertido", alto & conv), ("alto · natural", alto & perm),
             ("baixo · convertido", baixo & conv), ("baixo · natural", baixo & perm)],
    "T3 — natural em 2000: convertido até 2023 × permaneceu natural")
fig.tight_layout(); fig.savefig(os.path.join(SAIDA, "rug_x_mb_testes.png")); plt.close()
