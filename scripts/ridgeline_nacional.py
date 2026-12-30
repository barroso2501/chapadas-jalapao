#!/usr/bin/env python3
"""
ridgeline_nacional.py
---------------------
Prepara o pacote de dados do mapa nacional de linhas de crista do Atlas das Chapadas.

Entradas
  dados/gee/grade_atlas_chapadas.tif   grade ~0,01° exportada por gee/04_grade_atlas_chapadas.js
                                       (bandas: elev, uid, modelado, cat_ap, nat1985, nat2025,
                                        soja2025, silv2025, past2025)
  dados/ibge/geom_linha_simbolizada/   linhas do Mapeamento Geomorfológico IBGE 1:250.000 (v2026)

Saída
  web_atlas/relevo_nacional.json       grade 0,02° (~2,2 km) comprimida (gzip + base64), lida pela página

O que cada camada do pacote significa
  z      altitude média (m) em metros inteiros a partir de zmin, codificada como diferença para a
         célula à esquerda (int16, linha a linha) — comprime ~2x melhor; a página soma de volta
  cod    0 fora de chapada · 1 chapada em modelado de aplanamento (topo plano) ·
         2 chapada em dissecação/outro · +200 onde há escarpa do IBGE (200 = escarpa fora da
         chapada; 201/202 = célula de chapada cortada por escarpa) · 255 mar
  uid    unidade de chapada (0–40, mesmo índice de dados_atlas.json); 255 = nenhuma
  uso    classe dominante em 2025 na célula de chapada: 0 nativa, 1 soja, 2 silvicultura, 3 pastagem,
         4 outros usos; 255 = fora de chapada
  ap     categoria de área protegida: 0 fora, 1 integral, 2 APA, 3 outra uso sust., 4 TI
  cev/csp classes de coletas (eventos/espécies) do hexágono atribuído; 255 = sem dado (coletas_grade.py)
  O sombreamento do mini-mapa é calculado na própria página a partir de z.
  Células de mar (altitude ≤ 0 e sem cobertura MapBiomas) recebem cod = 255 e z = zmin.
"""
import os, json, gzip, base64, hashlib
import numpy as np, rasterio
from rasterio import features
import geopandas as gpd
from scipy import ndimage as ndi

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # raiz do repositório
GRADE = os.path.join(BASE, "dados", "gee", "grade_atlas_chapadas.tif")
LINHAS = os.path.join(BASE, "dados", "ibge", "geom_linha_simbolizada", "geom_linha_simbolizada.shp")
SAIDA = os.path.join(BASE, "web_atlas", "relevo_nacional.json")

# ----------------------------- parâmetros -----------------------------
F = 2                       # agregação 0,01° → 0,02°
ESCARPAS = ["escarpa erosiva", "escarpa adaptada à falha", "escarpa em relevo monoclinal",
            "escarpa de falha", "cuesta"]          # formas do IBGE tratadas como escarpa
ALCANCE_ESC = 2             # escarpa só conta a até 2 células (~4,4 km) de uma chapada
ZESC = 1.0                   # resolução vertical do pacote (m)

# ----------------------------- 1. lê a grade fina -----------------------------
with rasterio.open(GRADE) as r:
    a = r.read().astype("int32"); tr = r.transform; nome = r.descriptions
B = dict(zip(nome, a))
H0, W0 = B["elev"].shape
H, W = H0 // F * F, W0 // F * F
for k in B: B[k] = B[k][:H, :W]

# ----------------------------- 2. escarpas do IBGE (rasterizadas na grade fina) ----------------
lin = gpd.read_file(LINHAS, columns=["forma_simb"], bbox=(tr.c, tr.f + tr.e * H, tr.c + tr.a * W, tr.f))
lin = lin[lin.forma_simb.isin(ESCARPAS)].to_crs(4326)
esc_fina = features.rasterize(((g, 1) for g in lin.geometry), out_shape=(H, W), transform=tr,
                              all_touched=True, dtype="uint8")
print("linhas de escarpa usadas:", len(lin))

