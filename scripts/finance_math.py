"""Motor matemático financeiro v2 (stdlib pura) para simulações educacionais em BRL.

Novidades v2 (para corrigir simplificações de calculadoras genéricas):
- Simulação líquida de Imposto de Renda sobre o GANHO NOMINAL (ex.: 15% longo prazo)
  e posterior deflação pela inflação acumulada para poder de compra de hoje.
- Duelo matemático "Aumentar aporte (+R$/mês)" vs. "Aumentar taxa (+% a.a.)" com
  detecção do ano de virada (crossover).
- Escada de contas fixas pagas (marcos concretos em vez de patrimônio abstrato).

Aviso: módulo estritamente educacional/matemático; não modela come-cotas semestral,
IOF, taxa de custódia/administração, isenções específicas (LCI/LCA/dividendos) nem
volatilidade. Não constitui recomendação de investimento (CVM).
"""

from __future__ import annotations

from dataclasses import dataclass
import math


def annual_to_monthly_rate(annual_rate: float) -> float:
    """Converte taxa anual efetiva (ex.: 0.10 = 10% a.a.) em mensal equivalente."""
    if annual_rate <= -1.0:
        raise ValueError("Taxa anual deve ser maior que -100%.")
    return (1.0 + annual_rate) ** (1.0 / 12.0) - 1.0


def real_annual_rate(nominal_annual: float, inflation_annual: float) -> float:
    """Calcula taxa real anual via equação de Fisher (bruta, antes de IR)."""
    if nominal_annual <= -1.0 or inflation_annual <= -1.0:
        raise ValueError("Taxas devem ser maiores que -100%.")
    return (1.0 + nominal_annual) / (1.0 + inflation_annual) - 1.0


def target_wealth_for_income(monthly_income: float, safe_withdrawal_annual: float) -> float:
    """Patrimônio necessário para sustentar renda mensal dada a taxa de retirada anual."""
    if monthly_income < 0:
        raise ValueError("Renda mensal desejada não pode ser negativa.")
    if safe_withdrawal_annual <= 0:
        raise ValueError("Taxa de retirada anual deve ser maior que zero.")
    return (monthly_income * 12.0) / safe_withdrawal_annual


def future_value(
    initial: float,
    monthly_contribution: float,
    monthly_rate: float,
    months: int,
) -> float:
    """Valor futuro com aportes mensais ao final de cada mês."""
    if months < 0:
        raise ValueError("Meses não pode ser negativo.")
    if monthly_rate == 0.0:
        return initial + monthly_contribution * months
    factor = (1.0 + monthly_rate) ** months
    return initial * factor + monthly_contribution * ((factor - 1.0) / monthly_rate)


def required_monthly_contribution(
    target: float,
    initial: float,
    monthly_rate: float,
    months: int,
) -> float:
    """Aporte mensal necessário para atingir target a partir de initial em N meses."""
    if months <= 0:
        raise ValueError("Meses deve ser maior que zero.")
    if monthly_rate == 0.0:
        return max(0.0, (target - initial) / months)
    factor = (1.0 + monthly_rate) ** months
    gap = target - initial * factor
    if gap <= 0.0:
        return 0.0
    return gap * monthly_rate / (factor - 1.0)


def months_to_target(
    initial: float,
    monthly_contribution: float,
    monthly_rate: float,
    target: float,
    max_months: int = 1200,
) -> int | None:
    """Estima quantos meses até atingir o patrimônio-alvo (ou None se > max_months)."""
    if initial >= target:
        return 0
    if monthly_contribution <= 0 and monthly_rate <= 0:
        return None
    balance = initial
    for month in range(1, max_months + 1):
        balance = balance * (1.0 + monthly_rate) + monthly_contribution
        if balance >= target:
            return month
    return None


@dataclass(frozen=True)
class YearlyRow:
    year: int
    total_contributed: float
    real_balance: float
    real_interest: float
    estimated_monthly_income: float


