"""Testes unitários para o motor financeiro v2."""

from __future__ import annotations

import math
import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from finance_math import (  # noqa: E402
    after_tax_real_simulation,
    annual_to_monthly_rate,
    compare_contribution_vs_rate,
    format_brl,
    freedom_milestones,
    future_value,
    months_to_target,
    real_annual_rate,
    required_monthly_contribution,
    simulate_yearly,
    target_wealth_for_income,
)


class TestFinanceMath(unittest.TestCase):
    def test_annual_to_monthly_rate_roundtrip(self) -> None:
        annual = 0.10
        monthly = annual_to_monthly_rate(annual)
        reconstructed = (1.0 + monthly) ** 12 - 1.0
        self.assertAlmostEqual(reconstructed, annual, places=12)

    def test_fisher_real_rate(self) -> None:
        r = real_annual_rate(0.10, 0.045)
        self.assertAlmostEqual(r, (1.10 / 1.045) - 1.0, places=12)

    def test_zero_rate_future_value_and_pmt(self) -> None:
        self.assertAlmostEqual(future_value(1000, 500, 0.0, 10), 6000.0, places=9)
        self.assertAlmostEqual(required_monthly_contribution(6000, 1000, 0.0, 10), 500.0, places=9)

    def test_pmt_roundtrip_with_future_value(self) -> None:
        target = target_wealth_for_income(3000.0, 0.04)
        self.assertAlmostEqual(target, 900_000.0, places=6)
        r_m = annual_to_monthly_rate(real_annual_rate(0.10, 0.045))
        pmt = required_monthly_contribution(target, 5000.0, r_m, 300)
        fv = future_value(5000.0, pmt, r_m, 300)
        self.assertAlmostEqual(fv, target, places=4)

    def test_months_to_target_matches_growth(self) -> None:
        r_m = annual_to_monthly_rate(0.06)
        m = months_to_target(0.0, 500.0, r_m, 100_000.0)
        self.assertIsNotNone(m)
        assert m is not None
        self.assertGreaterEqual(future_value(0.0, 500.0, r_m, m), 100_000.0)
        self.assertLess(future_value(0.0, 500.0, r_m, m - 1), 100_000.0)

    def test_simulate_yearly_length_and_monotonic(self) -> None:
        rows = simulate_yearly(1000.0, 300.0, 0.10, 0.045, 20, 0.04)
        self.assertEqual(len(rows), 20)
        self.assertTrue(all(rows[i].real_balance > rows[i - 1].real_balance for i in range(1, 20)))
        self.assertTrue(math.isclose(rows[0].total_contributed, 1000.0 + 3600.0, abs_tol=0.01))

    def test_after_tax_real_taxes_nominal_gain_only(self) -> None:
        # Com IR=15%, saldo líquido real deve ser estritamente menor que bruto real
        # e o imposto deve ser exatamente 15% do ganho nominal (bruto_nom - aportado)
        rows = after_tax_real_simulation(1000.0, 500.0, 0.10, 0.045, 20, tax_rate=0.15)
        last = rows[-1]
        expected_tax = (last.gross_nominal - last.total_contributed) * 0.15
        self.assertAlmostEqual(last.tax_nominal, expected_tax, delta=0.05)
        self.assertLess(last.net_real, last.gross_real)
        # Com IR=0%, bruto real == líquido real
        no_tax = after_tax_real_simulation(1000.0, 500.0, 0.10, 0.045, 20, tax_rate=0.0)[-1]
        self.assertAlmostEqual(no_tax.gross_real, no_tax.net_real, delta=0.01)

    def test_contribution_vs_rate_duel_short_vs_long(self) -> None:
        # No curto prazo (10 anos), +R$200/mês esmaga +1% a.a.
        short = compare_contribution_vs_rate(1000.0, 500.0, 0.10, 0.045, 10, extra_monthly=200.0, extra_annual_rate=0.01)
        self.assertEqual(short.winner_at_horizon, "aporte")
        self.assertIsNone(short.crossover_year)
        # Mesmo em 40 anos saindo do zero/baixo capital, +R$200/mês ainda supera +1% a.a.
        long_low_capital = compare_contribution_vs_rate(1000.0, 500.0, 0.10, 0.045, 40, extra_monthly=200.0, extra_annual_rate=0.01)
        self.assertEqual(long_low_capital.winner_at_horizon, "aporte")
        self.assertIsNone(long_low_capital.crossover_year)
        # Com capital inicial alto, +1% a.a. eventualmente ultrapassa +R$200/mês
        long_high_capital = compare_contribution_vs_rate(200_000.0, 500.0, 0.10, 0.045, 25, extra_monthly=200.0, extra_annual_rate=0.01)
        self.assertIsNotNone(long_high_capital.crossover_year)
        self.assertEqual(long_high_capital.winner_at_horizon, "taxa")

    def test_freedom_milestones_ordered(self) -> None:
        ms = freedom_milestones(1000.0, 500.0, 0.10, 0.045, tax_rate=0.15, safe_withdrawal_annual=0.04)
        self.assertEqual(len(ms), 5)
        targets = [m.target_wealth_real for m in ms]
        self.assertEqual(targets, sorted(targets))

    def test_format_brl(self) -> None:
        self.assertEqual(format_brl(1234.56), "R$ 1.234,56")
        self.assertEqual(format_brl(0), "R$ 0,00")
        self.assertEqual(format_brl(-42.5), "-R$ 42,50")


if __name__ == "__main__":
    unittest.main()
