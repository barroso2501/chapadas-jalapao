#!/usr/bin/env python3
"""
ridgeline_rotacao.py
--------------------
Linhas de crista com AZIMUTE de visada variável: o mapa gira por baixo e os perfis são
reamostrados ao longo da nova direção, sempre horizontais na tela.

Gera:
  web/dados_ridgeline.json        DEM ~180 m + classes, comprimidos (gzip+base64) para a página interativa
  saida/ridgeline_rotacao_jalapao.pdf   12 páginas, uma a cada 30° de azimute (folhear = girar)

Convenção de azimute (igual na página e no PDF):
  azimute = direção para onde o observador OLHA. 0° = olhando para norte (vista de sul, como o
  mapa estático v0.2); 90° = olhando para leste (vista de oeste); etc.

Entradas: dados/topodata/*ZN.tif, saida/classes_topo_borda.tif
"""
import os, glob, json, gzip, base64, io
import numpy as np, rasterio
from rasterio.merge import merge
from rasterio.enums import Resampling
from scipy import ndimage as ndi
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import to_rgba
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, FancyArrow
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # raiz do repositório
SAIDA, WEB = os.path.join(BASE, "saida"), os.path.join(BASE, "web")
os.makedirs(WEB, exist_ok=True)

BBOX = (-47.6, -11.2, -45.6, -9.8)
RES = 3 / 3600
SLOPE_ESCARPA, ALCANCE_ESCARPA_M, RAMPA_GRADUAL_M = 20.0, 800, 2500   # mesmos de ridgeline_chapadas.py
ESPACO_M = 1300          # distância entre perfis no PDF
EXAGERO = 18.0           # deslocamento vertical (m de "papel") por m de altitude ≈ o mapa v0.2
AZIMUTES_PDF = list(range(0, 360, 30))
COR_FUNDO, COR_LINHA, COR_TOPO, COR_ESC = "#0d3328", "#9fc2ae", "#f3cf55", "#e8458f"

# ---------------------------------------------------------------------------
# 1. Camadas: DEM, topo, pertinência do topo, face de escarpa (idêntico ao script 4)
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
r = int(round(ALCANCE_ESCARPA_M / dy))
escarpa = (slope >= SLOPE_ESCARPA) & ~top & ndi.binary_dilation(cls == 2, iterations=r)
dist_grad = ndi.distance_transform_edt(~(cls == 3)) * dy
pert = np.where(top, np.clip(0.15 + 0.85 * dist_grad / RAMPA_GRADUAL_M, 0.15, 1.0), 0.0)

# sombreamento simples para o mini-mapa
az_s, alt_s = np.radians(315), np.radians(40)
asp = np.arctan2(-gx / dx, gy / dy)
sl = np.arctan(np.hypot(gx / dx, gy / dy) * 4)
shade = np.clip(np.sin(alt_s) * np.cos(sl) + np.cos(alt_s) * np.sin(sl) * np.cos(az_s - asp), 0, 1)

