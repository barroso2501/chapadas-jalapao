#!/usr/bin/env python3
"""
ridgeline_detalhe.py
--------------------
Gera um recorte por chapada, na resolução cheia da grade do GEE (0,01° ≈ 1,1 km), para a janela de
detalhe do Atlas (onde o usuário gira o mapa e muda exagero e espaçamento).

Entradas
  dados/gee/grade_atlas_chapadas.tif     grade do script gee/04 (mesma de ridgeline_nacional.py)
  dados/ibge/geom_linha_simbolizada/     linhas de escarpa do IBGE

Saída
  web_atlas/detalhe/u{uid}.json          um arquivo por unidade (carregado só quando ela é escolhida)

Codificação idêntica a relevo_nacional.json (ver ridgeline_nacional.py):
  z (diferenças int16 por linha, 1 m), cod (1 topo plano, 2 dissecada, +200 escarpa, 255 mar),
  uid (255 = nenhuma), uso (0 nativa, 1 soja, 2 silvicultura, 3 pastagem, 4 outros; 255 = fora),
  ap (0 fora, 1 integral, 2 APA, 3 outra uso sust., 4 TI).
O recorte é o retângulo do maior agrupamento da unidade (fragmentos a até ~16 km entre si contam
como um agrupamento), com margem de 25% (mínimo 0,2°). Unidades com fragmentos dispersos (ex.: São
Gabriel do Oeste) mostram só o agrupamento principal no detalhe; os demais aparecem no mapa nacional.
Cada arquivo traz também sp e ex sugeridos (espaçamento de linhas e exagero iniciais).
"""
import os, json, gzip, base64, hashlib
import numpy as np, rasterio
from rasterio import features
import geopandas as gpd
from scipy import ndimage as ndi

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRADE = os.path.join(BASE, "dados", "gee", "grade_atlas_chapadas.tif")
LINHAS = os.path.join(BASE, "dados", "ibge", "geom_linha_simbolizada", "geom_linha_simbolizada.shp")
SAIDA = os.path.join(BASE, "web_atlas", "detalhe")
os.makedirs(SAIDA, exist_ok=True)

ESCARPAS = ["escarpa erosiva", "escarpa adaptada à falha", "escarpa em relevo monoclinal",
            "escarpa de falha", "cuesta"]       # mesmas formas de ridgeline_nacional.py
ALCANCE_ESC = 4        # células de 0,01° (~4,4 km), mesmo alcance em km do mapa nacional
MARGEM, MARGEM_MIN = 0.25, 20                  # margem relativa e mínima (células)
LINHAS_ALVO = 70       # nº aproximado de perfis na vista inicial

# ----------------------------- grade inteira e escarpas -----------------------------
with rasterio.open(GRADE) as r:
    B = dict(zip(r.descriptions, r.read().astype("int32"))); tr = r.transform
if (B["uid"][:, -1] == 0).all():           # última coluna da exportação (lon −35,00) vem só com zeros:
    B = {k: v[:, :-1] for k, v in B.items()}   # artefato de borda do GEE, descartado
H, W = B["elev"].shape
lin = gpd.read_file(LINHAS, columns=["forma_simb"], bbox=(tr.c, tr.f + tr.e * H, tr.c + tr.a * W, tr.f))
lin = lin[lin.forma_simb.isin(ESCARPAS)]
esc = features.rasterize(((g, 1) for g in lin.geometry), out_shape=(H, W), transform=tr,
                         all_touched=True, dtype="uint8") > 0

uid, z = B["uid"], B["elev"].astype(float)
chap = uid >= 0
soma = B["nat2025"] + B["soja2025"] + B["silv2025"] + B["past2025"]
mar = (z <= 0) & (soma == 0)
esc &= ndi.binary_dilation(chap, iterations=ALCANCE_ESC) & ~mar
outros = np.clip(100 - soma, 0, 100)
uso = np.argmax(np.stack([B["nat2025"], B["soja2025"], B["silv2025"], B["past2025"], outros]), axis=0)
cod = np.zeros((H, W), "uint8")
cod[chap & (B["modelado"] == 1)] = 1
cod[chap & (B["modelado"] != 1)] = 2
cod[esc] += 200
cod[mar] = 255

