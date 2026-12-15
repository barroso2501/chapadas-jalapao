#!/usr/bin/env python3
"""
ridgeline_chapadas.py
---------------------
Mapa de linhas de crista (perfis O–L empilhados, estilo "joy plot") do recorte do Jalapão,
adaptado para mostrar chapadas com duas classes visuais:
  - TOPO   : faixa amarela sob a linha, que ESMAECE perto das bordas graduais
             (onde o limite é interpretação, não ruptura)
  - ESCARPA: traço magenta na face íngreme abaixo das bordas escarpadas

Entradas: dados/topodata/*ZN.tif e saida/classes_topo_borda.tif (gerado por chapadas_bordas.py)
Saídas  : saida/ridgeline_chapadas_jalapao.png e .pdf (vetorial, editável)
"""
import os, glob
import numpy as np, rasterio
from rasterio.merge import merge
from rasterio.enums import Resampling
from scipy import ndimage as ndi
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import to_rgba
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # raiz do repositório
SAIDA = os.path.join(BASE, "saida")

# ---------------------------------------------------------------------------
# Parâmetros de desenho
# ---------------------------------------------------------------------------
BBOX = (-47.6, -11.2, -45.6, -9.8)
RES = 3 / 3600               # ~90 m (mesma grade da análise)
PASSO = 12                   # uma linha a cada 12 linhas de pixel (~1,1 km)
EXAGERO_DEG_POR_M = 1.6e-4   # deslocamento vertical (graus de "papel") por metro de altitude
SLOPE_ESCARPA = 20.0         # % — face íngreme a destacar em magenta
ALCANCE_ESCARPA_M = 800      # distância máxima da borda escarpada para pintar a face
RAMPA_GRADUAL_M = 2500       # o topo vai de transparente a cheio nessa distância da borda gradual
COR_FUNDO = "#0d3328"
COR_LINHA = "#9fc2ae"
COR_TOPO = "#f3cf55"
COR_ESC = "#e8458f"

# ---------------------------------------------------------------------------
# 1. Dados: DEM ~90 m e classes (1 topo, 2 borda escarpada, 3 borda gradual)
# ---------------------------------------------------------------------------
srcs = [rasterio.open(f) for f in sorted(glob.glob(os.path.join(BASE, "dados", "topodata", "*ZN.tif")))]
z, tr = merge(srcs, bounds=BBOX, res=RES, resampling=Resampling.average, nodata=-9999)
for s in srcs: s.close()
z = z[0].astype("float64"); z[z < -9000] = np.nan
with rasterio.open(os.path.join(SAIDA, "classes_topo_borda.tif")) as c:
    cls = c.read(1)
H = min(z.shape[0], cls.shape[0]); W = min(z.shape[1], cls.shape[1])
z, cls = z[:H, :W], cls[:H, :W]
z = np.where(np.isnan(z), np.nanmin(z), z)

dy = RES * 111_320
dx = dy * np.cos(np.radians(-10.5))
gy, gx = np.gradient(z)
slope = 100 * np.hypot(gx / dx, gy / dy)

top = cls > 0
borda_esc = cls == 2
borda_grad = cls == 3

# face de escarpa: íngreme, fora do topo, perto de uma borda classificada como escarpada
r = int(round(ALCANCE_ESCARPA_M / dy))
escarpa = (slope >= SLOPE_ESCARPA) & ~top & ndi.binary_dilation(borda_esc, iterations=r)

# pertinência do topo: 1 longe das bordas graduais, decai até ~0.15 junto delas
dist_grad = ndi.distance_transform_edt(~borda_grad) * dy
pert = np.where(top, np.clip(0.15 + 0.85 * dist_grad / RAMPA_GRADUAL_M, 0.15, 1.0), 0.0)