# ----------------------------- 3. agrega para 0,02° -----------------------------
def blocos(x):               # (H, W) → (H/F, W/F, F*F)
    return x.reshape(H // F, F, W // F, F).transpose(0, 2, 1, 3).reshape(H // F, W // F, F * F)

def media(x): return blocos(x).mean(axis=2)

def moda_valida(x, nulo):    # valor mais frequente entre os não nulos, se ocupar ≥ metade do bloco
    b = blocos(x); out = np.full(b.shape[:2], nulo, "int32")
    vals = np.unique(b[b != nulo])
    melhor = np.zeros(b.shape[:2], "int32")
    for v in vals:
        n = (b == v).sum(axis=2)
        m = n > melhor; out[m] = v; melhor[m] = n[m]
    out[melhor < (F * F) / 2] = nulo
    return out

z = media(B["elev"].astype(float))
soma_cob = media(sum(B[k] for k in ("nat2025", "soja2025", "silv2025", "past2025")).astype(float))
mar = (z <= 0) & (soma_cob == 0)
uid = moda_valida(B["uid"], -1)
mod = moda_valida(np.where(B["uid"] >= 0, B["modelado"], 0), 0)
ap = moda_valida(B["cat_ap"], 0)
# camada "Coletas" (scripts/coletas_grade.py), se já gerada: classe de eventos e de espécies do hexágono
COLETAS = os.path.join(BASE, "saida", "coletas_grade.npz")
col = None
if os.path.exists(COLETAS):
    cz = np.load(COLETAS)
    col = {k: moda_valida(cz[k][:H, :W].astype("int32"), 255) for k in ("cev", "csp")}
nat, soja, silv, past = (media(B[k].astype(float)) for k in ("nat2025", "soja2025", "silv2025", "past2025"))
outros = np.clip(100 - nat - soja - silv - past, 0, 100)
uso = np.argmax(np.stack([nat, soja, silv, past, outros]), axis=0)

chap = uid >= 0
esc = (blocos(esc_fina).max(axis=2) > 0) & ndi.binary_dilation(chap, iterations=ALCANCE_ESC) & ~mar

cod = np.zeros(z.shape, "uint8")
cod[chap & (mod == 1)] = 1
cod[chap & (mod != 1)] = 2
cod[esc] += 200                              # escarpa vira um acréscimo: não apaga o tipo de chapada
cod[mar] = 255

dy = 0.01 * F * 111_320; dx = dy * np.cos(np.radians(-10.5))   # tamanho da célula em metros (lat. média)

# ----------------------------- 5. pacote -----------------------------
zmin = float(np.floor(z[~mar].min()))
zq = np.round((np.clip(z, zmin, None) - zmin) / ZESC).astype("int32"); zq[mar] = 0
zd = np.diff(zq, axis=1, prepend=0).astype("<i2")          # diferença para a célula à esquerda
u8 = lambda x: x.astype("uint8")
b64 = lambda x: base64.b64encode(gzip.compress(x.tobytes(), 9)).decode()
pacote = dict(
    nx=int(z.shape[1]), ny=int(z.shape[0]), oeste=tr.c, norte=tr.f, grau=0.01 * F,
    dx=dx, dy=dy, zmin=zmin, zesc=ZESC,
    fonte="Copernicus GLO-30 (altitude); IBGE Geomorfologia 1:250.000 v2026 (chapadas e escarpas); "
          "MapBiomas Coleção 11 (uso 2025); WDPA (áreas protegidas)",
    sha256_grade=hashlib.sha256(open(GRADE, "rb").read()).hexdigest(),
    z=b64(zd), cod=b64(cod), uid=b64(u8(np.where(chap, uid, 255))),
    uso=b64(u8(np.where(chap, uso, 255))), ap=b64(u8(ap)),
    **({k: b64(u8(np.where(chap, v, 255))) for k, v in col.items()} if col else {}),
)
with open(SAIDA, "w") as f:
    json.dump(pacote, f)
print(f"grade {z.shape} · chapada {chap.sum()} células · escarpa {(cod == 200).sum()} · "
      f"json {os.path.getsize(SAIDA) / 1e6:.2f} MB")