def simulate_yearly(
    initial: float,
    monthly_contribution: float,
    nominal_annual: float,
    inflation_annual: float,
    years: int,
    safe_withdrawal_annual: float = 0.04,
) -> list[YearlyRow]:
    """Gera série anual bruta em poder de compra de hoje (antes de IR)."""
    if years <= 0:
        raise ValueError("Prazo em anos deve ser maior que zero.")
    if safe_withdrawal_annual <= 0:
        raise ValueError("Taxa de retirada anual deve ser maior que zero.")

    r_real_annual = real_annual_rate(nominal_annual, inflation_annual)
    r_real_monthly = annual_to_monthly_rate(r_real_annual)
    rows: list[YearlyRow] = []

    balance = initial
    contributed = initial
    for year in range(1, years + 1):
        for _ in range(12):
            balance = balance * (1.0 + r_real_monthly) + monthly_contribution
            contributed += monthly_contribution
        real_interest = balance - contributed
        monthly_income = (balance * safe_withdrawal_annual) / 12.0
        rows.append(
            YearlyRow(
                year=year,
                total_contributed=round(contributed, 2),
                real_balance=round(balance, 2),
                real_interest=round(real_interest, 2),
                estimated_monthly_income=round(monthly_income, 2),
            )
        )
    return rows


@dataclass(frozen=True)
class NetYearlyRow:
    year: int
    total_contributed: float
    gross_nominal: float
    tax_nominal: float
    net_nominal: float
    gross_real: float
    net_real: float
    tax_and_inflation_drag_nominal: float
    net_monthly_income_real: float


def after_tax_real_simulation(
    initial: float,
    monthly_contribution: float,
    nominal_annual: float,
    inflation_annual: float,
    years: int,
    tax_rate: float = 0.15,
    safe_withdrawal_annual: float = 0.04,
) -> list[NetYearlyRow]:
    """Simula patrimônio líquido de IR sobre o ganho nominal, deflacionado pela inflação.

    Premissa simplificada: resgate único hipotético ao final de cada ano com alíquota
    `tax_rate` (ex.: 0,15 para prazo > 720 dias na tabela regressiva brasileira) incidindo
    sobre o lucro nominal (saldo nominal - total aportado). Em seguida divide pelo fator
    de inflação acumulada `(1 + inflacao)^anos` para expressar em reais de hoje.
    """
    if years <= 0:
        raise ValueError("Prazo em anos deve ser maior que zero.")
    if not (0.0 <= tax_rate < 1.0):
        raise ValueError("Alíquota de IR deve estar entre 0 e 1.")
    if safe_withdrawal_annual <= 0:
        raise ValueError("Taxa de retirada anual deve ser maior que zero.")

    r_nom_m = annual_to_monthly_rate(nominal_annual)
    balance_nom = initial
    contributed = initial
    rows: list[NetYearlyRow] = []

    for year in range(1, years + 1):
        for _ in range(12):
            balance_nom = balance_nom * (1.0 + r_nom_m) + monthly_contribution
            contributed += monthly_contribution
        nominal_gain = max(0.0, balance_nom - contributed)
        tax_nom = nominal_gain * tax_rate
        net_nom = balance_nom - tax_nom
        infl_factor = (1.0 + inflation_annual) ** year
        gross_real = balance_nom / infl_factor
        net_real = net_nom / infl_factor
        # Quanto foi perdido em poder de compra (diferença entre bruto nominal e líquido real)
        drag = balance_nom - net_real
        net_income_real = (net_real * safe_withdrawal_annual) / 12.0
        rows.append(
            NetYearlyRow(
                year=year,
                total_contributed=round(contributed, 2),
                gross_nominal=round(balance_nom, 2),
                tax_nominal=round(tax_nom, 2),
                net_nominal=round(net_nom, 2),
                gross_real=round(gross_real, 2),
                net_real=round(net_real, 2),
                tax_and_inflation_drag_nominal=round(drag, 2),
                net_monthly_income_real=round(net_income_real, 2),
            )
        )
    return rows


