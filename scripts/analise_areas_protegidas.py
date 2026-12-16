#!/usr/bin/env python3
"""
analise_areas_protegidas.py
---------------------------
Testes de H2a e H2b (docs/hipoteses_chapadas_brasil.md) com as duas exportações de
gee/02_areas_protegidas_chapadas.js (MapBiomas C11, WDPA).

H2a — retenção de vegetação nativa por categoria de AP (integral | APA | outra uso sust. | TI | fora):
  (a) descritivo: % nativa 1985 e 2025, por categoria e por modelado (aplanamento × dissecação);
  (b) onde está o remanescente: participação de cada categoria na vegetação nativa de 2025;
  (c) perda evitada com contrafactual simples: para cada AP-pixel, a perda que teria ocorrido se seguisse
      a taxa do entorno FORA de AP na MESMA unidade e MESMO modelado, a partir do ano de criação da AP
      (ou 1985, se anterior). Não é pareamento estatístico — é a referência mais simples que controla
      região, relevo e período.
H2b — inversão de valor da terra (só UCs; TIs excluídas):
  chegada local da soja = 1º ano com soja ≥ LIMIAR do anel de 30 km por 3 anos seguidos;
  posição da criação: antes (< chegada − 5), indeterminada (± 5), depois (> chegada + 5),
  "anterior à soja no Cerrado" (criação ≤ 1974, mesmo com chegada censurada ≤ 1985), "sem soja".
  Testa se UCs criadas antes da chegada estão mais sobre aplanamento.

Entradas : dados/gee/lulc_chapada_modelado_ap.csv, dados/gee/areas_protegidas_chapadas.csv
Saídas   : saida/h2a_*.csv, saida/h2b_ucs.csv, saida/fig_h2a_retencao.png, saida/fig_h2b_aplanamento.png
"""
import os
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # raiz do repositório
SAIDA, GEE = os.path.join(BASE, "saida"), os.path.join(BASE, "dados", "gee")
NATIVAS = [3, 4, 5, 6, 7, 49, 10, 12, 77, 11, 84, 50, 32, 29, 13]   # mesma lista de analise_lulc_chapadas.py
CAT = {0: "fora de AP", 1: "proteção integral", 2: "APA", 3: "outra uso sustentável", 4: "terra indígena"}
MOD = {1: "aplanamento", 2: "dissecação", 3: "outro"}
LIMIAR_SOJA, PERSIST, FAIXA = 0.05, 3, 5
ANO_SOJA_CERRADO = 1974      # premissa documentada: soja no Cerrado antes de meados dos anos 1970 era marginal
MIN_HA_CHAPADA = 100         # H2b: UCs com menos de 100 ha sobre chapada ficam fora (fração de modelado instável)

a = pd.read_csv(os.path.join(GEE, "lulc_chapada_modelado_ap.csv"))
a["nat"] = a["classe"].isin(NATIVAS)
a["cat"] = a["cat_ap"].astype(int).map(CAT); a["mod"] = a["modelado"].astype(int).map(MOD)
anos = sorted(a.ano.unique())

# ---------------- H2a (a): % nativa por categoria × modelado ----------------
def pct_nativa(df, chaves):
    t = df.groupby(chaves + ["ano"]).apply(lambda x: pd.Series({
        "area_ha": x.area_ha.sum(), "nat_ha": x.loc[x.nat, "area_ha"].sum()}), include_groups=False)
    t["nat_pct"] = 100 * t.nat_ha / t.area_ha
    w = t.nat_pct.unstack("ano")[[1985, 2025]].round(1)
    w.columns = ["nativa_1985_pct", "nativa_2025_pct"]
    w["perda_pp"] = (w.nativa_1985_pct - w.nativa_2025_pct).round(1)
    w["area_km2"] = (t.area_ha.xs(2025, level="ano") / 100).round(0)
    return w.reset_index()
h2a_cat = pct_nativa(a, ["cat"])
h2a_cat_mod = pct_nativa(a[a["mod"] != "outro"], ["cat", "mod"])

