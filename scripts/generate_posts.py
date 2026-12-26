"""Gerador v2 de conteúdo anti-guru (12 semanas / 36 posts + 12 cards SVG 1080×1350).

Diferenciais vs. v1 genérica:
- Segunda: Duelo "Aporte vs. Taxa" (desmontando a obsessão por caçar +1% a.a.)
- Quarta: A mordida real do IR + Inflação (bruto nominal vs. líquido real)
- Sexta: Escada de Contas Pagas (internet, luz, mercado, aluguel)
- Gera automaticamente 12 cards visuais SVG (`fila_posts/cards/*.svg`) sem Pillow/Canva!

Execução:
    python3 scripts/generate_posts.py
"""

from __future__ import annotations

import csv
import html
import json
from datetime import date, timedelta
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from finance_math import (  # noqa: E402
    DEFAULT_BILLS,
    after_tax_real_simulation,
    compare_contribution_vs_rate,
    format_brl,
    format_pct,
    freedom_milestones,
)

OUT_DIR = ROOT / "fila_posts"
CARDS_DIR = OUT_DIR / "cards"
NOMINAL = 0.10
INFLATION = 0.045
TAX = 0.15
SWR = 0.04

SITE_PLACEHOLDER = "https://luizcalebelobo-design.github.io/rumo-aos-juros/"


def make_svg_card(eyebrow: str, headline: str, box1_label: str, box1_val: str, box1_color: str, box2_label: str, box2_val: str, box2_color: str, footer_line: str) -> str:
    """Gera card SVG 1080x1350 limpo (stdlib pura) pronto para virar PNG."""
    esc = html.escape
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1350" width="1080" height="1350">
  <rect width="1080" height="1350" fill="#0f172a"/>
  <rect width="1080" height="20" fill="#10b981"/>
  <text x="84" y="130" fill="#34d399" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" font-size="34" font-weight="700">{esc(eyebrow)}</text>
  <text x="84" y="255" fill="#f8fafc" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" font-size="58" font-weight="800">{esc(headline[:28])}</text>
  <text x="84" y="330" fill="#f8fafc" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" font-size="54" font-weight="800">{esc(headline[28:58])}</text>

  <rect x="84" y="450" width="912" height="210" rx="22" fill="#1e293b"/>
  <text x="128" y="518" fill="#94a3b8" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" font-size="30" font-weight="600">{esc(box1_label)}</text>
  <text x="128" y="608" fill="{box1_color}" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" font-size="68" font-weight="800">{esc(box1_val)}</text>

  <rect x="84" y="700" width="912" height="210" rx="22" fill="#1e293b"/>
  <text x="128" y="768" fill="#94a3b8" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" font-size="30" font-weight="600">{esc(box2_label)}</text>
  <text x="128" y="858" fill="{box2_color}" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" font-size="68" font-weight="800">{esc(box2_val)}</text>

  <text x="84" y="1065" fill="#cbd5e1" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" font-size="34">{esc(footer_line)}</text>
  <text x="84" y="1240" fill="#64748b" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" font-size="24">Simulação educacional hipotética. Não é recomendação de investimento.</text>
