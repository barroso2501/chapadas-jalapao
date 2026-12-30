#!/usr/bin/env python3
"""
dados_atlas.py
--------------
Reúne, num único JSON, todos os números que a página do Atlas das Chapadas mostra (exceto o relevo, que vem de
dados_relevo_atlas.py). A página não calcula nada: só desenha o que está aqui — assim cada número da página
rastreia até um CSV do repositório.

Entradas: saida/indicadores_chapadas.csv, saida/chapadas_brasil_unidades.csv, saida/h2a_*.csv, saida/h2b_ucs.csv,
          saida/gradiente_ocidental_baiano_tabela.csv, dados/gee/*.csv
          dados/gee/biomas_entorno_chapadas.csv (opcional; gee/05)
Saída   : web_atlas/dados_atlas.json
"""
import os, json
import numpy as np, pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # raiz do repositório
S, G = os.path.join(BASE, "saida"), os.path.join(BASE, "dados", "gee")
OUT = os.path.join(BASE, "web_atlas"); os.makedirs(OUT, exist_ok=True)
NATIVAS = [3, 4, 5, 6, 7, 49, 10, 12, 77, 11, 84, 50, 32, 29, 13]
r1 = lambda x: None if pd.isna(x) else round(float(x), 1)

ind = pd.read_csv(os.path.join(S, "indicadores_chapadas.csv"))
inv = pd.read_csv(os.path.join(S, "chapadas_brasil_unidades.csv"))
inv_u = inv.groupby("unidade").agg(dominio=("nm_dominio", lambda s: s.iloc[s.index[0] - s.index[0]]),
                                   lon=("lon", "first"), lat=("lat", "first"),
                                   nome_outro=("nome_sugere_outro_compartimento", "first")).reset_index()

# nativa fora de AP por unidade (2025) e participação no remanescente desprotegido
a = pd.read_csv(os.path.join(G, "lulc_chapada_modelado_ap.csv"))
a["nat"] = a.classe.isin(NATIVAS)
n25 = a[(a.ano == 2025) & a.nat]
fora = n25[n25.cat_ap == 0].groupby("unidade").area_ha.sum()
dentro = n25.groupby("unidade").area_ha.sum()
uids = a.drop_duplicates("unidade").set_index("unidade").uid.astype(int)

unidades = []
for _, r in ind.iterrows():
    u = r.unidade; iv = inv_u[inv_u.unidade == u].iloc[0]
    unidades.append(dict(
        nome=u, uid=int(uids[u]), area_km2=int(r.area_km2), dominio=iv.dominio, lon=r1(iv.lon), lat=r1(iv.lat),
        nome_sugere_outro=bool(iv.nome_outro),
        nat1985=r1(r.nativa_1985_pct), nat2025=r1(r.nativa_2025_pct), perda_pp=r1(r.perda_pp),
        decada=r.decada_maior_perda, antropico=r1(r.antropico_2025_pct), dominante=r.classe_antropica_dominante_2025,
        comp={k: r1(r[f"{k}_no_antropico_2025_pct"]) for k in
              ["soja", "silvicultura", "pastagem", "outras lavouras", "mosaico de usos", "outros antrópicos"]},
        chegada_soja=r.chegada_soja_5pct, chegada_silv=r.chegada_silvicultura_1pct,
        nat_fora_ap_km2=round(float(fora.get(u, 0)) / 100), nat_fora_ap_pct=r1(100 * fora.get(u, 0) / dentro.get(u, np.nan))))