COLETAS = os.path.join(BASE, "saida", "coletas_grade.npz")   # camada "Coletas", se já gerada
col = dict(np.load(COLETAS)) if os.path.exists(COLETAS) else None
if col: assert col["cev"].shape == (H, W), "coletas_grade.npz fora da grade"

b64 = lambda x: base64.b64encode(gzip.compress(x.tobytes(), 9)).decode()
sha = hashlib.sha256(open(GRADE, "rb").read()).hexdigest()

# ----------------------------- um recorte por unidade -----------------------------
tot = 0
for u in sorted(set(np.unique(uid)) - {-1}):
    eu = uid == u
    lab, n = ndi.label(ndi.binary_dilation(eu, iterations=7))
    if n > 1:                                  # maior agrupamento, medido em células da própria unidade
        cont = ndi.sum(eu, lab, range(1, n + 1))
        eu &= lab == (1 + int(np.argmax(cont)))
    rr, cc = np.where(eu)
    h, w = np.ptp(rr) + 1, np.ptp(cc) + 1
    m_r, m_c = max(MARGEM_MIN, int(h * MARGEM)), max(MARGEM_MIN, int(w * MARGEM))
    r0, r1 = max(0, rr.min() - m_r), min(H, rr.max() + 1 + m_r)
    c0, c1 = max(0, cc.min() - m_c), min(W, cc.max() + 1 + m_c)
    sl = (slice(r0, r1), slice(c0, c1))
    zz = z[sl]; mm = mar[sl]
    lat = tr.f + tr.e * (r0 + r1) / 2
    dy = 0.01 * 111_320; dx = dy * np.cos(np.radians(lat))
    zmin = float(np.floor(zz[~mm].min())) if (~mm).any() else 0.0
    zq = np.round(np.clip(zz, zmin, None) - zmin).astype("int32"); zq[mm] = 0
    zd = np.diff(zq, axis=1, prepend=0).astype("<i2")
    ext_km = max((r1 - r0) * dy, (c1 - c0) * dx) / 1000
    sp = float(np.clip(round(ext_km / LINHAS_ALVO * 2) / 2, 1.0, 20.0))   # km, passo de 0,5
    rel = np.percentile(zz[~mm], 99) - np.percentile(zz[~mm], 2) if (~mm).any() else 100
    ex = int(np.clip(round(sp * 1000 * 2.4 / max(rel, 50)), 2, 80))      # relevo local ≈ 2,4 espaçamentos
    pac = dict(uid=int(u), nx=int(c1 - c0), ny=int(r1 - r0), oeste=tr.c + c0 * 0.01, norte=tr.f - r0 * 0.01,
               grau=0.01, dx=dx, dy=dy, zmin=zmin, zesc=1.0, sp=sp, ex=ex, sha256_grade=sha,
               z=b64(zd), cod=b64(cod[sl]), uid_=None,
               uso=b64(np.where(chap[sl], uso[sl], 255).astype("uint8")),
               ap=b64(B["cat_ap"][sl].astype("uint8")))
    pac["uid_"] = b64(np.where(chap[sl], uid[sl], 255).astype("uint8"))
    if col:
        pac.update({k: b64(v[sl]) for k, v in col.items()})
    f = os.path.join(SAIDA, f"u{u}.json")
    with open(f, "w") as fh: json.dump(pac, fh)
    tot += os.path.getsize(f)
    print(f"u{u:>2}: {c1 - c0}×{r1 - r0} células · linhas {sp} km · exagero {ex}× · {os.path.getsize(f) / 1e3:.0f} kB")
print(f"total {tot / 1e6:.1f} MB")