# ---------------------------------------------------------------------------
# 2. Pacote de dados para a página (2x mais grosso: ~180 m)
# ---------------------------------------------------------------------------
def bloco(a, f=2, op="mean"):
    h, w = (a.shape[0] // f) * f, (a.shape[1] // f) * f
    b = a[:h, :w].reshape(h // f, f, w // f, f)
    return b.mean(axis=(1, 3)) if op == "mean" else b.max(axis=(1, 3))

z2 = bloco(z)
top2 = bloco(top.astype(float)) >= 0.5
pert2 = bloco(pert) / np.maximum(bloco(top.astype(float)), 1e-9)       # média só dentro do topo
esc2 = bloco(escarpa.astype(float), op="max") > 0
cod = np.zeros(z2.shape, "uint8")
cod[top2] = np.clip(np.round(pert2[top2] * 100), 1, 100).astype("uint8")
cod[esc2 & ~top2] = 200
zmin = float(np.floor(z2.min()))
zq = np.round((z2 - zmin) * 10).astype("<u2")                           # 0,1 m de resolução
sh2 = np.round(bloco(shade) * 255).astype("uint8")

def b64gz(arr):
    return base64.b64encode(gzip.compress(arr.tobytes(), 9)).decode()

pacote = dict(
    nx=int(z2.shape[1]), ny=int(z2.shape[0]), dx=dx * 2, dy=dy * 2, zmin=zmin, zesc=0.1,
    bbox=BBOX, fonte="Topodata/INPE (ZN, SRTM refinado) — classes: chapadas-jalapao v0.2",
    z=b64gz(zq), c=b64gz(cod), sombra=b64gz(sh2),
)
with open(os.path.join(WEB, "dados_ridgeline.json"), "w") as f:
    json.dump(pacote, f)
print("json:", round(os.path.getsize(os.path.join(WEB, "dados_ridgeline.json")) / 1e6, 2), "MB", z2.shape)

# ---------------------------------------------------------------------------
# 3. Projeção girada (mesma matemática da página)
# ---------------------------------------------------------------------------
cx, cy = W * dx / 2, -H * dy / 2                       # centro do recorte em metros (y = norte)
cantos = np.array([[0, 0], [W * dx, 0], [0, -H * dy], [W * dx, -H * dy]]) - [cx, cy]

def perfis(azim, espaco_m=ESPACO_M, passo_m=None):
    """Para um azimute, devolve lista de (d, u, zz, topo, pert, esc) do fundo para a frente."""
    passo_m = passo_m or dx
    phi = np.radians(azim)
    fwd = np.array([np.sin(phi), np.cos(phi)])          # para onde se olha
    rgt = np.array([np.cos(phi), -np.sin(phi)])         # direita da tela
    u_c, d_c = cantos @ rgt, cantos @ fwd
    us = np.arange(u_c.min(), u_c.max(), passo_m)
    out = []
    for d in np.arange(d_c.max() - espaco_m / 2, d_c.min(), -espaco_m):
        X = cx + us * rgt[0] + d * fwd[0]; Y = cy + us * rgt[1] + d * fwd[1]
        col, row = X / dx - 0.5, -Y / dy - 0.5
        ok = (col >= 0) & (col <= W - 1) & (row >= 0) & (row <= H - 1)
        if not ok.any(): continue
        coords = np.vstack([np.clip(row, 0, H - 1), np.clip(col, 0, W - 1)])
        zz = ndi.map_coordinates(z, coords, order=1)
        tp = ndi.map_coordinates(top.astype(np.uint8), coords, order=0).astype(bool) & ok
        pp = ndi.map_coordinates(pert, coords, order=1) * tp
        es = ndi.map_coordinates(escarpa.astype(np.uint8), coords, order=0).astype(bool) & ok
        out.append((d, us, np.where(ok, zz, np.nan), tp, pp, es))
    return out, (u_c.min(), u_c.max(), d_c.min(), d_c.max())

def segmentos(x, y, mask):
    pts = np.column_stack([x, y]).reshape(-1, 1, 2)
    seg = np.concatenate([pts[:-1], pts[1:]], axis=1)
    return seg[mask[:-1] & mask[1:]]

ROSA = {0: "norte", 30: "NNE", 60: "ENE", 90: "leste", 120: "ESE", 150: "SSE", 180: "sul",
        210: "SSO", 240: "OSO", 270: "oeste", 300: "ONO", 330: "NNO"}

def pagina(azim):
    lin, (umin, umax, dmin, dmax) = perfis(azim)
    zref = np.percentile(z, 2)
    fig = plt.figure(figsize=(14, 10.5), dpi=150); fig.patch.set_facecolor(COR_FUNDO)
    ax = fig.add_axes([0.03, 0.08, 0.94, 0.80]); ax.set_facecolor(COR_FUNDO); ax.axis("off")
    ybot = dmin - 5000
    for i, (d, us, zz, tp, pp, es) in enumerate(lin):
        y = d + (zz - zref) * EXAGERO
        zo = 10 + 4 * i
        val = ~np.isnan(y)
        ax.fill_between(us, y, ybot, where=val, color=COR_FUNDO, zorder=zo, linewidth=0)
        for lo, hi, a in ((0.15, 0.35, 0.18), (0.35, 0.6, 0.38), (0.6, 0.85, 0.6), (0.85, 1.01, 0.82)):
            w = tp & (pp >= lo) & (pp < hi)
            if w.any():
                ax.fill_between(us, y, y - 0.55 * ESPACO_M, where=w, color=COR_TOPO, alpha=a,
                                zorder=zo + 1, linewidth=0)
        ax.plot(us, y, color=COR_LINHA, lw=0.45, alpha=0.85, zorder=zo + 2)
        st = segmentos(us, y, tp)
        if len(st):
            pm = np.minimum(pp[:-1], pp[1:])[tp[:-1] & tp[1:]]
            ax.add_collection(LineCollection(st, colors=[to_rgba(COR_TOPO, float(.25 + .75 * v)) for v in pm],
                                             linewidths=0.9, zorder=zo + 3))
        se = segmentos(us, y, es)
        if len(se):
            ax.add_collection(LineCollection(se, colors=COR_ESC, linewidths=1.5, zorder=zo + 3))
    ax.set_xlim(umin, umax)
    ax.set_ylim(dmin - 3000, dmax + (np.percentile(z, 99.9) - zref) * EXAGERO + 1000)
    ax.set_aspect("equal")
    for coll in ax.collections: coll.set_rasterized(True)

    # seta de norte (na tela, norte = (-sin φ, cos φ) em (direita, fundo))
    phi = np.radians(azim)
    ax_n = fig.add_axes([0.88, 0.80, 0.08, 0.10]); ax_n.axis("off"); ax_n.set_xlim(-1, 1); ax_n.set_ylim(-1, 1)
    vx, vy = -np.sin(phi), np.cos(phi)
    ax_n.add_patch(FancyArrow(-0.55 * vx, -0.55 * vy, 1.1 * vx, 1.1 * vy, width=0.06, head_width=0.3,
                              head_length=0.3, length_includes_head=True, color="#e8efe9"))
    ax_n.text(0.8 * vx, 0.8 * vy + 0.0, "N", color="#e8efe9", ha="center", va="center", fontsize=12,
              weight="bold", bbox=dict(fc=COR_FUNDO, ec="none", pad=1))
    ax_n.set_aspect("equal")

    # mini-mapa (norte para cima) com a direção de visada
    ax_m = fig.add_axes([0.03, 0.70, 0.16, 0.16])
    ax_m.imshow(shade, cmap="gray", extent=[0, W * dx, -H * dy, 0], alpha=.9)
    ax_m.imshow(np.ma.masked_where(~top, top), cmap=matplotlib.colors.ListedColormap([COR_TOPO]),
                extent=[0, W * dx, -H * dy, 0], alpha=.55)
    fwd = np.array([np.sin(phi), np.cos(phi)]); rgt = np.array([np.cos(phi), -np.sin(phi)])
    L = 0.42 * min(W * dx, H * dy)
    for k in (-0.5, 0, 0.5):     # três perfis indicativos
        p0 = np.array([cx, cy]) + k * L * fwd - L * rgt; p1 = p0 + 2 * L * rgt
        ax_m.plot([p0[0], p1[0]], [p0[1], p1[1]], color=COR_ESC, lw=1)
    eye = np.array([cx, cy]) - 1.05 * L * fwd
    ax_m.annotate("", xy=(cx, cy), xytext=eye, arrowprops=dict(arrowstyle="->", color="white", lw=1.5))
    ax_m.set_xticks([]); ax_m.set_yticks([]); ax_m.set_xlim(0, W * dx); ax_m.set_ylim(-H * dy, 0)
    for s in ax_m.spines.values(): s.set_color("#9fb5a8")

    t = dict(color="#e8efe9")
    fig.text(0.21, 0.955, f"Chapadas do Jalapão — olhando para {ROSA[azim]} ({azim}°)", fontsize=17,
             weight="bold", **t)
    fig.text(0.21, 0.928, "Perfis perpendiculares à visada, a cada ~1,3 km; o mapa gira, as linhas ficam "
             "horizontais. Mini-mapa: norte para cima, seta = direção do olhar.", fontsize=9, **t)
    fig.legend(handles=[Patch(color=COR_TOPO, alpha=.82, label="topo plano elevado"),
                        Patch(color=COR_TOPO, alpha=.18, label="topo junto a borda gradual"),
                        Line2D([], [], color=COR_ESC, lw=2, label="escarpa"),
                        Line2D([], [], color=COR_LINHA, lw=1, label="demais terrenos")],
               loc="lower left", bbox_to_anchor=(0.03, 0.015), ncol=4, frameon=False, fontsize=9,
               labelcolor="#e8efe9")
    fig.text(0.97, 0.02, f"Página {AZIMUTES_PDF.index(azim) + 1}/{len(AZIMUTES_PDF)} · Topodata/INPE (~90 m "
             "efetivos) · classes exploratórias v0.2, limiares provisórios", fontsize=7, ha="right",
             color="#9fb5a8")
    buf = io.BytesIO(); fig.savefig(buf, format="png", facecolor=COR_FUNDO); plt.close(fig)
    return Image.open(buf).convert("RGB")

# ---------------------------------------------------------------------------
# 4. PDF: uma página por azimute (JPEG dentro do PDF para manter o arquivo leve)
# ---------------------------------------------------------------------------
paginas = []
for a in AZIMUTES_PDF:
    paginas.append(pagina(a)); print("azimute", a)
pdf = os.path.join(SAIDA, "ridgeline_rotacao_jalapao.pdf")
paginas[0].save(pdf, save_all=True, append_images=paginas[1:], resolution=150, quality=88)
paginas[0].save(os.path.join(SAIDA, "ridgeline_rotacao_000.jpg"), quality=88)
paginas[3].save(os.path.join(SAIDA, "ridgeline_rotacao_090.jpg"), quality=88)
print("pdf:", round(os.path.getsize(pdf) / 1e6, 1), "MB")
