#!/usr/bin/env python3
"""
chapadas_bordas.py
------------------
Teste exploratório: identificar topos planos elevados (candidatos a chapada/mesa)
num recorte do Jalapão (TO) e classificar a BORDA de cada topo em
  - escarpada  (há rebordo íngreme logo abaixo do limite do topo)
  - gradual    (o topo passa para a vizinhança sem rebordo íngreme)

Entrada : folhas ZN (altimetria) do Topodata/INPE v001 (COG, ~1", EGM96).
Saídas  : mapa PNG, tabela CSV por topo, GeoTIFF de classes, JSON de proveniência,
          tabela de sensibilidade aos limiares.

Nível de reprodutibilidade aplicado: script único reexecutável, parâmetros
explícitos num só bloco, download com URL registrada, hash SHA-256 dos insumos,
versões de bibliotecas gravadas no JSON. Não há versionamento git nem ambiente
congelado (requirements.txt é gerado, mas não fixa sistema operacional).

Uso:  python chapadas_bordas.py            (baixa as folhas se faltarem em ./dados)
"""

import hashlib, json, os, sys, platform, urllib.request
import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.enums import Resampling
from scipy import ndimage as ndi

# ---------------------------------------------------------------------------
# 1. PARÂMETROS (todos os limiares são PROVISÓRIOS, para calibração)
# ---------------------------------------------------------------------------
P = dict(
    bbox=(-47.6, -11.2, -45.6, -9.8),   # recorte REPORTADO: lon_min, lat_min, lon_max, lat_max
    dominio=(-48.0, -12.0, -45.0, -9.0),# domínio de CÁLCULO (maior, evita efeito de borda)
    res_deg=3 / 3600,                   # trabalhar a ~90 m: é a resolução real do SRTM
    slope_top=5.0,      # % — topo "plano": declive abaixo disso
    hab_min=120.0,      # m — altura mínima acima da base local para ser "elevado"
    base_radius_km=15.0, # raio da janela usada para estimar a base local (mínimo regional)
    min_area_km2=5.0,   # área mínima de um topo
    slope_scarp=20.0,   # % — declive que caracteriza rebordo íngreme
    scarp_search_m=500, # distância a partir do limite do topo onde se procura o rebordo
    drop_min=50.0,      # m — desnível mínimo em ~1 km abaixo do limite para contar como escarpa
    edge_buffer_px=3,   # limites a menos de N px da borda do recorte não entram na conta
)
FOLHAS = ["09S48_", "09S465", "10S48_", "10S465", "11S48_", "11S465"]
URL = "https://data.inpe.br/bdc/data/topodata/v001/{lat}/{lon}/{id}ZN.tif"
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # raiz do repositório
DADOS, SAIDA = os.path.join(BASE, "dados", "topodata"), os.path.join(BASE, "saida")
os.makedirs(DADOS, exist_ok=True); os.makedirs(SAIDA, exist_ok=True)


