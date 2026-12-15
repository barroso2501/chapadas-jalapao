# Changelog

## v0.2.0 — 2026-12-15
- Novo `scripts/ridgeline_chapadas.py`: mapa de linhas de crista (perfis O–L) com topo em faixa amarela que esmaece junto às bordas graduais e face de escarpa em magenta.
- PDF vetorial gerado mas excluído do versionamento (.gitignore).

## v0.1.0 — 2026-12-14
- Pipeline inicial: topos planos elevados e borda escarpada/gradual (Topodata ZN, ~90 m), com análise de sensibilidade.
- Rugosidade no interior dos topos e perfis O–L.
- Verificação de artefato de cobertura com MapBiomas 1999/2000/2001/2023 (testes T1–T3).
- Notebook Colab para recortar o MapBiomas a partir da pasta compartilhada no Drive.
- Reprodução verificada em rodada limpa (CSVs idênticos).
