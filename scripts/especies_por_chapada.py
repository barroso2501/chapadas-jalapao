#!/usr/bin/env python3
"""
especies_por_chapada.py
-----------------------
Leva para o Atlas das Chapadas a informação de flora do projeto Espécies Ameaçadas
(github.com/barroso2501/especies), respeitando as decisões daquele projeto:
  D4  detecção regional — nada de cruzar ponto com pixel; a unidade é o hexágono
  D5  grade hexagonal de 40.000 ha em Albers SIRGAS 2000
  D8  base integrada GBIF + acréscimo do speciesLink
  D12 base válida = _6, sem as cópias da mesma coleta publicadas por mais de um herbário. A _5 (usada na v0.18.0 e
      na v0.19.0) contava essas cópias como eventos separados e quase dobrava os hexágonos padronizáveis
  D9  só plantas terrestres (coluna em_analise) e só nativas (origem = 'nativa')
  D10 padronização por cobertura (Chao & Jost 2012): corte 0,7; mínimo de 20 eventos e 10 espécies;
      padronizável se a cobertura extrapolada ao dobro da amostra atinge 0,7; janela: todos os anos
  D2  categoria de ameaça das portarias do MMA, já cruzada na tabela da Flora e Funga do Brasil

Atribuição às chapadas (decisão do Mario, 30/12/2026): um hexágono pertence a uma unidade quando
≥ 50% da sua área está nela. Unidades sem nenhum hexágono assim ficam sem dado de flora.

Entradas (argumentos):
  1  ocorrencias_flora_integrada_6.parquet    (projeto especies; não publicada: ver ARQUIVOS_FORA_DO_REPOSITORIO.md lá)
  2  hex_40k_albers.gpkg ou .parquet          (grade D5; o .parquet está no repositório especies, em
                                               dados/biomas_2025/grade_regenerada/)
  3  ffb_393.434_flora_nomes_aceitos.csv      (FFB com categoria de ameaça, D2)
Também usa dados/ibge/geom_area_chapadas_brasil.gpkg (não versionado). Se ele faltar, o script reaproveita a atribuição
hexágono → unidade já gravada em saida/especies_hex_chapadas.csv, que só depende da grade e das chapadas, não da
base de ocorrências. O JSON de proveniência registra qual dos dois caminhos foi usado.

Saídas:
  saida/especies_hex_chapadas.csv     um hexágono por linha (unidade, fração na chapada, métricas)
  saida/especies_por_chapada.csv      uma unidade por linha
  saida/especies_ameacadas_chapadas.csv  espécies ameaçadas registradas por unidade (nome, família, categoria, nº de hexágonos)
  saida/especies_proveniencia.json    SHA-256 das entradas e conferências

Uso: python scripts/especies_por_chapada.py <ocorrencias.parquet> <hex_40k_albers.gpkg|.parquet> <ffb_nomes_aceitos.csv>
"""
import os, sys, json, hashlib
import numpy as np, pandas as pd, geopandas as gpd
import pyarrow.parquet as pq
from scipy.special import gammaln

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(BASE, "saida")

# ----------------------------- parâmetros -----------------------------
FRAC_MIN = 0.5            # fração mínima do hexágono dentro da unidade para atribuí-lo a ela
COB = 0.7                 # nível de cobertura (D10)
MIN_EV, MIN_SP = 20, 10   # mínimos de eventos e de espécies (D10)
# base de ocorrências válida no projeto especies (D12) e o total de padronizáveis que ela deve dar no país (D10)
BASE_SHA = "1f6542863f47690101dea3b79dd0e9b96c123929ee48ed2dcfdec0c24106f4cf"
BASE_PADRONIZAVEIS = 3186

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

# ----------------------------- estimadores de cobertura (Chao & Jost 2012; Chao et al. 2014) -----------------------------
def lbinom(a, b):        # log de C(a, b), com C = 0 quando b > a (devolve -inf)
    a = np.asarray(a, float); out = np.full(np.broadcast(a, b).shape, -np.inf)
    ok = a >= b
    out[ok] = gammaln(a[ok] + 1) - gammaln(b + 1) - gammaln(a[ok] - b + 1)
    return out