@dataclass(frozen=True)
class DuelResult:
    years: int
    base_net_real: float
    extra_contribution_net_real: float
    extra_rate_net_real: float
    winner_at_horizon: str
    difference: float
    crossover_year: int | None


def compare_contribution_vs_rate(
    initial: float,
    monthly_contribution: float,
    nominal_annual: float,
    inflation_annual: float,
    years: int,
    extra_monthly: float = 200.0,
    extra_annual_rate: float = 0.01,
    tax_rate: float = 0.15,
) -> DuelResult:
    """Compara aportar +extra_monthly/mês vs. obter +extra_annual_rate a.a. (líquido real)."""
    base_rows = after_tax_real_simulation(
        initial, monthly_contribution, nominal_annual, inflation_annual, years, tax_rate
    )
    contrib_rows = after_tax_real_simulation(
        initial, monthly_contribution + extra_monthly, nominal_annual, inflation_annual, years, tax_rate
    )
    rate_rows = after_tax_real_simulation(
        initial, monthly_contribution, nominal_annual + extra_annual_rate, inflation_annual, years, tax_rate
    )

    crossover: int | None = None
    for c_row, r_row in zip(contrib_rows, rate_rows):
        if r_row.net_real > c_row.net_real:
            crossover = c_row.year
            break

    c_final = contrib_rows[-1].net_real
    r_final = rate_rows[-1].net_real
    winner = "aporte" if c_final >= r_final else "taxa"
    return DuelResult(
        years=years,
        base_net_real=base_rows[-1].net_real,
        extra_contribution_net_real=c_final,
        extra_rate_net_real=r_final,
        winner_at_horizon=winner,
        difference=round(abs(c_final - r_final), 2),
        crossover_year=crossover,
    )


@dataclass(frozen=True)
class MilestoneRow:
    name: str
    monthly_bill: float
    target_wealth_real: float
    years_estimated: float | None


DEFAULT_BILLS: tuple[tuple[str, float], ...] = (
    ("Internet + celular", 150.0),
    ("Luz + água + gás", 350.0),
    ("Mercado básico", 900.0),
    ("Moradia / aluguel", 1800.0),
    ("Custo de vida completo", 3500.0),
)


def freedom_milestones(
    initial: float,
    monthly_contribution: float,
    nominal_annual: float,
    inflation_annual: float,
    tax_rate: float = 0.15,
    safe_withdrawal_annual: float = 0.04,
    bills: tuple[tuple[str, float], ...] = DEFAULT_BILLS,
    max_years: int = 60,
) -> list[MilestoneRow]:
    """Calcula patrimônio-alvo e anos estimados (líquido real) para pagar cada conta fixa."""
    series = after_tax_real_simulation(
        initial, monthly_contribution, nominal_annual, inflation_annual, max_years, tax_rate, safe_withdrawal_annual
    )
    results: list[MilestoneRow] = []
    for name, bill in bills:
        target = target_wealth_for_income(bill, safe_withdrawal_annual)
        if initial >= target:
            years_est: float | None = 0.0
        else:
            hit = next((row.year for row in series if row.net_real >= target), None)
            years_est = float(hit) if hit is not None else None
        results.append(
            MilestoneRow(
                name=name,
                monthly_bill=bill,
                target_wealth_real=round(target, 2),
                years_estimated=years_est,
            )
        )
    return results


def format_brl(value: float) -> str:
    """Formata número em Real brasileiro (ex.: R$ 1.234,56) sem depender de locale do SO."""
    sign = "-" if value < 0 else ""
    abs_val = abs(value)
    formatted = f"{abs_val:,.2f}"
    formatted = formatted.replace(",", "_").replace(".", ",").replace("_", ".")
    return f"{sign}R$ {formatted}"


def format_pct(rate: float, decimals: int = 2) -> str:
    """Formata fração como percentual em pt-BR (ex.: 0.04 -> 4,00%)."""
    value = rate * 100.0
    if not math.isfinite(value):
        return "0%"
    return f"{value:.{decimals}f}%".replace(".", ",")