# ---------- bioma e linha de base do entorno (gee/05_biomas_e_entorno_chapadas.js) ----------
# Bioma: % da área da unidade em cada bioma IBGE. Entorno: anel de 10 km sem chapadas; nativa 1985/2025 e
# biomas do anel. Se o CSV ainda não existe, a página simplesmente não mostra esses campos.
ARQ_BIO = os.path.join(G, "biomas_entorno_chapadas.csv")
if os.path.exists(ARQ_BIO):
    bio = pd.read_csv(ARQ_BIO)
    for u in unidades:
        b = bio[bio.uid == u["uid"]]
        for zona, chave in (("chapada", "biomas"), ("anel", "anel_biomas")):
            z = b[b.zona == zona].groupby("bioma").area_ha.sum().sort_values(ascending=False)
            u[chave] = [{"bioma": k, "pct": r1(100 * v / z.sum())} for k, v in z.items() if 100 * v / z.sum() >= 0.5]
        an = b[b.zona == "anel"][["area_ha", "nat1985_ha", "nat2025_ha"]].sum()
        if an.area_ha > 0:
            u["anel"] = dict(nat1985=r1(100 * an.nat1985_ha / an.area_ha), nat2025=r1(100 * an.nat2025_ha / an.area_ha),
                             area_km2=round(an.area_ha / 100))
            u["anel"]["perda_pp"] = r1(u["anel"]["nat1985"] - u["anel"]["nat2025"])
        # Conferência com a área do Atlas. O script 05 recorta a chapada pela geometria simplificada (500 m),
        # o que corta bordas: o CSV fica 2–8% abaixo. Por isso a ficha usa os números de nativa do Atlas
        # para a chapada e o CSV só para a % por bioma e para o anel. Aviso apenas acima de 10%.
        ch = b[b.zona == "chapada"].area_ha.sum() / 100
        if ch and abs(ch / u["area_km2"] - 1) > 0.10:
            print(f"AVISO {u['nome']}: área no CSV de biomas {ch:.0f} km² vs Atlas {u['area_km2']} km²")
        u["bioma"] = u["biomas"][0]["bioma"] if u.get("biomas") else None
        u["bioma_misto"] = bool(u.get("biomas")) and u["biomas"][0]["pct"] < 80   # transição: < 80% num bioma só
else:
    print("biomas_entorno_chapadas.csv ausente: ficha e tabela sem bioma/entorno")

# ---------- flora registrada (scripts/especies_por_chapada.py; projeto barroso2501/especies) ----------
# Agregada por hexágono de 40 mil ha (D4/D5 do projeto). Ameaçadas: portarias do MMA via FFB.
ARQ_SP = os.path.join(S, "especies_por_chapada.csv")
flora_ref = None
if os.path.exists(ARQ_SP):
    sp = pd.read_csv(ARQ_SP).set_index("unidade")
    am = pd.read_csv(os.path.join(S, "especies_ameacadas_chapadas.csv"))
    ordem_cat = {"CR": 0, "CR (PE)": 0, "CR|EN": 0, "EN": 1, "VU": 2}
    am["o"] = am.categoria.map(ordem_cat).fillna(3)
    for u in unidades:
        if u["nome"] not in sp.index:
            u["flora"] = None; continue
        r = sp.loc[u["nome"]]
        lista = am[am.unidade == u["nome"]].sort_values(["o", "especie"])
        u["flora"] = dict(hex=int(r.hexagonos), hex_reg=int(r.hex_com_registro), eventos=int(r.eventos),
                          ev_med=r1(r.eventos_por_hex_mediana), especies=int(r.especies), ameacadas=int(r.ameacadas),
                          cr=int(r.cr), en=int(r.en), vu=int(r.vu), pad=int(r.hex_padronizaveis),
                          pct_pad=r1(r.pct_padronizaveis),
                          riq07=(round(float(r.riqueza_07_mediana)) if r.hex_padronizaveis >= 3 else None),
                          lista=[[x.especie, x.familia, x.categoria, int(x.hexagonos)] for x in lista.itertuples()])
    pv = json.load(open(os.path.join(S, "especies_proveniencia.json"), encoding="utf-8"))
    flora_ref = dict(ev_med_brasil=pv["referencia"]["eventos_por_hex_mediana_brasil"],
                     pct_pad_brasil=r1(100 * pv["referencia"]["frac_hex_padronizaveis_brasil"]))
    flora_ref["total"] = json.load(open(os.path.join(S, "especies_total.json"), encoding="utf-8"))
else:
    print("especies_por_chapada.csv ausente: Atlas sem flora")