def stats(x):
    """x = eventos por espécie num hexágono. Devolve n, S, cobertura observada, cobertura em 2n e riqueza a COB."""
    x = np.asarray(x, float); n, s = x.sum(), len(x)
    f1, f2 = (x == 1).sum(), (x == 2).sum()
    if n < 2:
        return n, s, np.nan, np.nan, np.nan
    A = (n - 1) * f1 / ((n - 1) * f1 + 2 * f2) if f2 > 0 else ((n - 1) * (f1 - 1) / ((n - 1) * (f1 - 1) + 2) if f1 > 0 else 0)
    c_n = 1 - f1 / n * A
    c_2n = 1 - f1 / n * A ** (n + 1)
    # riqueza no nível COB
    if c_n >= COB:                                   # interpolação (rarefação) até a cobertura alvo
        def cob(m):  return 1 - np.sum(x / n * np.exp(lbinom(n - x, m) - lbinom(n - 1, m)))
        lo, hi = 1, int(n)
        while hi - lo > 1:
            mid = (lo + hi) // 2
            lo, hi = (mid, hi) if cob(mid) < COB else (lo, mid)
        m = hi
        rich = np.sum(1 - np.exp(lbinom(n - x, m) - lbinom(n, m)))
    elif c_2n >= COB and 0 < A < 1:                   # extrapolação até 2n
        mstar = np.log((1 - COB) * n / f1) / np.log(A) - 1
        f0 = (n - 1) / n * (f1 ** 2 / (2 * f2) if f2 > 0 else f1 * (f1 - 1) / 2)
        rich = s + (f0 * (1 - (1 - f1 / (n * f0 + f1)) ** mstar) if f0 > 0 else 0)
    else:
        rich = np.nan
    return n, s, c_n, c_2n, rich