def sha256(path, bloco=1 << 20):
    """Hash do arquivo de entrada, para registrar exatamente qual dado foi usado."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(bloco), b""):
            h.update(b)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# 2. INSUMOS: baixa as folhas que faltarem e registra proveniência
# ---------------------------------------------------------------------------
insumos = []
for fid in FOLHAS:
    path = os.path.join(DADOS, f"{fid}ZN.tif")
    url = URL.format(lat=fid[:3], lon=fid[3:], id=fid)
    if not os.path.exists(path):
        print("baixando", url)
        urllib.request.urlretrieve(url, path)
    insumos.append(dict(folha=fid, url=url, arquivo=os.path.basename(path),
                        bytes=os.path.getsize(path), sha256=sha256(path)))

# ---------------------------------------------------------------------------
# 3. MOSAICO a ~90 m (média dos pixels de 30 m refinados)
# ---------------------------------------------------------------------------
srcs = [rasterio.open(os.path.join(DADOS, f"{f}ZN.tif")) for f in FOLHAS]
z, tr = merge(srcs, bounds=P["dominio"], res=P["res_deg"],
              resampling=Resampling.average, nodata=-9999)
crs = srcs[0].crs
for s in srcs:
    s.close()
z = z[0].astype("float64")
nod = z <= -9000
z[nod] = np.nan
H, W = z.shape
res = P["res_deg"]

# tamanho do pixel em metros (dx varia com a latitude)
lat = tr.f + (np.arange(H) + 0.5) * tr.e
dy = res * 111_320.0
dx = res * 111_320.0 * np.cos(np.radians(lat))[:, None]
px_area_km2 = (dx * dy / 1e6) * np.ones((1, W))

# ---------------------------------------------------------------------------
# 4. DERIVADAS: declividade (%) e altura acima da base local (HAB)
# ---------------------------------------------------------------------------
zf = np.where(np.isnan(z), np.nanmean(z), z)   # preenche nodata só para filtros
gy, gx = np.gradient(zf)
slope = 100 * np.hypot(gx / dx, gy / dy)

# base local = mínimo numa janela de ~2R, suavizado para não ficar em blocos
win = int(round(2 * P["base_radius_km"] * 1000 / dy)) | 1
base = ndi.uniform_filter(ndi.minimum_filter(zf, size=win), size=win)
hab = zf - base

# sombreamento (só para o mapa)
az, alt = np.radians(315), np.radians(35)
asp = np.arctan2(-gx / dx, gy / dy)
slp_rad = np.arctan(np.hypot(gx / dx, gy / dy) * 3)  # exagero 3x só no visual
shade = np.sin(alt) * np.cos(slp_rad) + np.cos(alt) * np.sin(slp_rad) * np.cos(az - asp)


def classificar(slope_scarp, hab_min, slope_top=P["slope_top"]):
    """Retorna rótulos dos topos, máscaras de borda escarpada/gradual e tabela."""
    # 4a. topo candidato: plano e elevado; limpa ruído e fecha buracos pequenos
    top = (slope < slope_top) & (hab > hab_min) & ~nod
    top = ndi.binary_opening(top, iterations=1)
    top = ndi.binary_closing(top, iterations=2)
    top = ndi.binary_fill_holes(top)
    lab, n = ndi.label(top, structure=np.ones((3, 3)))
    areas = ndi.sum(px_area_km2, lab, index=np.arange(1, n + 1))
    keep = np.zeros(n + 1, bool); keep[1:] = areas >= P["min_area_km2"]
    lab = np.where(keep[lab], lab, 0)
    top = lab > 0

    # 4b. pixels de limite do topo, fora da faixa de borda do recorte
    bnd = top & ~ndi.binary_erosion(top, structure=np.ones((3, 3)))
    e = P["edge_buffer_px"]
    valid = np.zeros_like(bnd); valid[e:-e, e:-e] = True
    valid &= ~ndi.binary_dilation(nod, iterations=e)
    bnd &= valid

    # 4c. rebordo: há declive >= slope_scarp FORA do topo a até scarp_search_m,
    #     e o terreno cai >= drop_min em ~1 km (garante que o rebordo desce)
    r = max(1, int(round(P["scarp_search_m"] / dy)))
    steep = (slope >= slope_scarp) & ~top
    near_steep = ndi.binary_dilation(steep, iterations=r)
    k = int(round(1000 / dy)) | 1
    drop = zf - ndi.minimum_filter(zf, size=k)
    esc = bnd & near_steep & (drop >= P["drop_min"])
    grad = bnd & ~esc

    # 4d. tabela por topo
    ids = np.unique(lab[lab > 0])
    rows = []
    for i in ids:
        m = lab == i
        nb = int((bnd & m).sum()); ne = int((esc & m).sum())
        rows.append(dict(
            id=int(i),
            area_km2=round(float(px_area_km2[m].sum()), 2),
            z_mediana_m=round(float(np.nanmedian(z[m])), 1),
            hab_mediana_m=round(float(np.median(hab[m])), 1),
            perimetro_valido_px=nb,
            frac_escarpada=round(ne / nb, 3) if nb else None,
            toca_borda_recorte=bool((m & ~valid).any()),
        ))
    return lab, esc, grad, rows


# ---------------------------------------------------------------------------
# 5. RODADA PRINCIPAL
# ---------------------------------------------------------------------------
lab, esc, grad, rows = classificar(P["slope_scarp"], P["hab_min"])

# recorte reportado: índices de linha/coluna do bbox dentro do domínio
c0 = int(round((P["bbox"][0] - tr.c) / tr.a)); c1 = int(round((P["bbox"][2] - tr.c) / tr.a))
r0 = int(round((P["bbox"][3] - tr.f) / tr.e)); r1 = int(round((P["bbox"][1] - tr.f) / tr.e))
ids_rec = set(np.unique(lab[r0:r1, c0:c1])) - {0}
rows = [r for r in rows if r["id"] in ids_rec]


def tipo(f):
    if f is None: return "sem perímetro válido"
    return "escarpada (>=80%)" if f >= 0.8 else ("mista" if f >= 0.2 else "gradual (<20%)")


for r in rows:
    r["tipo_borda"] = tipo(r["frac_escarpada"])

import csv
with open(os.path.join(SAIDA, "topos_jalapao.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

# GeoTIFF de classes: 0 fundo, 1 topo, 2 borda escarpada, 3 borda gradual
cls = np.zeros((H, W), "uint8"); cls[lab > 0] = 1; cls[esc] = 2; cls[grad] = 3
cls = cls[r0:r1, c0:c1]
tr_rec = rasterio.Affine(tr.a, 0, tr.c + c0 * tr.a, 0, tr.e, tr.f + r0 * tr.e)
Hc, Wc = cls.shape
with rasterio.open(os.path.join(SAIDA, "classes_topo_borda.tif"), "w", driver="GTiff",
                   height=Hc, width=Wc, count=1, dtype="uint8", crs=crs, transform=tr_rec,
                   compress="deflate") as d:
    d.write(cls, 1)

# ---------------------------------------------------------------------------
# 6. SENSIBILIDADE: o quanto o resultado depende dos limiares
# ---------------------------------------------------------------------------
sens = []
for ss in (15.0, 20.0, 30.0):
    for hm in (80.0, 120.0, 180.0):
        l_, e_, g_, rr = classificar(ss, hm)
        ids_ = set(np.unique(l_[r0:r1, c0:c1])) - {0}
        rr = [x for x in rr if x["id"] in ids_]
        fr = [x["frac_escarpada"] for x in rr if x["frac_escarpada"] is not None]
        ar = [x["area_km2"] for x in rr if x["frac_escarpada"] is not None]
        sens.append(dict(slope_scarp=ss, hab_min=hm, n_topos=len(rr),
                         area_total_km2=round(sum(x["area_km2"] for x in rr), 1),
                         frac_escarpada_media_pond=round(float(np.average(fr, weights=ar)), 3) if fr else None,
                         n_sem_borda_escarpada=sum(f < 0.2 for f in fr),
                         n_mesa_fechada=sum(f >= 0.8 for f in fr)))
with open(os.path.join(SAIDA, "sensibilidade.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(sens[0].keys())); w.writeheader(); w.writerows(sens)

# ---------------------------------------------------------------------------
# 7. MAPA
# ---------------------------------------------------------------------------
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
ext = [P["bbox"][0], P["bbox"][2], P["bbox"][1], P["bbox"][3]]
S = (slice(r0, r1), slice(c0, c1))   # tudo que vai ao mapa é recortado
fig, ax = plt.subplots(figsize=(13, 9.5), dpi=140)
ax.imshow(np.where(nod, np.nan, shade)[S], cmap="gray", extent=ext, vmin=0.2, vmax=1.0)
ov = np.zeros((H, W, 4))
ov[lab > 0] = (0.98, 0.85, 0.35, 0.55)                       # topo: amarelo
ov[ndi.binary_dilation(grad, iterations=1)] = (0.10, 0.55, 0.95, 1.0)  # borda gradual: azul
ov[ndi.binary_dilation(esc, iterations=1)] = (0.85, 0.10, 0.55, 1.0)   # borda escarpada: magenta
ax.imshow(ov[S], extent=ext, interpolation="nearest")
for r in rows:
    if r["area_km2"] >= 20:
        yy, xx = np.nonzero(lab[S] == r["id"]); c = len(yy) // 2
        yy, xx = yy + r0, xx + c0
        o = np.argsort(yy * W + xx)[c]
        ax.text(tr.c + (xx[o] + .5) * tr.a, tr.f + (yy[o] + .5) * tr.e, str(r["id"]),
                fontsize=7, ha="center", va="center", color="k",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=.7))
ax.legend(handles=[Patch(color=(0.98, 0.85, 0.35), label="topo plano elevado"),
                   Patch(color=(0.85, 0.10, 0.55), label="borda escarpada"),
                   Patch(color=(0.10, 0.55, 0.95), label="borda gradual")],
          loc="lower left", fontsize=9, framealpha=.9)
ax.set_title(f"Jalapão — topos e bordas (Topodata ZN, ~90 m) | topo: declive<{P['slope_top']}% e "
             f"HAB>{P['hab_min']:.0f} m; escarpa: declive≥{P['slope_scarp']:.0f}% e desnível≥{P['drop_min']:.0f} m",
             fontsize=9)
ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
fig.tight_layout(); fig.savefig(os.path.join(SAIDA, "mapa_topos_bordas_jalapao.png")); plt.close()

# ---------------------------------------------------------------------------
# 8. PROVENIÊNCIA
# ---------------------------------------------------------------------------
import scipy, matplotlib as mpl
prov = dict(script=os.path.basename(__file__), parametros=P, insumos=insumos,
            versoes=dict(python=sys.version.split()[0], numpy=np.__version__,
                         rasterio=rasterio.__version__, scipy=scipy.__version__,
                         matplotlib=mpl.__version__, sistema=platform.platform()),
            n_topos=len(rows))
json.dump(prov, open(os.path.join(SAIDA, "proveniencia.json"), "w"), indent=2, ensure_ascii=False)
with open(os.path.join(SAIDA, "requirements.txt"), "w") as f:
    f.write(f"numpy=={np.__version__}\nrasterio=={rasterio.__version__}\n"
            f"scipy=={scipy.__version__}\nmatplotlib=={mpl.__version__}\n")
print(json.dumps(sens, indent=1)); print(len(rows), "topos")
