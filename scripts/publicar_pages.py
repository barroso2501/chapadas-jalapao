#!/usr/bin/env python3
"""
publicar_pages.py
-----------------
Monta a pasta docs/ com o Atlas das Chapadas pronto para o GitHub Pages (Settings → Pages →
"Deploy from a branch" → main, pasta /docs).

O que faz
  1. Copia web_atlas/ (index.html, dados_atlas.json, relevo_nacional.json, detalhe/*.json) para docs/,
     apagando antes a versão anterior do Atlas. Os documentos .md de docs/ são escritos à mão e ficam intactos;
     todo o resto de docs/ é gerado e não deve ser editado.
  2. Na cópia de index.html:
     - preenche VERSAO (topo do CHANGELOG.md) e REPO (endereço do repositório, parâmetro abaixo);
     - troca a meta de busca interna por descrição, Open Graph e ícone (para links compartilhados);
  3. Cria docs/.nojekyll (o GitHub serve os arquivos como estão, sem processar com Jekyll).
  4. Grava docs/MANIFESTO.txt: versão, data e SHA-256 de cada arquivo (proveniência do que foi publicado).
  5. Confere que todo arquivo que a página pede existe em docs/.

Uso:  python scripts/publicar_pages.py           (rode depois de dados_atlas.py e dos scripts ridgeline_*)
"""
import os, re, shutil, hashlib, datetime, glob

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGEM, DESTINO = os.path.join(BASE, "web_atlas"), os.path.join(BASE, "docs")

# ----------------------------- parâmetros -----------------------------
REPO = "https://github.com/barroso2501/chapadas-jalapao"     # ex.: "https://github.com/<usuario>/chapadas-jalapao" — vazio = rodapé sem link para o código
DESCRICAO = ("Atlas interativo das 41 unidades de chapada do Brasil (IBGE): onde estão, o que aconteceu com "
             "elas desde 1985 e o que resta. Linhas de crista, ocupação, áreas protegidas, bioma e entorno.")

# ----------------------------- 1. versão -----------------------------
m = re.search(r"^## v([\d.]+)", open(os.path.join(BASE, "CHANGELOG.md"), encoding="utf-8").read(), re.M)
versao = m.group(1) if m else "sem-versao"

# ----------------------------- 2. cópia limpa -----------------------------
os.makedirs(DESTINO, exist_ok=True)
for nome in os.listdir(DESTINO):
    p = os.path.join(DESTINO, nome)
    if nome.endswith(".md"):               # documentos escritos à mão (notas, hipóteses, relação com o especies)
        continue
    shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
os.makedirs(os.path.join(DESTINO, "detalhe"))
arquivos = ["dados_atlas.json", "relevo_nacional.json"] + \
           [os.path.relpath(p, ORIGEM) for p in sorted(glob.glob(os.path.join(ORIGEM, "detalhe", "u*.json")))]
for a in arquivos:
    shutil.copy2(os.path.join(ORIGEM, a), os.path.join(DESTINO, a))

# ----------------------------- 3. index.html ajustado -----------------------------
html = open(os.path.join(ORIGEM, "index.html"), encoding="utf-8").read()
html, n = re.subn(r"const VERSAO = '[^']*', REPO = '[^']*';", f"const VERSAO = '{versao}', REPO = '{REPO}';", html)
assert n == 1, "constantes VERSAO/REPO não encontradas no index.html"
icone = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' "
         "height='32' rx='6' fill='%230d3328'/%3E%3Cpath d='M3 22h6l4-8h8l4 8h4' fill='none' stroke='%23f3cf55' "
         "stroke-width='3'/%3E%3Cpath d='M9 22l4-8M21 14l4 8' stroke='%23e8458f' stroke-width='3'/%3E%3C/svg%3E")
meta = (f'<meta name="description" content="{DESCRICAO}">\n'
        f'<meta property="og:title" content="Atlas das Chapadas do Brasil">\n'
        f'<meta property="og:description" content="{DESCRICAO}">\n'
        f'<meta property="og:type" content="website">\n'
        f'<link rel="icon" href="{icone}">')
html, n = re.subn(r'<meta name="claude:search"[^>]*>', meta, html)
assert n == 1, "meta claude:search não encontrada"
open(os.path.join(DESTINO, "index.html"), "w", encoding="utf-8").write(html)
open(os.path.join(DESTINO, ".nojekyll"), "w").close()

# ----------------------------- 4. conferência: tudo o que a página busca existe -----------------------------
pedidos = set(re.findall(r"fetch\('([^'$]+)'\)", html))                 # caminhos fixos
pedidos |= {f"detalhe/u{i}.json" for i in range(41)}                     # recortes pedidos por uid
faltam = [p for p in pedidos if not os.path.exists(os.path.join(DESTINO, p))]
assert not faltam, f"arquivos que a página pede e não estão em docs/: {faltam}"

# ----------------------------- 5. manifesto -----------------------------
linhas = [f"Atlas das Chapadas do Brasil — versão {versao}",
          f"gerado em {datetime.datetime.now().isoformat(timespec='seconds')} por scripts/publicar_pages.py", ""]
total = 0
for raiz, _, fs in os.walk(DESTINO):
    for f in sorted(fs):
        p = os.path.join(raiz, f); rel = os.path.relpath(p, DESTINO)
        if rel == "MANIFESTO.txt" or rel.endswith(".md"):      # só o que é gerado entra no manifesto
            continue
        total += os.path.getsize(p)
        linhas.append(f"{hashlib.sha256(open(p, 'rb').read()).hexdigest()}  {rel}")
open(os.path.join(DESTINO, "MANIFESTO.txt"), "w", encoding="utf-8").write("\n".join(linhas) + "\n")
print(f"docs/ pronta: versão {versao}, {len(linhas) - 3} arquivos, {total / 1e6:.1f} MB"
      + ("" if REPO else " — REPO vazio: rodapé sem link para o repositório"))
