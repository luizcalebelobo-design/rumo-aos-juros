(() => {
  'use strict';

  /**
   * Configuração de validação / monetização (custo R$ 0 fixo).
   * 1) Antes de criar checkout: cole um link de Google Forms gratuito em `waitlistUrl`
   *    para medir se pessoas reais querem a planilha Excel antes de perder tempo com suporte.
   * 2) Quando houver demanda validada: cole o link da Kiwify/Hotmart/Cakto em `checkoutUrl`.
   */
  const CONFIG = {
    waitlistUrl: '',
    checkoutUrl: '',
    priceLabel: 'R$ 29,00 (pagamento único — sugestão editável)',
  };

  const DEFAULT_BILLS = [
    { id: 'bill-net', name: 'Internet + celular', value: 150 },
    { id: 'bill-util', name: 'Luz + água + gás', value: 350 },
    { id: 'bill-food', name: 'Mercado básico', value: 900 },
    { id: 'bill-rent', name: 'Moradia / aluguel', value: 1800 },
    { id: 'bill-life', name: 'Custo de vida completo', value: 3500 },
  ];

  const brl = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' });
  const pct = (v, d = 2) => `${(v * 100).toFixed(d).replace('.', ',')}%`;

  const realAnnualRate = (nominal, inflation) => (1 + nominal) / (1 + inflation) - 1;
  const annualToMonthly = (annual) => Math.pow(1 + annual, 1 / 12) - 1;

  function requiredMonthly(target, initial, rMonthly, months) {
    if (months <= 0) return Math.max(0, target - initial);
    if (Math.abs(rMonthly) < 1e-12) return Math.max(0, (target - initial) / months);
    const f = Math.pow(1 + rMonthly, months);
    const gap = target - initial * f;
    if (gap <= 0) return 0;
    return (gap * rMonthly) / (f - 1);
  }

  function simulateAfterTaxReal(initial, monthly, nominalAnnual, inflationAnnual, years, taxRate, swrAnnual) {
    const rNomM = annualToMonthly(nominalAnnual);
    let balanceNom = initial;
    let contributed = initial;
    const rows = [];
    for (let y = 1; y <= years; y++) {
      for (let m = 0; m < 12; m++) {
        balanceNom = balanceNom * (1 + rNomM) + monthly;
        contributed += monthly;
      }
      const nominalGain = Math.max(0, balanceNom - contributed);
      const taxNom = nominalGain * taxRate;
      const netNom = balanceNom - taxNom;
      const inflFactor = Math.pow(1 + inflationAnnual, y);
      const grossReal = balanceNom / inflFactor;
      const netReal = netNom / inflFactor;
      rows.push({
        year: y,
        contributed,
        grossNom: balanceNom,
        taxNom,
        netNom,
        grossReal,
        netReal,
        irDragReal: grossReal - netReal,
        monthlyIncomeReal: (netReal * swrAnnual) / 12,
      });
    }
    return rows;
  }

  function num(id, fallback = 0) {
    const el = document.getElementById(id);
    if (!el) return fallback;
    const parsed = Number.parseFloat(el.value);
    return Number.isFinite(parsed) ? Math.max(0, parsed) : fallback;
  }

  function renderMultiChart(container, labels, series) {
    const w = 680;
    const h = 235;
    const padL = 78;
    const padR = 16;
    const padT = 18;
    const padB = 30;
    const plotW = w - padL - padR;
    const plotH = h - padT - padB;

    const allVals = series.flatMap((s) => s.values);
    const maxVal = Math.max(1, ...allVals);
    const n = labels.length;
    const x = (i) => padL + (n <= 1 ? plotW : (i / (n - 1)) * plotW);
    const y = (v) => padT + plotH - (v / maxVal) * plotH;

    let gridSvg = '';
    for (let s = 0; s <= 4; s++) {
      const val = (maxVal * s) / 4;
      const py = y(val).toFixed(1);
      gridSvg += `<line x1="${padL}" y1="${py}" x2="${w - padR}" y2="${py}" stroke="var(--border)" stroke-dasharray="3 3" />`;
      const compact = val >= 1_000_000
        ? `R$ ${(val / 1_000_000).toFixed(1).replace('.', ',')}M`
        : val >= 1_000
          ? `R$ ${Math.round(val / 1_000)}k`
          : `R$ ${Math.round(val)}`;
      gridSvg += `<text x="${padL - 8}" y="${Number(py) + 4}" text-anchor="end" fill="var(--text-muted)" font-size="11">${compact}</text>`;
    }

    const stepX = Math.max(1, Math.ceil(n / 6));
    let xLabels = '';
    labels.forEach((lbl, i) => {
      if (i === 0 || i === n - 1 || (i + 1) % stepX === 0) {
        xLabels += `<text x="${x(i).toFixed(1)}" y="${h - 8}" text-anchor="middle" fill="var(--text-muted)" font-size="11">Ano ${lbl}</text>`;
      }
    });

    const paths = series.map((s) => {
      const d = s.values.map((v, i) => `${i === 0 ? 'M' : 'L'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(' ');
      const area = s.fill
        ? `<path d="${d} L${x(n - 1).toFixed(1)},${(padT + plotH).toFixed(1)} L${x(0).toFixed(1)},${(padT + plotH).toFixed(1)} Z" fill="${s.color}" opacity="0.14" />`
        : '';
      return `${area}<path d="${d}" fill="none" stroke="${s.color}" stroke-width="${s.width || 2.5}" stroke-linejoin="round" />`;
    }).join('');

    container.innerHTML = `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" aria-hidden="true">${gridSvg}${paths}${xLabels}</svg>`;
  }

  let lastState = { rows: [], initial: 1000, monthly: 500, nominal: 0.1, inflation: 0.045, years: 25, taxRate: 0.15, swr: 0.04 };

  function updateAllFromSimulador() {
    const initial = num('sim-initial', 0);
    const monthly = num('sim-monthly', 0);
    const nominal = num('sim-nominal', 10) / 100;
    const inflation = num('sim-inflation', 4.5) / 100;
    const taxRate = Math.min(0.35, num('sim-tax', 15) / 100);
    const years = Math.max(1, Math.min(40, Math.round(num('sim-years', 25))));
    const swr = Math.max(0.005, num('sim-swr', 4) / 100);

    document.getElementById('sim-years-out').textContent = String(years);

    const rows = simulateAfterTaxReal(initial, monthly, nominal, inflation, years, taxRate, swr);
    const last = rows[rows.length - 1];
    const rReal = realAnnualRate(nominal, inflation);

    lastState = { rows, initial, monthly, nominal, inflation, years, taxRate, swr };

    document.getElementById('kpi-net-real').textContent = brl.format(last.netReal);
    document.getElementById('kpi-income-real').textContent = `Renda mensal: ${brl.format(last.monthlyIncomeReal)} (${pct(swr, 1)} a.a.)`;
    document.getElementById('kpi-gross-nom').textContent = brl.format(last.grossNom);
    document.getElementById('kpi-ir-paid').textContent = `IR nominal est.: ${brl.format(last.taxNom)}`;
    document.getElementById('kpi-gross-real').textContent = brl.format(last.grossReal);
    document.getElementById('kpi-real-rate').textContent = `Taxa real bruta: ${pct(rReal)} a.a.`;
    document.getElementById('kpi-contributed').textContent = brl.format(last.contributed);
    document.getElementById('kpi-ir-drag').textContent = `Mordida do IR (em hoje): ${brl.format(last.irDragReal)}`;

    renderMultiChart(
      document.getElementById('chart-container'),
      rows.map((r) => r.year),
      [
        { color: 'var(--gross)', values: rows.map((r) => r.grossReal), width: 2 },
        { color: 'var(--accent)', values: rows.map((r) => r.netReal), width: 3, fill: true },
        { color: 'var(--secondary)', values: rows.map((r) => r.contributed), width: 2 },
      ],
    );

    document.getElementById('sim-table-body').innerHTML = rows.map((r) => `
      <tr>
        <th scope="row">Ano ${r.year}</th>
        <td>${brl.format(r.contributed)}</td>
        <td>${brl.format(r.grossNom)}</td>
        <td>${brl.format(r.taxNom)}</td>
        <td>${brl.format(r.netReal)}</td>
        <td>${brl.format(r.monthlyIncomeReal)}</td>
      </tr>
    `).join('');

    updateDuel();
    updateMilestones();
  }

  function updateDuel() {
    const { initial, monthly, nominal, inflation, years, taxRate, swr } = lastState;
    const extraPmt = num('duel-extra-pmt', 200);
    const extraRate = num('duel-extra-rate', 1.0) / 100;

    const contribRows = simulateAfterTaxReal(initial, monthly + extraPmt, nominal, inflation, years, taxRate, swr);
    const rateRows = simulateAfterTaxReal(initial, monthly, nominal + extraRate, inflation, years, taxRate, swr);

    let crossover = null;
    for (let i = 0; i < contribRows.length; i++) {
      if (rateRows[i].netReal > contribRows[i].netReal) {
        crossover = contribRows[i].year;
        break;
      }
    }

    const cFinal = contribRows[contribRows.length - 1].netReal;
    const rFinal = rateRows[rateRows.length - 1].netReal;
    const diff = Math.abs(cFinal - rFinal);

    document.getElementById('duel-kpi-contrib').textContent = brl.format(cFinal);
    document.getElementById('duel-kpi-contrib-sub').textContent = `${brl.format(monthly + extraPmt)}/mês em ${pct(nominal, 1)} a.a.`;
    document.getElementById('duel-kpi-rate').textContent = brl.format(rFinal);
    document.getElementById('duel-kpi-rate-sub').textContent = `${brl.format(monthly)}/mês em ${pct(nominal + extraRate, 1)} a.a.`;

    const box = document.getElementById('duel-verdict');
    if (cFinal >= rFinal) {
      box.innerHTML = `<strong>Em ${years} anos, aumentar o aporte vence por ${brl.format(diff)}.</strong><br>Focar em ganhar/aportar +${brl.format(extraPmt)}/mês superou caçar +${pct(extraRate, 1)} a.a. de rentabilidade${crossover ? '' : ' durante todo o prazo analisado'}.`;
    } else {
      box.innerHTML = `<strong>Em ${years} anos, +${pct(extraRate, 1)} a.a. vence por ${brl.format(diff)}.</strong><br>Mas repare: o aporte extra dominou até o <strong>ano ${crossover - 1}</strong>; a taxa só virou no <strong>ano ${crossover}</strong>.`;
    }

    renderMultiChart(
      document.getElementById('duel-chart-container'),
      contribRows.map((r) => r.year),
      [
        { color: 'var(--accent)', values: contribRows.map((r) => r.netReal), width: 3, fill: true },
        { color: 'var(--gross)', values: rateRows.map((r) => r.netReal), width: 2.5 },
      ],
    );
  }

  function initBillsInputs() {
    const wrap = document.getElementById('bills-inputs');
    wrap.innerHTML = DEFAULT_BILLS.map((b) => `
      <div class="field">
        <label for="${b.id}">${b.name} (R$/mês)</label>
        <input id="${b.id}" type="number" min="10" step="50" value="${b.value}" inputmode="decimal">
      </div>
    `).join('');
    wrap.addEventListener('input', updateMilestones);
  }

  function updateMilestones() {
    const { initial, monthly, nominal, inflation, taxRate, swr, rows } = lastState;
    const currentNet = rows.length ? rows[rows.length - 1].netReal : initial;
    const horizonYears = rows.length ? rows[rows.length - 1].year : 25;
    const longSeries = simulateAfterTaxReal(initial, monthly, nominal, inflation, 60, taxRate, swr);

    const list = document.getElementById('milestones-list');
    list.innerHTML = DEFAULT_BILLS.map((b) => {
      const bill = num(b.id, b.value);
      const target = (bill * 12) / swr;
      const hit = initial >= target ? 0 : longSeries.find((r) => r.netReal >= target)?.year ?? null;
      const progress = target > 0 ? Math.min(100, (currentNet / target) * 100) : 100;
      const etaLabel = hit === 0
        ? 'Já atingido hoje'
        : hit !== null
          ? `Atinge em ~${hit} anos`
          : 'Mais de 60 anos neste ritmo';
      return `
        <div class="milestone-row">
          <div class="milestone-top">
            <span class="milestone-name">${b.name} (${brl.format(bill)}/mês)</span>
            <span class="milestone-eta">${etaLabel}</span>
          </div>
          <div class="milestone-meta">
            Alvo líquido real: ${brl.format(target)} · No ano ${horizonYears} você cobre <strong>${progress.toFixed(0)}%</strong> desta conta
          </div>
          <div class="milestone-bar" aria-hidden="true">
            <div class="milestone-fill" style="width:${progress.toFixed(1)}%"></div>
          </div>
        </div>
      `;
    }).join('');
  }

  function updateMeta() {
    const income = num('meta-income', 3000);
    const initial = num('meta-initial', 0);
    const years = Math.max(1, Math.min(50, Math.round(num('meta-years', 25))));
    const swr = Math.max(0.005, num('meta-swr', 4) / 100);
    const nominal = num('meta-nominal', 10) / 100;
    const inflation = num('meta-inflation', 4.5) / 100;
    const expense = num('res-expense', 2500);
    const resMonths = Math.max(1, Math.round(num('res-months', 6)));

    const rRealAnnual = realAnnualRate(nominal, inflation);
    const rRealMonthly = annualToMonthly(rRealAnnual);
    const target = (income * 12) / swr;
    const pmt = requiredMonthly(target, initial, rRealMonthly, years * 12);
    const totalContrib = initial + pmt * years * 12;
    const interest = Math.max(0, target - totalContrib);
    const reserve = expense * resMonths;

    document.getElementById('meta-kpi-target').textContent = brl.format(target);
    document.getElementById('meta-kpi-pmt').textContent = brl.format(pmt);
    document.getElementById('meta-kpi-rate').textContent = `Taxa real: ${pct(rRealAnnual)} a.a.`;
    document.getElementById('res-kpi-target').textContent = brl.format(reserve);
    document.getElementById('meta-kpi-ratio').textContent = target > 0 ? `${pct(interest / target, 1)} juros` : '—';

    document.getElementById('meta-summary').textContent = [
      `Meta de renda passiva: ${brl.format(income)}/mês (valores de hoje)`,
      `Patrimônio-alvo (${pct(swr, 1)} a.a.): ${brl.format(target)}`,
      `Reserva de emergência (${resMonths}m): ${brl.format(reserve)}`,
      `Aporte mensal est. (${years} anos, taxa real bruta ${pct(rRealAnnual)} a.a.): ${brl.format(pmt)}`,
      `Aviso: simulação educacional; não considera IR na meta inversa nem recomenda ativos.`,
    ].join('\n');
  }

  // ---- Exportar CSV grátis (amostra real) ----
  function exportCsv() {
    const header = 'Ano;Aportado_BRL;Bruto_Nominal_BRL;IR_Nominal_BRL;Liquido_Real_BRL;Renda_Mensal_Real_BRL';
    const lines = lastState.rows.map((r) => [
      r.year,
      r.contributed.toFixed(2).replace('.', ','),
      r.grossNom.toFixed(2).replace('.', ','),
      r.taxNom.toFixed(2).replace('.', ','),
      r.netReal.toFixed(2).replace('.', ','),
      r.monthlyIncomeReal.toFixed(2).replace('.', ','),
    ].join(';'));
    const blob = new Blob([`\uFEFF${header}\n${lines.join('\n')}`], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'simulacao_liquida_real_rumo_aos_juros.csv';
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  // ---- Gerar Card PNG 1080×1350 no próprio navegador (zero Canva) ----
  function exportPngCard() {
    const { rows, monthly, nominal, inflation, years, taxRate } = lastState;
    const last = rows[rows.length - 1];
    const canvas = document.createElement('canvas');
    canvas.width = 1080;
    canvas.height = 1350;
    const ctx = canvas.getContext('2d');

    ctx.fillStyle = '#0f172a';
    ctx.fillRect(0, 0, 1080, 1350);

    // Barra superior
    ctx.fillStyle = '#10b981';
    ctx.fillRect(0, 0, 1080, 18);

    ctx.fillStyle = '#34d399';
    ctx.font = 'bold 34px -apple-system, BlinkMacSystemFont, sans-serif';
    ctx.fillText('RUMO AOS JUROS · A CONTA REAL', 84, 130);

    ctx.fillStyle = '#f8fafc';
    ctx.font = 'bold 64px -apple-system, BlinkMacSystemFont, sans-serif';
    ctx.fillText(`${brl.format(monthly)}/mês`, 84, 245);
    ctx.font = 'bold 52px -apple-system, BlinkMacSystemFont, sans-serif';
    ctx.fillText(`por ${years} anos`, 84, 315);

    ctx.fillStyle = '#94a3b8';
    ctx.font = '32px -apple-system, BlinkMacSystemFont, sans-serif';
    ctx.fillText(`Taxa nominal ${pct(nominal, 1)} | Inflação ${pct(inflation, 1)} | IR ${pct(taxRate, 0)}`, 84, 385);

    const drawBox = (y, label, val, color, sub) => {
      ctx.fillStyle = '#1e293b';
      ctx.fillRect(84, y, 912, 165);
      ctx.fillStyle = '#94a3b8';
      ctx.font = '600 28px -apple-system, BlinkMacSystemFont, sans-serif';
      ctx.fillText(label, 124, y + 54);
      ctx.fillStyle = color;
      ctx.font = 'bold 56px -apple-system, BlinkMacSystemFont, sans-serif';
      ctx.fillText(val, 124, y + 120);
      if (sub) {
        ctx.fillStyle = '#cbd5e1';
        ctx.font = '24px -apple-system, BlinkMacSystemFont, sans-serif';
        ctx.fillText(sub, 620, y + 114);
      }
    };

    drawBox(460, 'BRUTO NOMINAL (O QUE BANCOS MOSTRAM)', brl.format(last.grossNom), '#fbbf24', '');
    drawBox(660, 'LÍQUIDO REAL (DESCONTADO IR + INFLAÇÃO)', brl.format(last.netReal), '#34d399', '');
    drawBox(860, 'RENDA MENSAL ESTIMADA (HOJE, 4% A.A.)', brl.format(last.monthlyIncomeReal), '#f8fafc', '');

    ctx.fillStyle = '#cbd5e1';
    ctx.font = '30px -apple-system, BlinkMacSystemFont, sans-serif';
    ctx.fillText(`Total saído do bolso: ${brl.format(last.contributed)}`, 84, 1110);
    ctx.fillText(`Imposto nominal estimado: ${brl.format(last.taxNom)}`, 84, 1160);

    ctx.fillStyle = '#64748b';
    ctx.font = '24px -apple-system, BlinkMacSystemFont, sans-serif';
    ctx.fillText('Simulação educacional hipotética. Não é recomendação de investimento.', 84, 1265);

    const link = document.createElement('a');
    link.download = `rumo-aos-juros-${Math.round(monthly)}-${years}a.png`;
    link.href = canvas.toDataURL('image/png');
    link.click();
  }

  // ---- Tabs acessíveis ----
  function initTabs() {
    const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
    const panels = Array.from(document.querySelectorAll('[role="tabpanel"]'));
    function activate(tab, moveFocus = false) {
      tabs.forEach((t, i) => {
        const selected = t === tab;
        t.setAttribute('aria-selected', String(selected));
        t.setAttribute('tabindex', selected ? '0' : '-1');
        panels[i].hidden = !selected;
      });
      if (moveFocus) tab.focus();
    }
    tabs.forEach((tab, idx) => {
      tab.addEventListener('click', () => activate(tab));
      tab.addEventListener('keydown', (e) => {
        let next = -1;
        if (e.key === 'ArrowRight') next = (idx + 1) % tabs.length;
        if (e.key === 'ArrowLeft') next = (idx - 1 + tabs.length) % tabs.length;
        if (e.key === 'Home') next = 0;
        if (e.key === 'End') next = tabs.length - 1;
        if (next >= 0) {
          e.preventDefault();
          activate(tabs[next], true);
        }
      });
    });
  }

  // ---- Copy button (Invoker Commands + fallback) ----
  let lastMessage = '';
  const timers = new WeakMap();
  function legacyCopy(text) {
    const prev = document.activeElement;
    const field = Object.assign(document.createElement('textarea'), { value: text });
    field.setAttribute('readonly', '');
    field.style.cssText = 'position:fixed;inset-block-start:0;opacity:0';
    document.body.append(field);
    field.select();
    try { return document.execCommand('copy'); } finally {
      field.remove();
      prev?.focus({ preventScroll: true });
    }
  }
  function reportCopy(button, ok) {
    const tip = button.nextElementSibling;
    clearTimeout(timers.get(button));
    button.removeAttribute('data-copied');
    button.removeAttribute('data-failed');
    let msg = ok ? 'Copiado!' : 'Falha ao copiar';
    if (msg === lastMessage) msg += '\u00A0';
    lastMessage = msg;
    tip.textContent = '';
    void button.offsetWidth;
    button.setAttribute(ok ? 'data-copied' : 'data-failed', '');
    requestAnimationFrame(() => { tip.textContent = msg; });
    timers.set(button, setTimeout(() => {
      button.removeAttribute('data-copied');
      button.removeAttribute('data-failed');
      tip.textContent = '';
    }, 2000));
  }
  async function doCopy(button, target) {
    const text = target.matches('input, textarea') ? target.value : target.innerText.trim();
    if (!text) return;
    try {
      if (navigator.clipboard && window.isSecureContext) await navigator.clipboard.writeText(text);
      else if (!legacyCopy(text)) throw new Error('Copy failed');
      reportCopy(button, true);
    } catch { reportCopy(button, false); }
  }
  if ('CommandEvent' in window) {
    document.addEventListener('command', (e) => {
      if (e.command === '--copy') doCopy(e.source, e.target);
    }, true);
  } else {
    document.addEventListener('click', (e) => {
      const btn = e.target.closest('button[command="--copy"]');
      if (!btn || e.defaultPrevented) return;
      const target = document.getElementById(btn.getAttribute('commandfor'));
      if (target) doCopy(btn, target);
    });
  }

  // ---- Tema ----
  function initThemeToggle() {
    const meta = document.querySelector('meta[name="color-scheme"]');
    const btn = document.getElementById('theme-toggle');
    const mq = window.matchMedia('(prefers-color-scheme: dark)');
    btn.addEventListener('click', () => {
      const sys = mq.matches ? 'dark' : 'light';
      const current = meta.content === 'dark' || meta.content === 'light' ? meta.content : sys;
      const next = current === 'dark' ? 'light' : 'dark';
      try {
        if (next === sys) {
          localStorage.removeItem('color-scheme');
          meta.content = 'light dark';
        } else {
          localStorage.setItem('color-scheme', next);
          meta.content = next;
        }
      } catch { meta.content = next; }
    });
    window.addEventListener('storage', (e) => {
      if (e.key === 'color-scheme') {
        meta.content = (e.newValue === 'light' || e.newValue === 'dark') ? e.newValue : 'light dark';
      }
    });
  }

  // ---- CTA honesto (lista de espera primeiro, checkout depois) ----
  function initProductCta() {
    const cta = document.getElementById('kit-cta');
    const meta = document.getElementById('kit-meta');
    if (CONFIG.checkoutUrl) {
      cta.href = CONFIG.checkoutUrl;
      cta.target = '_blank';
      cta.rel = 'noopener noreferrer';
      cta.textContent = 'Comprar Kit Excel';
      meta.textContent = CONFIG.priceLabel;
    } else if (CONFIG.waitlistUrl) {
      cta.href = CONFIG.waitlistUrl;
      cta.target = '_blank';
      cta.rel = 'noopener noreferrer';
      cta.textContent = 'Quero testar o Kit (.xlsx)';
      meta.textContent = 'Validação de demanda: zero cobrança antes de confirmar interesse.';
    } else {
      cta.addEventListener('click', (e) => {
        e.preventDefault();
        alert('Dica do Conclave: antes de abrir checkout, crie um Google Forms grátis ("Você pagaria R$ 29 nesta planilha?") e cole em CONFIG.waitlistUrl dentro de site/app.js.');
      });
    }
  }

  // ---- Boot ----
  document.getElementById('form-simulador').addEventListener('input', updateAllFromSimulador);
  document.getElementById('form-duelo').addEventListener('input', updateDuel);
  document.getElementById('form-meta').addEventListener('input', updateMeta);
  document.getElementById('btn-export-csv').addEventListener('click', exportCsv);
  document.getElementById('btn-card-sim').addEventListener('click', exportPngCard);

  initBillsInputs();
  initTabs();
  initThemeToggle();
  initProductCta();
  updateAllFromSimulador();
  updateMeta();
})();