</svg>
"""


def build_scenarios() -> tuple[list[dict[str, str]], dict[str, str]]:
    posts: list[dict[str, str]] = []
    cards: dict[str, str] = {}

    start = date.today()
    days_to_monday = (7 - start.weekday()) % 7 or 7
    base_monday = start + timedelta(days=days_to_monday)

    monthly_amounts = [300, 400, 500, 600, 700, 800, 1000, 1200, 1500, 2000, 350, 450]
    horizons_duel = [10, 15, 20, 25]
    extras = [150, 200, 250, 300]

    for w in range(12):
        wk = w + 1
        mon = base_monday + timedelta(weeks=w)
        wed = mon + timedelta(days=2)
        fri = mon + timedelta(days=4)

        pmt = monthly_amounts[w]
        h_duel = horizons_duel[w % len(horizons_duel)]
        extra = extras[w % len(extras)]

        # 1) SEGUNDA — DUELO APORTE VS TAXA (anti-guru)
        duel = compare_contribution_vs_rate(0.0, pmt, NOMINAL, INFLATION, h_duel, extra_monthly=extra, extra_annual_rate=0.01, tax_rate=TAX)
        winner_text = (
            f"O aporte venceu por {format_brl(duel.difference)}."
            if duel.winner_at_horizon == "aporte"
            else f"A taxa só virou no ano {duel.crossover_year} (+{format_brl(duel.difference)})."
        )
        t1 = (
            f"Muita gente perde horas tentando achar um investimento que renda +1% a.a.\n\n"
            f"Fiz a conta real ({h_duel} anos, já descontando 15% de IR e 4,5% de inflação):\n"
            f"• {format_brl(pmt + extra)}/mês em 10% a.a.: {format_brl(duel.extra_contribution_net_real)}\n"
            f"• {format_brl(pmt)}/mês em 11% a.a.: {format_brl(duel.extra_rate_net_real)}\n\n"
            f"{winner_text}\n"
            f"Nos primeiros anos, sua energia rende mais aumentando renda/aporte do que caçando taxa milagrosa.\n"
            f"Faça o duelo com seus números: {SITE_PLACEHOLDER}"
        )
        pid1 = f"S{wk:02d}-P1"
        posts.append({
            "id": pid1, "semana": f"Semana {wk:02d}", "data_sugerida": mon.isoformat(),
            "canal": "X / Threads / LinkedIn", "formato": "Duelo Aporte vs Taxa",
            "titulo": f"+{format_brl(extra)}/mês vs +1% a.a. ({h_duel} anos)", "texto": t1,
        })
        if w < 4:
            cards[pid1] = make_svg_card(
                "DUELO REAL · PÓS-IR E INFLAÇÃO",
                f"+{format_brl(extra)}/mês vs +1% a.a.",
                f"OPÇÃO A ({h_duel} ANOS · +APORTE)", format_brl(duel.extra_contribution_net_real), "#34d399",
                f"OPÇÃO B ({h_duel} ANOS · +1% A.A.)", format_brl(duel.extra_rate_net_real), "#fbbf24",
                winner_text,
            )

        # 2) QUARTA — A MORDIDA DO IR + INFLAÇÃO (o que bancos escondem)
        sim_years = 20 if w % 2 == 0 else 25
        last = after_tax_real_simulation(0.0, pmt, NOMINAL, INFLATION, sim_years, TAX, SWR)[-1]
        t2 = (
            f"Cuidado com calculadora que só mostra juros brutos.\n\n"
            f"Aportando {format_brl(pmt)}/mês por {sim_years} anos (10% a.a. nominal hipotético):\n"
            f"• Número de vitrine (bruto nominal): {format_brl(last.gross_nominal)}\n"
            f"• Mordida do IR (15% sobre lucro nominal): -{format_brl(last.tax_nominal)}\n"
            f"• O que sobra em poder de compra de HOJE: {format_brl(last.net_real)}\n\n"
            f"Planeje sua aposentadoria em reais de hoje, não em número inflado.\n"
            f"Simulador grátis (líquido de IR + inflação): {SITE_PLACEHOLDER}"
        )
        pid2 = f"S{wk:02d}-P2"
        posts.append({
            "id": pid2, "semana": f"Semana {wk:02d}", "data_sugerida": wed.isoformat(),
            "canal": "Instagram / X / LinkedIn", "formato": "Bruto vs Líquido Real",
            "titulo": f"{format_brl(pmt)}/mês por {sim_years} anos: vitrine vs realidade", "texto": t2,
        })
        if w < 4:
            cards[pid2] = make_svg_card(
                "A CONTA QUE BANCOS ESCONDEM",
                f"{format_brl(pmt)}/mês por {sim_years} anos",
                "BRUTO NOMINAL (DE VITRINE)", format_brl(last.gross_nominal), "#fbbf24",
                "LÍQUIDO REAL (PÓS-IR + INFLAÇÃO)", format_brl(last.net_real), "#34d399",
                f"IR nominal est.: -{format_brl(last.tax_nominal)} (15% sobre lucro)",
            )

        # 3) SEXTA — ESCADA DE CONTAS PAGAS (concreto > abstrato)
        bill_name, bill_val = DEFAULT_BILLS[w % len(DEFAULT_BILLS)]
        ms = freedom_milestones(0.0, pmt, NOMINAL, INFLATION, TAX, SWR, bills=((bill_name, bill_val),))
        m_row = ms[0]
        eta = f"~{int(m_row.years_estimated)} anos" if m_row.years_estimated is not None else "mais de 60 anos"
        t3 = (
            f"Esquece 'juntar R$ 1 milhão' por um segundo.\n"
            f"Quanto patrimônio real você precisa para os juros pagarem só uma conta fixa: {bill_name} ({format_brl(bill_val)}/mês)?\n\n"
            f"• Regra de retirada 4% a.a.: {format_brl(m_row.target_wealth_real)} (em reais de hoje)\n"
            f"• Aportando {format_brl(pmt)}/mês líquidos de IR e inflação: {eta}\n\n"
            f"Aposentadoria fica real quando você conquista uma conta de cada vez.\n"
            f"Monte sua escada de contas grátis: {SITE_PLACEHOLDER}"
        )
        pid3 = f"S{wk:02d}-P3"
        posts.append({
            "id": pid3, "semana": f"Semana {wk:02d}", "data_sugerida": fri.isoformat(),
            "canal": "Instagram / Threads / Shorts (texto)", "formato": "Escada de Contas",
            "titulo": f"Quanto para os juros pagarem: {bill_name}", "texto": t3,
        })
        if w < 4:
            cards[pid3] = make_svg_card(
                "ESCADA DE LIBERDADE FINANCEIRA",
                f"Pagar {bill_name}",
                f"CONTA FIXA ({format_brl(bill_val)}/MÊS)", f"Alvo: {format_brl(m_row.target_wealth_real)}", "#34d399",
                f"NO RITMO DE {format_brl(pmt)}/MÊS", eta, "#f8fafc",
                "Uma conta fixa paga por vez > meta abstrata.",
            )

    return posts, cards


def render_dashboard(posts: list[dict[str, str]], card_ids: set[str]) -> str:
    items = []
    for p in posts:
        pid = html.escape(p["id"])
        card_link = (
            f'<a class="copy-button" href="cards/{pid}.svg" target="_blank" rel="noopener">Abrir card</a>'
            f'<button type="button" class="copy-button btn-png" data-svg="cards/{pid}.svg" data-name="{pid}.png">Baixar PNG</button>'
            if p["id"] in card_ids else ""
        )
        items.append(f"""
        <article class="post-card" data-post-id="{pid}">
          <div class="post-meta">
            <span class="badge">{pid}</span>
            <span class="meta-text">{html.escape(p['semana'])} · {html.escape(p['data_sugerida'])} · {html.escape(p['formato'])} · {html.escape(p['canal'])}</span>
            <label class="done-check">
              <input type="checkbox" class="post-done" data-id="{pid}">
              <span>Já postei</span>
            </label>
          </div>
          <h2>{html.escape(p['titulo'])}</h2>
          <pre id="txt-{pid}" class="post-text">{html.escape(p['texto'])}</pre>
          <div class="post-actions">
            <span class="copy">
              <button type="button" class="copy-button" command="--copy" commandfor="txt-{pid}" aria-label="Copiar texto do post {pid}">Copiar post</button>
              <span class="tip" role="status"></span>
            </span>
            {card_link}
          </div>
        </article>""")

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <title>Painel v2 — Fila Anti-Ban + Cards SVG/PNG</title>
  <style>
    :root {{
      color-scheme: light dark;
      --bg: light-dark(#f8fafc, #0b1120);
      --surface: light-dark(#ffffff, #111827);
      --alt: light-dark(#f1f5f9, #1e293b);
      --text: light-dark(#0f172a, #f1f5f9);
      --muted: light-dark(#475569, #94a3b8);
      --border: light-dark(#cbd5e1, #334155);
      --accent: light-dark(#047857, #34d399);
      --warn-bg: light-dark(#fef3c7, #3b2f0b);
      --warn-text: light-dark(#78350f, #fde68a);
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); line-height: 1.5; accent-color: var(--accent); }}
    .wrap {{ max-inline-size: 920px; margin-inline: auto; padding: 1.5rem 1rem 3rem; }}
    h1 {{ margin: 0 0 0.4rem; font-size: 1.5rem; }}
    .sub {{ margin: 0 0 1rem; color: var(--muted); }}
    .alert {{ padding: 0.75rem 1rem; border-radius: 8px; background: var(--warn-bg); color: var(--warn-text); font-size: 0.87rem; margin-block-end: 1rem; }}
    .stats {{ display: flex; gap: 1rem; flex-wrap: wrap; align-items: center; margin-block-end: 1.25rem; padding: 0.75rem 1rem; border: 1px solid var(--border); border-radius: 10px; background: var(--surface); font-size: 0.9rem; }}
    .post-card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 1rem; margin-block-end: 1rem; }}
    .post-card.is-done {{ opacity: 0.56; }}
    .post-meta {{ display: flex; align-items: center; flex-wrap: wrap; gap: 0.6rem; margin-block-end: 0.45rem; }}
    .badge {{ padding: 0.15rem 0.45rem; border-radius: 6px; background: var(--alt); font-weight: 700; font-size: 0.75rem; }}
    .meta-text {{ color: var(--muted); font-size: 0.8rem; flex: 1; }}
    .done-check {{ display: inline-flex; align-items: center; gap: 0.35rem; font-size: 0.82rem; font-weight: 600; cursor: pointer; }}
    h2 {{ margin: 0 0 0.5rem; font-size: 1rem; }}
    .post-text {{ margin: 0 0 0.7rem; padding: 0.75rem; border-radius: 8px; background: var(--alt); border: 1px solid var(--border); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.82rem; white-space: pre-wrap; }}
    .post-actions {{ display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; }}
    .copy {{ position: relative; display: inline-flex; align-items: center; gap: 0.5rem; }}
    .copy-button {{ min-block-size: 36px; padding: 0.35rem 0.85rem; border: 1px solid var(--border); border-radius: 8px; background: var(--surface); color: var(--text); font: inherit; font-size: 0.84rem; font-weight: 600; cursor: pointer; text-decoration: none; display: inline-flex; align-items: center; }}
    .tip {{ font-size: 0.8rem; color: var(--accent); font-weight: 600; opacity: 0; transition: opacity 0.15s; }}
    .copy-button[data-copied] + .tip, .copy-button[data-failed] + .tip {{ opacity: 1; }}
  </style>
</head>
<body>
  <main class="wrap">
    <h1>Painel v2 — Fila Anti-Ban (36 posts + 12 cards prontos)</h1>
    <p class="sub">Ângulos anti-guru (Aporte vs Taxa · Mordida do IR · Escada de Contas). Troque <code>{html.escape(SITE_PLACEHOLDER)}</code> pela URL final antes de postar.</p>
    <p class="alert"><strong>Anti-Ban:</strong> poste manualmente 1 peça por dia útil (Seg/Qua/Sex). Sem bots. Nas primeiras 4 semanas há cards SVG prontos em <code>fila_posts/cards/</code> (no navegador via HTTP/GitHub você também baixa PNG direto).</p>
    <div class="stats">
      <strong>Progresso: <span id="done-count">0</span> / {len(posts)} postados</strong>
      <button type="button" id="toggle-pending" class="copy-button">Mostrar só pendentes</button>
    </div>
    <section>{"".join(items)}</section>
  </main>
  <script>
    (() => {{
      const KEY = 'rumo_juros_posts_done_v2';
      let done = {{}};
      try {{ done = JSON.parse(localStorage.getItem(KEY) || '{{}}'); }} catch {{}}
      let onlyPending = false;
      const cards = Array.from(document.querySelectorAll('.post-card'));
      const doneCount = document.getElementById('done-count');
      const toggleBtn = document.getElementById('toggle-pending');
      function sync() {{
        let n = 0;
        cards.forEach((c) => {{
          const checked = Boolean(done[c.dataset.postId]);
          c.querySelector('.post-done').checked = checked;
          c.classList.toggle('is-done', checked);
          c.hidden = onlyPending && checked;
          if (checked) n++;
        }});
        doneCount.textContent = String(n);
      }}
      cards.forEach((c) => {{
        const box = c.querySelector('.post-done');
        box.addEventListener('change', () => {{
          done[box.dataset.id] = box.checked;
          try {{ localStorage.setItem(KEY, JSON.stringify(done)); }} catch {{}}
          sync();
        }});
      }});
      toggleBtn.addEventListener('click', () => {{
        onlyPending = !onlyPending;
        toggleBtn.textContent = onlyPending ? 'Mostrar todos' : 'Mostrar só pendentes';
        sync();
      }});

      document.querySelectorAll('.btn-png').forEach((btn) => {{
        btn.addEventListener('click', async () => {{
          try {{
            const res = await fetch(btn.dataset.svg);
            const svgText = await res.text();
            const blob = new Blob([svgText], {{ type: 'image/svg+xml;charset=utf-8' }});
            const url = URL.createObjectURL(blob);
            const img = new Image();
            img.onload = () => {{
              const canvas = document.createElement('canvas');
              canvas.width = 1080; canvas.height = 1350;
              canvas.getContext('2d').drawImage(img, 0, 0);
              URL.revokeObjectURL(url);
              const a = document.createElement('a');
              a.download = btn.dataset.name;
              a.href = canvas.toDataURL('image/png');
              a.click();
            }};
            img.src = url;
          }} catch {{
            alert('Para converter SVG em PNG aqui, abra o site via servidor local ou clique em "Abrir card" e exporte no Preview do Mac.');
          }}
        }});
      }});

      const timers = new WeakMap();
      let lastMsg = '';
      function legacyCopy(text) {{
        const f = Object.assign(document.createElement('textarea'), {{ value: text }});
        f.setAttribute('readonly', '');
        f.style.cssText = 'position:fixed;inset-block-start:0;opacity:0';
        document.body.append(f); f.select();
        try {{ return document.execCommand('copy'); }} finally {{ f.remove(); }}
      }}
      function report(btn, ok) {{
        const tip = btn.nextElementSibling;
        clearTimeout(timers.get(btn));
        btn.removeAttribute('data-copied'); btn.removeAttribute('data-failed');
        let msg = ok ? 'Copiado!' : 'Falha';
        if (msg === lastMsg) msg += '\\u00A0';
        lastMsg = msg;
        btn.setAttribute(ok ? 'data-copied' : 'data-failed', '');
        tip.textContent = msg;
        timers.set(btn, setTimeout(() => {{
          btn.removeAttribute('data-copied'); btn.removeAttribute('data-failed'); tip.textContent = '';
        }}, 1800));
      }}
      async function copy(btn, target) {{
        try {{
          if (navigator.clipboard && window.isSecureContext) await navigator.clipboard.writeText(target.innerText.trim());
          else if (!legacyCopy(target.innerText.trim())) throw new Error('fail');
          report(btn, true);
        }} catch {{ report(btn, false); }}
      }}
      if ('CommandEvent' in window) {{
        document.addEventListener('command', (e) => {{ if (e.command === '--copy') copy(e.source, e.target); }}, true);
      }} else {{
        document.addEventListener('click', (e) => {{
          const btn = e.target.closest('button[command="--copy"]');
          if (!btn) return;
          const target = document.getElementById(btn.getAttribute('commandfor'));
          if (target) copy(btn, target);
        }});
      }}
      sync();
    }})();
  </script>
</body>
</html>
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    posts, cards = build_scenarios()

    for pid, svg in cards.items():
        (CARDS_DIR / f"{pid}.svg").write_text(svg, encoding="utf-8")

    (OUT_DIR / "fila_semanal.json").write_text(json.dumps(posts, ensure_ascii=False, indent=2), encoding="utf-8")
    with (OUT_DIR / "fila_semanal.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "semana", "data_sugerida", "canal", "formato", "titulo", "texto"], delimiter=";")
        writer.writeheader()
        writer.writerows(posts)

    md = ["# Semana 01 (v2 — Anti-Guru)", "", "> Poste manualmente 1 peça por dia útil (Seg/Qua/Sex).", ""]
    for p in posts[:3]:
        md.extend([f"## {p['id']} · {p['data_sugerida']} · {p['formato']}", f"**{p['titulo']}**", "", "```text", p["texto"], "```", ""])
    (OUT_DIR / "semana_01.md").write_text("\n".join(md), encoding="utf-8")
    (OUT_DIR / "painel.html").write_text(render_dashboard(posts, set(cards.keys())), encoding="utf-8")
    print(f"Geradas {len(posts)} peças e {len(cards)} cards SVG em {OUT_DIR}")


if __name__ == "__main__":
    main()