tot_nat85 = a[(a.ano == 1985) & a.nat].area_ha.sum(); tot85 = a[a.ano == 1985].area_ha.sum()
tot_nat25 = n25.area_ha.sum(); tot25 = a[a.ano == 2025].area_ha.sum()
resumo = dict(area_km2=round(tot25 / 100), unidades=len(unidades), poligonos=2984,
              nat1985=r1(100 * tot_nat85 / tot85), nat2025=r1(100 * tot_nat25 / tot25),
              perda_km2=round((tot_nat85 - tot_nat25) / 100),
              fora_ap_pct=r1(100 * fora.sum() / tot_nat25),
              top3_fora_pct=r1(100 * fora.sort_values(ascending=False).head(3).sum() / fora.sum()),
              top3_fora=list(fora.sort_values(ascending=False).head(3).index),
              fonte="IBGE Geomorfologia 1:250.000 (v2026); MapBiomas Coleção 11; WDPA; TerraClimate")

h2a = pd.read_csv(os.path.join(S, "h2a_por_categoria.csv")).to_dict("records")
h2a_mod = pd.read_csv(os.path.join(S, "h2a_por_categoria_modelado.csv")).to_dict("records")
h2a_onde = pd.read_csv(os.path.join(S, "h2a_onde_esta_remanescente.csv")).to_dict("records")
h2a_ev = pd.read_csv(os.path.join(S, "h2a_perda_evitada.csv")).to_dict("records")

uc = pd.read_csv(os.path.join(S, "h2b_ucs.csv"))
uc = uc[uc.ha_sobre_chapada >= 100]
uc["x"] = np.where(uc.chegada_soja.notna() & ~uc.censurado.astype(bool), uc.ano_ap - uc.chegada_soja, np.nan)
ucs = [dict(nome=r.NAME, grupo=r.grupo, ano=None if pd.isna(r.ano_ap) else int(r.ano_ap),
            chegada=None if pd.isna(r.chegada_soja) else int(r.chegada_soja), censurado=bool(r.censurado),
            posicao=r.posicao, ha=round(r.ha_sobre_chapada), aplan=r1(100 * r.frac_aplanamento) if not pd.isna(r.frac_aplanamento) else None,
            x=None if pd.isna(r.x) else int(r.x), anel10_2025=r1(r.anel10_nativa_2025_pct))
       for _, r in uc.iterrows()]

gr = pd.read_csv(os.path.join(S, "gradiente_ocidental_baiano_tabela.csv"), header=[0, 1], index_col=0)
gr = gr["fora_ap_aplanamento"]; gr = gr[gr.area_km2 >= 100]
gradiente = dict(chuva=[dict(mm=int(i) + 25, nat=r1(r.nativa_pct), soja=r1(r.soja_pct), km2=round(r.area_km2)) for i, r in gr.iterrows()],
                 lon=pd.read_csv(os.path.join(G, "chuva_por_longitude_ocidental_baiano.csv")).sort_values("lon").round(1).to_dict("records"))

# composição da área convertida e biomas do conjunto das chapadas (ponderados pela área de cada unidade)
conv = {k: 0.0 for k in unidades[0]["comp"]}; bio_tot = {}
for u in unidades:
    a_conv = u["area_km2"] * u["antropico"] / 100
    for k, v in u["comp"].items(): conv[k] += a_conv * v / 100
    for b in u.get("biomas") or []: bio_tot[b["bioma"]] = bio_tot.get(b["bioma"], 0) + u["area_km2"] * b["pct"] / 100
tc, tb = sum(conv.values()), sum(bio_tot.values())
resumo["comp"] = {k: r1(100 * v / tc) for k, v in conv.items()}
resumo["antropico_km2"] = round(tc)
resumo["biomas"] = [{"bioma": k, "pct": r1(100 * v / tb)} for k, v in sorted(bio_tot.items(), key=lambda x: -x[1])] if tb else []

dados = dict(resumo=resumo, unidades=unidades, h2a=h2a, h2a_mod=h2a_mod, h2a_onde=h2a_onde, h2a_evitada=h2a_ev,
             ucs=ucs, gradiente=gradiente, flora_ref=flora_ref)
with open(os.path.join(OUT, "dados_atlas.json"), "w") as f:
    json.dump(dados, f, ensure_ascii=False, separators=(",", ":"))
print(json.dumps(resumo, ensure_ascii=False), os.path.getsize(os.path.join(OUT, "dados_atlas.json")) // 1024, "KB")
