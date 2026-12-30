#!/usr/bin/env python3
"""
atualizar_camada_coletas.py
---------------------------
Troca só a camada "Coletas" (cev = eventos, csp = espécies) nos pacotes de relevo do Atlas, sem refazer o relevo.

Para que serve: quando muda a base de ocorrências, o relevo, o uso e as áreas protegidas continuam iguais. Os scripts
ridgeline_nacional.py e ridgeline_detalhe.py refazem tudo, mas precisam de dois insumos não versionados (a grade do GEE
e as linhas do IBGE). Este aqui usa só o que está no repositório.

Entradas: saida/coletas_grade.npz (rode antes scripts/coletas_grade.py)
Altera  : web_atlas/relevo_nacional.json e web_atlas/detalhe/u*.json (campos cev e csp)
Uso     : python scripts/atualizar_camada_coletas.py            grava
          python scripts/atualizar_camada_coletas.py --conferir  só compara, não grava

O que pode quebrar: se a grade do GEE for exportada com outro recorte, as dimensões deixam de bater e o script para com
"fora da grade". Nesse caso, rode os dois scripts ridgeline_*.
"""
import os, sys, json, gzip, base64, glob
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(BASE, "web_atlas")
CONFERIR = "--conferir" in sys.argv
F = 2                                  # agregação do mapa nacional (0,01° → 0,02°), igual a ridgeline_nacional.py
cz = np.load(os.path.join(BASE, "saida", "coletas_grade.npz"))
cam = {k: cz[k] for k in ("cev", "csp")}
H, W = cam["cev"].shape

# empacotar e desempacotar, no mesmo formato dos scripts ridgeline_*
b64 = lambda x: base64.b64encode(gzip.compress(x.astype("uint8").tobytes(), 9, mtime=0)).decode()
abre = lambda s, ny, nx: np.frombuffer(gzip.decompress(base64.b64decode(s)), "uint8").reshape(ny, nx)

def moda_valida(x, nulo):
    """Valor mais frequente do bloco F × F entre os não nulos, se ocupar metade ou mais (igual a ridgeline_nacional.py)."""
    x = x.astype("int32")
    b = x.reshape(H // F, F, W // F, F).transpose(0, 2, 1, 3).reshape(H // F, W // F, F * F)
    out = np.full(b.shape[:2], nulo, "int32"); melhor = np.zeros(b.shape[:2], "int32")
    for v in np.unique(b[b != nulo]):
        n = (b == v).sum(axis=2); m = n > melhor
        out[m] = v; melhor[m] = n[m]
    out[melhor < (F * F) / 2] = nulo
    return out

def troca(arq, novas):
    """Compara as camadas novas com as do arquivo e grava só se alguma mudou. Devolve o nº de células diferentes."""
    with open(arq) as f: d = json.load(f)
    dif = {k: int((abre(d[k], d["ny"], d["nx"]) != v).sum()) for k, v in novas.items()}
    if any(dif.values()) and not CONFERIR:
        for k, v in novas.items():
            if dif[k]: d[k] = b64(v)
        with open(arq, "w") as f: json.dump(d, f)
    return dif

# ----------------------------- mapa nacional -----------------------------
arq = os.path.join(WEB, "relevo_nacional.json")
with open(arq) as f: nac = json.load(f)
assert (nac["ny"], nac["nx"]) == (H // F, W // F), "mapa nacional fora da grade"
chap = abre(nac["uid"], nac["ny"], nac["nx"]) != 255
print("nacional:", troca(arq, {k: np.where(chap, moda_valida(v, 255), 255) for k, v in cam.items()}))

# ----------------------------- recortes de detalhe -----------------------------
tot = {"cev": 0, "csp": 0}
for arq in sorted(glob.glob(os.path.join(WEB, "detalhe", "u*.json"))):
    with open(arq) as f: d = json.load(f)
    r0 = round((nac["norte"] - d["norte"]) / d["grau"]); c0 = round((d["oeste"] - nac["oeste"]) / d["grau"])
    rec = {k: v[r0:r0 + d["ny"], c0:c0 + d["nx"]] for k, v in cam.items()}
    assert rec["cev"].shape == (d["ny"], d["nx"]), f"{os.path.basename(arq)} fora da grade"
    for k, n in troca(arq, rec).items(): tot[k] += n
print("detalhe:", tot, "(células diferentes;", "nada gravado)" if CONFERIR else "arquivos atualizados)")
