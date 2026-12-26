# Rumo aos Juros v2 — Custo R$ 0 · Mac Intel 1.6 GHz

Projeto de **ativo digital educacional** aprimorado após auditoria do Cético (Conclave v2):
- **Cálculo líquido de IR sobre ganho nominal + inflação real** (não apenas juros brutos de vitrine).
- **Duelo Aporte vs. Taxa** (`+R$ 200/mês` vs. `+1% a.a.`, com ano exato de virada).
- **Escada de Contas Pagas** (Internet, Luz, Mercado, Moradia, Custo de vida completo).
- **Gerador nativo de Card PNG 1080×1350** (zero Canva, roda local no navegador).
- **Fila anti-guru de 12 semanas (36 posts + 12 cards SVG prontos)** para postagem manual anti-ban.
- **Validação de demanda antes do checkout** (`CONFIG.waitlistUrl` para Google Forms grátis em `site/app.js`).

> **Aviso educacional:** simulação matemática aproximada (não modela come-cotas semestral, IOF, taxas de gestão, isenções específicas nem volatilidade). Não é recomendação de investimento (CVM).

## Estrutura

- `site/` — `index.html`, `style.css`, `app.js` (zero CDN, zero servidor, dark/light mode).
- `produto/Kit_Aportes_Independencia_BR.xlsx` — **5 abas** com fórmulas nativas (`1_Resumo_Metas`, `2_Simulacao_Anual`, `3_Controle_Aportes`, `4_Comparativo_Prazo`, `5_Contas_Pagas`).
- `fila_posts/` — `painel.html`, `cards/*.svg` (12 cards 1080×1350), `semana_01.md`, `fila_semanal.csv`, `fila_semanal.json`.
- `scripts/` — `finance_math.py`, `build_xlsx.py`, `generate_posts.py`.
- `tests/test_finance_math.py` — 10 testes unitários.
- `.github/workflows/` — deploy grátis no GitHub Pages e atualização semanal opcional da fila.

## Comandos

```bash
python3 -m unittest discover -s tests -v
uv run --with openpyxl python3 scripts/build_xlsx.py
python3 scripts/generate_posts.py
node --check site/app.js
```

Consulte [docs/REGRAS_ANTI_BAN.md](docs/REGRAS_ANTI_BAN.md) antes de postar.