def main(arq_oc, arq_hex, arq_ffb):
    # ---------- a base é a válida? ----------
    # Se o projeto especies publicar uma base nova, atualize BASE_SHA e BASE_PADRONIZAVEIS no bloco de parâmetros.
    sha_oc = sha(arq_oc)
    if sha_oc != BASE_SHA:
        sys.exit(f"ERRO: {os.path.basename(arq_oc)} não é a base válida (D12, _6). sha256 lido: {sha_oc}")

    # ---------- ocorrências: plantas terrestres nativas (D9) ----------
    oc = pq.read_table(arq_oc, columns=["hex_id", "nome_aceito_ffb", "origem", "em_analise", "fonte"]).to_pandas()
    oc = oc[oc.em_analise & (oc.origem == "nativa") & oc.nome_aceito_ffb.notna()]
    print(f"eventos de nativas em análise: {len(oc):,}")

    # ---------- métricas para TODOS os hexágonos (referência e conferência com a D10) ----------
    cont = oc.groupby(["hex_id", "nome_aceito_ffb"]).size()
    linhas = []
    for h, x in cont.groupby(level=0):
        n, s, c_n, c_2n, rich = stats(x.values)
        linhas.append((h, int(n), s, c_n, c_2n, rich))
    M = pd.DataFrame(linhas, columns=["hex_id", "eventos", "especies", "cob_obs", "cob_2n", "riqueza_07"])
    M["padronizavel"] = (M.eventos >= MIN_EV) & (M.especies >= MIN_SP) & (M.cob_2n >= COB)
    M.loc[~M.padronizavel, "riqueza_07"] = np.nan
    print(f"hexágonos padronizáveis a {COB}: {M.padronizavel.sum():,} (KB D10, todos os anos: {BASE_PADRONIZAVEIS:,})")
    assert M.padronizavel.sum() == BASE_PADRONIZAVEIS, "total de padronizáveis diferente do da D10: confira filtro e parâmetros"

    # ---------- grade e chapadas ----------
    hexg = gpd.read_parquet(arq_hex) if arq_hex.endswith(".parquet") else gpd.read_file(arq_hex)
    hexg = hexg[hexg.frac_brasil > 0]
    arq_chap = os.path.join(BASE, "dados", "ibge", "geom_area_chapadas_brasil.gpkg")
    arq_atrib = os.path.join(S, "especies_hex_chapadas.csv")
    if os.path.exists(arq_chap):                     # caminho completo: cruza a grade com os polígonos do IBGE
        atribuicao = "cruzamento da grade com geom_area_chapadas_brasil.gpkg"
        chap = gpd.read_file(arq_chap)[["nm_unidade", "geometry"]]
        chap = chap.to_crs(hexg.crs).dissolve("nm_unidade").reset_index()
        inter = gpd.overlay(hexg[["hex_id", "area_ha", "geometry"]], chap, how="intersection", keep_geom_type=True)
        inter["frac"] = inter.geometry.area / 1e4 / inter.area_ha
        inter = inter.groupby(["hex_id", "nm_unidade"]).frac.sum().reset_index()
    else:                                            # sem os polígonos: usa a atribuição já calculada
        atribuicao = "reaproveitada de saida/especies_hex_chapadas.csv (polígonos do IBGE ausentes)"
        inter = pd.read_csv(arq_atrib)[["hex_id", "nm_unidade", "frac"]]
        assert inter.hex_id.isin(hexg.hex_id).all(), "hexágono do CSV que não existe na grade: a grade mudou"
    print("atribuição hexágono → unidade:", atribuicao)
    H = inter[inter.frac >= FRAC_MIN].merge(M, on="hex_id", how="left")
    H["eventos"] = H.eventos.fillna(0).astype(int); H["especies"] = H.especies.fillna(0).astype(int)
    H["padronizavel"] = H.padronizavel.fillna(False).astype(bool)
    H.to_csv(os.path.join(S, "especies_hex_chapadas.csv"), index=False)

    # referência: densidade mediana de eventos por hexágono no Brasil (inclui hexágonos sem registro)
    todos = hexg[["hex_id"]].merge(M[["hex_id", "eventos"]], on="hex_id", how="left").fillna({"eventos": 0})
    ref_med = float(todos.eventos.median()); ref_pad = float(M.padronizavel.sum() / len(hexg))

    # ---------- ameaçadas (D2) ----------
    ffb = pd.read_csv(arq_ffb, encoding="utf-8-sig", low_memory=False,
                      usecols=["nome_cientifico", "familia", "ameacada", "categoria_ameaca", "endemismo"])
    ffb = ffb.drop_duplicates("nome_cientifico")
    ameac = ffb[ffb.ameacada.astype(str).str.lower().isin(["true", "sim", "1"])].set_index("nome_cientifico")

    oc_h = oc[oc.hex_id.isin(H.hex_id)].merge(H[["hex_id", "nm_unidade"]], on="hex_id")
    U, A = [], []
    for u, g in H.groupby("nm_unidade"):
        o = oc_h[oc_h.nm_unidade == u]
        sp = o.groupby("nome_aceito_ffb").hex_id.nunique()
        am = sp[sp.index.isin(ameac.index)]
        for nome, nh in am.items():
            r = ameac.loc[nome]
            A.append(dict(unidade=u, especie=nome, familia=r.familia, categoria=r.categoria_ameaca,
                          endemica=r.endemismo, hexagonos=int(nh), eventos=int((o.nome_aceito_ffb == nome).sum())))
        cat = pd.Series([ameac.loc[n].categoria_ameaca for n in am.index], dtype=object)
        U.append(dict(unidade=u, hexagonos=len(g), hex_com_registro=int((g.eventos > 0).sum()),
                      eventos=int(g.eventos.sum()), eventos_por_hex_mediana=float(g.eventos.median()),
                      especies=int(len(sp)), ameacadas=int(len(am)),
                      cr=int(cat.str.startswith("CR").sum()), en=int((cat == "EN").sum()), vu=int((cat == "VU").sum()),
                      hex_padronizaveis=int(g.padronizavel.sum()),
                      pct_padronizaveis=round(100 * g.padronizavel.mean(), 1),
                      riqueza_07_mediana=float(g.riqueza_07.median()) if g.padronizavel.any() else None))
    pd.DataFrame(U).to_csv(os.path.join(S, "especies_por_chapada.csv"), index=False)

    # total das chapadas (todas as unidades juntas; espécies contadas uma vez só)
    spt = oc_h.nome_aceito_ffb.unique(); amt = [n for n in spt if n in ameac.index]
    catt = pd.Series([ameac.loc[n].categoria_ameaca for n in amt], dtype=object)
    total = dict(unidades=len(U), hexagonos=int(len(H)), hex_com_registro=int((H.eventos > 0).sum()),
                 eventos=int(H.eventos.sum()), eventos_por_hex_mediana=float(H.eventos.median()),
                 especies=int(len(spt)), ameacadas=len(amt), cr=int(catt.str.startswith("CR").sum()),
                 en=int((catt == "EN").sum()), vu=int((catt == "VU").sum()),
                 pct_padronizaveis=round(100 * H.padronizavel.mean(), 1))
    json.dump(total, open(os.path.join(S, "especies_total.json"), "w"), ensure_ascii=False, indent=1)
    pd.DataFrame(A).sort_values(["unidade", "categoria", "especie"]).to_csv(
        os.path.join(S, "especies_ameacadas_chapadas.csv"), index=False)

    prov = dict(atribuicao=atribuicao, janela="todos os anos",
                entradas={os.path.basename(p): sha(p) for p in (arq_oc, arq_hex, arq_ffb)},
                filtro="em_analise & origem == 'nativa' & nome_aceito_ffb não nulo",
                eventos=int(len(oc)), hex_padronizaveis_brasil=int(M.padronizavel.sum()),
                referencia=dict(eventos_por_hex_mediana_brasil=ref_med, frac_hex_padronizaveis_brasil=round(ref_pad, 4)),
                parametros=dict(FRAC_MIN=FRAC_MIN, COB=COB, MIN_EV=MIN_EV, MIN_SP=MIN_SP),
                unidades_com_dado=len(U))
    json.dump(prov, open(os.path.join(S, "especies_proveniencia.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(prov["referencia"]), f"unidades com dado: {len(U)} de 41")

if __name__ == "__main__":
    main(*sys.argv[1:4])