# ---------------------------------------------------------------------------
# 2. Desenho: de norte (fundo) para sul (frente); cada linha tapa as de trás
# ---------------------------------------------------------------------------
lons = tr.c + (np.arange(W) + 0.5) * tr.a
zref = np.percentile(z, 2)
linhas = list(range(PASSO // 2, H, PASSO))
espaco = PASSO * RES

fig, ax = plt.subplots(figsize=(14, 10.5), dpi=200)
fig.patch.set_facecolor(COR_FUNDO); ax.set_facecolor(COR_FUNDO)
ymin_global = BBOX[1] - 0.05

def segmentos(x, y, mask):
    """Quebra a linha em segmentos contínuos onde mask é verdadeiro (para LineCollection)."""
    pts = np.column_stack([x, y]).reshape(-1, 1, 2)
    seg = np.concatenate([pts[:-1], pts[1:]], axis=1)
    m = mask[:-1] & mask[1:]
    return seg[m]

for i, row in enumerate(linhas):
    lat = tr.f + (row + 0.5) * tr.e
    zz = ndi.gaussian_filter1d(z[row], 1.0)                     # suaviza ruído de pixel
    y = lat + (zz - zref) * EXAGERO_DEG_POR_M
    zo = 10 + 4 * i

    # (a) máscara de fundo: esconde o que está atrás e abaixo desta linha
    ax.fill_between(lons, y, ymin_global, color=COR_FUNDO, zorder=zo, linewidth=0)

    # (b) faixa de topo, em 4 níveis de opacidade conforme a pertinência
    p = pert[row]
    for lo, hi, a in ((0.15, 0.35, 0.18), (0.35, 0.6, 0.38), (0.6, 0.85, 0.6), (0.85, 1.01, 0.82)):
        w = (p >= lo) & (p < hi)
        if w.any():
            ax.fill_between(lons, y, y - 0.55 * espaco, where=w, color=COR_TOPO, alpha=a,
                            zorder=zo + 1, linewidth=0)

    # (c) linha base
    ax.plot(lons, y, color=COR_LINHA, lw=0.45, alpha=0.85, zorder=zo + 2)

    # (d) contorno do topo em amarelo (mesma regra de opacidade) e face de escarpa em magenta
    segs_top = segmentos(lons, y, top[row])
    if len(segs_top):
        pm = np.minimum(p[:-1], p[1:])[top[row][:-1] & top[row][1:]]
        cores = [to_rgba(COR_TOPO, float(0.25 + 0.75 * v)) for v in pm]
        ax.add_collection(LineCollection(segs_top, colors=cores, linewidths=0.9, zorder=zo + 3))
    segs_esc = segmentos(lons, y, escarpa[row])
    if len(segs_esc):
        ax.add_collection(LineCollection(segs_esc, colors=COR_ESC, linewidths=1.5, zorder=zo + 3,
                                         capstyle="round"))

ax.set_xlim(BBOX[0], BBOX[2])
ax.set_ylim(BBOX[1] - 0.03, BBOX[3] + (np.percentile(z, 99.9) - zref) * EXAGERO_DEG_POR_M + 0.01)
ax.set_aspect(1 / np.cos(np.radians(10.5)))
ax.axis("off")

txt = dict(color="#e8efe9", family="DejaVu Sans")
fig.text(0.04, 0.955, "Chapadas do Jalapão — topos e escarpas", fontsize=17, weight="bold", **txt)
fig.text(0.04, 0.928,
         "Perfis oeste–leste a cada ~1,1 km, deslocados pela altitude (vista oblíqua de sul). "
         "Topo: declive < 5% e > 120 m acima da base regional; escarpa: declive ≥ 20% junto à borda.",
         fontsize=9, **txt)
leg = [Patch(color=COR_TOPO, alpha=.82, label="topo plano elevado"),
       Patch(color=COR_TOPO, alpha=.18, label="topo junto a borda gradual (limite incerto)"),
       Line2D([], [], color=COR_ESC, lw=2, label="escarpa"),
       Line2D([], [], color=COR_LINHA, lw=1, label="demais terrenos")]
lg = fig.legend(handles=leg, loc="lower left", bbox_to_anchor=(0.04, 0.02), ncol=4, frameon=False,
                fontsize=9, labelcolor="#e8efe9")
fig.text(0.96, 0.03,
         "Altimetria: Topodata/INPE (SRTM refinado, ~90 m efetivos). Classes: análise exploratória v0.1, "
         "limiares provisórios.\nPerfis O–L realçam escarpas N–S; escarpas L–O aparecem como saltos entre linhas.",
         fontsize=7, ha="right", va="bottom", color="#9fb5a8")
fig.subplots_adjust(left=0.03, right=0.97, top=0.91, bottom=0.07)
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(SAIDA, f"ridgeline_chapadas_jalapao.{ext}"), facecolor=COR_FUNDO)
print("ok", len(linhas), "linhas")