# ---------------- H2a (b): onde está o remanescente de 2025 ----------------
n25 = a[(a.ano == 2025) & a.nat].groupby("cat").area_ha.sum()
h2a_onde = (100 * n25 / n25.sum()).round(1).rename("pct_do_remanescente_2025").reset_index()
h2a_onde["remanescente_km2"] = (n25 / 100).round(0).values

# ---------------- H2a (c): perda evitada com contrafactual do entorno ----------------
# nativa por (unidade, modelado, categoria, ano_ap, ano)
g = a.groupby(["unidade", "mod", "cat", "ano_ap", "ano"]).apply(
    lambda x: x.loc[x.nat, "area_ha"].sum(), include_groups=False).rename("nat").reset_index()
fora = g[g.cat == "fora de AP"].groupby(["unidade", "mod", "ano"]).nat.sum()
linhas = []
for (u, m, c, aap), sub in g[g.cat != "fora de AP"].groupby(["unidade", "mod", "cat", "ano_ap"]):
    base = 1985 if aap <= 1985 or aap == 1 else min([y for y in anos if y >= aap], default=None)
    if base is None or base == 2025: continue
    s = sub.set_index("ano").nat
    try:
        f0, f1 = fora.loc[(u, m, base)], fora.loc[(u, m, 2025)]
    except KeyError:
        continue
    if f0 <= 0 or s.get(base, 0) <= 0: continue
    obs = s.get(2025, 0); esp = s[base] * f1 / f0
    linhas.append(dict(unidade=u, modelado=m, categoria=c, ano_ap=int(aap), ano_base=base,
                       nativa_base_ha=s[base], nativa_2025_obs_ha=obs, nativa_2025_esperada_ha=esp))
pe = pd.DataFrame(linhas)
h2a_evitada = pe.groupby("categoria")[["nativa_base_ha", "nativa_2025_obs_ha", "nativa_2025_esperada_ha"]].sum()
h2a_evitada["perda_obs_pct"] = 100 * (1 - h2a_evitada.nativa_2025_obs_ha / h2a_evitada.nativa_base_ha)
h2a_evitada["perda_esperada_pct"] = 100 * (1 - h2a_evitada.nativa_2025_esperada_ha / h2a_evitada.nativa_base_ha)
h2a_evitada["perda_evitada_km2"] = (h2a_evitada.nativa_2025_obs_ha - h2a_evitada.nativa_2025_esperada_ha) / 100
h2a_evitada = h2a_evitada.round(1).reset_index()

for nome, df in (("h2a_por_categoria", h2a_cat), ("h2a_por_categoria_modelado", h2a_cat_mod),
                 ("h2a_onde_esta_remanescente", h2a_onde), ("h2a_perda_evitada", h2a_evitada)):
    df.to_csv(os.path.join(SAIDA, f"{nome}.csv"), index=False)

# ---------------- H2b: UCs × chegada local da soja ----------------
b = pd.read_csv(os.path.join(GEE, "areas_protegidas_chapadas.csv"))
b = b[b.prio != 4].copy()                                     # sem TIs
b["grupo"] = np.select([b.prio == 5, b.DESIG.eq("Área de Proteção Ambiental"),
                        b.DESIG.eq("Reserva Particular do Patrimônio Natural")],
                       ["proteção integral", "APA", "RPPN"], "outra uso sustentável")
sj = sorted(c for c in b.columns if c.startswith("anel30_soja_"))
fr = b[sj].div(b["anel30_ha_total"], axis=0)
def chegada(row):
    ac = (row.values >= LIMIAR_SOJA).astype(int)
    for i in range(len(ac) - PERSIST + 1):
        if ac[i:i + PERSIST].all():
            return 1985 if i == 0 else 1985 + i, i == 0       # (ano, censurado)
    return np.nan, False
ch = fr.apply(chegada, axis=1, result_type="expand"); b["chegada_soja"], b["censurado"] = ch[0], ch[1]
b["ano_ap"] = b["ano_ap"].where(b["ano_ap"] < 9999)
def posicao(r):
    if pd.isna(r.ano_ap): return "ano desconhecido"
    if pd.isna(r.chegada_soja): return "sem soja no entorno"
    if r.ano_ap <= ANO_SOJA_CERRADO: return "antes (anterior à soja no Cerrado)"
    if r.censurado: return "indeterminada (chegada ≤1985)"
    d = r.ano_ap - r.chegada_soja
    return "antes" if d < -FAIXA else ("depois" if d > FAIXA else "indeterminada (±5 anos)")
b["posicao"] = b.apply(posicao, axis=1)
b["frac_aplanamento"] = b.ha_chapada_aplanamento / (b.ha_chapada_aplanamento + b.ha_chapada_disseccao)
b["ha_sobre_chapada"] = b.ha_chapada_aplanamento + b.ha_chapada_disseccao + b.ha_chapada_outro
b["nativa_dentro_2025_pct"] = 100 * b.ha_nativa_2025 / b.ha_total
b["anel10_nativa_1985_pct"] = 100 * b.anel_ha_nativa_1985 / b.anel_ha_total
b["anel10_nativa_2025_pct"] = 100 * b.anel_ha_nativa_2025 / b.anel_ha_total
b["anel30_soja_2025_pct"] = 100 * fr[sj[-1]]
cols = ["NAME", "DESIG", "grupo", "GOV_TYPE", "ano_ap", "chegada_soja", "censurado", "posicao",
        "ha_sobre_chapada", "frac_aplanamento", "nativa_dentro_2025_pct", "anel10_nativa_1985_pct",
        "anel10_nativa_2025_pct", "anel30_soja_2025_pct"]
b[cols].sort_values(["grupo", "ano_ap"]).round(3).to_csv(os.path.join(SAIDA, "h2b_ucs.csv"), index=False)
b = b[b.ha_sobre_chapada >= MIN_HA_CHAPADA].copy()

ORDEM = ["antes (anterior à soja no Cerrado)", "antes", "indeterminada (±5 anos)",
         "indeterminada (chegada ≤1985)", "depois", "sem soja no entorno", "ano desconhecido"]
def resumo(df):
    # mediana por UC e média ponderada pela área sobre chapada (UCs grandes pesam mais)
    w = df.ha_sobre_chapada
    return pd.Series({"n": len(df), "frac_aplan_mediana": df.frac_aplanamento.median(),
                      "frac_aplan_ponderada": np.average(df.frac_aplanamento.fillna(0), weights=w) if w.sum() else np.nan,
                      "anel10_nativa_2025_mediana": df.anel10_nativa_2025_pct.median(),
                      "anel30_soja_2025_mediana": df.anel30_soja_2025_pct.median()})
h2b = (b[b.grupo.isin(["proteção integral", "outra uso sustentável", "RPPN", "APA"])]
       .groupby(["grupo", "posicao"]).apply(resumo, include_groups=False).round(2).reset_index())
h2b["posicao"] = pd.Categorical(h2b.posicao, ORDEM, ordered=True)
h2b = h2b.sort_values(["grupo", "posicao"]); h2b.to_csv(os.path.join(SAIDA, "h2b_resumo.csv"), index=False)

# ---------------- figuras (estáticas, modo claro) ----------------
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK})
# Fig. H2a — % nativa 1985 → 2025 por categoria, em aplanamento e em dissecação
fig, axs = plt.subplots(1, 2, figsize=(10, 3.4), dpi=150, sharey=True)
ordem_cat = ["fora de AP", "APA", "outra uso sustentável", "proteção integral", "terra indígena"]
for ax, m in zip(axs, ["aplanamento", "dissecação"]):
    d = h2a_cat_mod[h2a_cat_mod["mod"] == m].set_index("cat").reindex(ordem_cat)
    y = np.arange(len(d))
    ax.hlines(y, d.nativa_2025_pct, d.nativa_1985_pct, color="#c9c9c9", lw=2)
    ax.scatter(d.nativa_1985_pct, y, s=36, color="#9a9a9a", label="1985", edgecolor="white", lw=1.5, zorder=3)
    ax.scatter(d.nativa_2025_pct, y, s=36, color="#257de0", label="2025", edgecolor="white", lw=1.5, zorder=3)
    for yi, v in zip(y, d.nativa_2025_pct):
        ax.text(v - 2, yi + .28, f"{v:.0f}%", ha="right", fontsize=7.5, color=INK2)
    ax.set_yticks(y); ax.set_yticklabels(ordem_cat); ax.set_xlim(0, 100); ax.set_title(m, loc="left", fontsize=9)
    ax.grid(axis="x", color=GRID, lw=.8); ax.set_axisbelow(True); ax.tick_params(axis="y", length=0)
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.set_xlabel("vegetação nativa (% da área)")
fig.legend(*axs[0].get_legend_handles_labels(), loc="upper right", ncol=2, frameon=False)
fig.suptitle("Vegetação nativa nas chapadas por categoria de área protegida e modelado, 1985 → 2025",
             x=.01, ha="left", fontsize=10, color=INK)
fig.tight_layout(rect=(0, 0, 1, .93)); fig.savefig(os.path.join(SAIDA, "fig_h2a_retencao.png")); plt.close()

# Fig. H2b — fração sobre aplanamento × (ano de criação − chegada local da soja), só proteção integral e outras UCs
uc = b[b.grupo.isin(["proteção integral", "outra uso sustentável", "RPPN"]) & b.frac_aplanamento.notna()
       & b.ano_ap.notna()].copy()
uc["x"] = np.where(uc.chegada_soja.notna() & ~uc.censurado.astype(bool), uc.ano_ap - uc.chegada_soja, np.nan)
fig, ax = plt.subplots(figsize=(9, 4.6), dpi=150)
cores = {"proteção integral": "#257de0", "outra uso sustentável": "#f2a600", "RPPN": "#f47230"}
for gname, sub in uc[uc.x.notna()].groupby("grupo"):
    ax.scatter(sub.x, sub.frac_aplanamento * 100, s=12 + np.sqrt(sub.ha_sobre_chapada) / 3, alpha=.8,
               color=cores[gname], edgecolor="white", lw=.8, label=gname)
ax.axvspan(-FAIXA, FAIXA, color="#f0f0f0", zorder=0)
ax.text(0, -4, "±5 anos da chegada", ha="center", fontsize=7.5, color=INK2)
rot = uc[uc.x.notna() & (uc.ha_sobre_chapada > 30000)].sort_values("x")
k_topo = 0
for _, r in rot.iterrows():
    if r.frac_aplanamento > .95:          # no topo os pontos se aglomeram: alterna lado e altura do rótulo
        dx, dy, ha = (-6, 9, "right") if k_topo % 2 == 0 else (6, -15, "left"); k_topo += 1
    else:
        dx, dy, ha = 6, 3, "left"
    ax.annotate(r.NAME.replace("Parque Estadual", "PE").replace("Parque Nacional", "PN")
                .replace("Estação Ecológica", "ESEC").replace("De ", "de ").replace("Do ", "do ").replace("Da ", "da ").replace("Das ", "das "),
                (r.x, r.frac_aplanamento * 100), fontsize=7, color=INK, xytext=(dx, dy), textcoords="offset points", ha=ha)
ax.set_xlabel("ano de criação − ano de chegada da soja no anel de 30 km  (negativo = criada antes)")
ax.set_ylabel("% da área sobre chapada em aplanamento")
ax.set_ylim(-8, 110); ax.grid(color=GRID, lw=.6); ax.set_axisbelow(True)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.legend(frameon=False, loc="lower left", fontsize=8)
n_fora = len(uc) - uc.x.notna().sum()
ax.set_title(f"UCs sobre chapadas: posição da criação em relação à chegada da soja (n = {uc.x.notna().sum()}; "
             f"{n_fora} sem data de chegada definida ficam na tabela)", loc="left", fontsize=9, color=INK)
fig.tight_layout(); fig.savefig(os.path.join(SAIDA, "fig_h2b_aplanamento.png")); plt.close()

pd.set_option("display.width", 220); pd.set_option("display.max_columns", 20)
print(h2a_cat.to_string(), "\n", h2a_cat_mod.to_string(), "\n", h2a_onde.to_string(), "\n", h2a_evitada.to_string())
print(h2b.to_string())
print(b[b.grupo == "proteção integral"][["NAME", "ano_ap", "chegada_soja", "censurado", "posicao", "ha_sobre_chapada",
      "frac_aplanamento", "anel10_nativa_1985_pct", "anel10_nativa_2025_pct", "anel30_soja_2025_pct"]]
      .sort_values("ano_ap").round(2).to_string())
