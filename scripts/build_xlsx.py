"""Gera o Kit de Planilhas Excel v2 (.xlsx) com 5 abas, IR regressivo e Escada de Contas.

Execução recomendada (não exige instalação global no Mac):
    uv run --with openpyxl python3 scripts/build_xlsx.py
"""

from __future__ import annotations

import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from finance_math import DEFAULT_BILLS, after_tax_real_simulation  # noqa: E402

try:
    import openpyxl
    from openpyxl.chart import AreaChart, Reference
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
except ImportError as exc:
    raise SystemExit(
        "openpyxl não encontrado. Execute com: uv run --with openpyxl python3 scripts/build_xlsx.py"
    ) from exc


PROD_DIR = ROOT / "produto"
CSV_DIR = PROD_DIR / "csv"
XLSX_PATH = PROD_DIR / "Kit_Aportes_Independencia_BR.xlsx"

DARK_HEADER = "0F172A"
ACCENT = "047857"
SOFT_BG = "F1F5F9"
INPUT_BG = "EFF6FF"
INPUT_TEXT = "1D4ED8"
BORDER_COLOR = "CBD5E1"
WARN_BG = "FEF3C7"

THIN_SIDE = Side(border_style="thin", color=BORDER_COLOR)
BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)

FONT_TITLE = Font(name="Calibri", size=15, bold=True, color="FFFFFF")
FONT_SECTION = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
FONT_HEADER = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
FONT_LABEL = Font(name="Calibri", size=10, bold=False, color="0F172A")
FONT_LABEL_BOLD = Font(name="Calibri", size=10, bold=True, color="0F172A")
FONT_INPUT = Font(name="Calibri", size=10, bold=True, color=INPUT_TEXT)
FONT_VALUE = Font(name="Calibri", size=10, bold=True, color="065F46")
FONT_NOTE = Font(name="Calibri", size=9, italic=True, color="475569")

FILL_DARK = PatternFill("solid", fgColor=DARK_HEADER)
FILL_ACCENT = PatternFill("solid", fgColor=ACCENT)
FILL_SOFT = PatternFill("solid", fgColor=SOFT_BG)
FILL_INPUT = PatternFill("solid", fgColor=INPUT_BG)
FILL_WARN = PatternFill("solid", fgColor=WARN_BG)

BRL_FMT = 'R$ #,##0.00'
PCT_FMT = '0.00%'
INT_FMT = '#,##0'


def set_title_banner(ws: openpyxl.worksheet.worksheet.Worksheet, title: str, subtitle: str, last_col: str) -> None:
    ws.merge_cells(f"A1:{last_col}1")
    ws["A1"] = title
    ws["A1"].font = FONT_TITLE
    ws["A1"].fill = FILL_DARK
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 30

    ws.merge_cells(f"A2:{last_col}2")
    ws["A2"] = subtitle
    ws["A2"].font = FONT_NOTE
    ws["A2"].fill = FILL_WARN
    ws["A2"].alignment = Alignment(horizontal="left", vertical="center", indent=1, wrap_text=True)
    ws.row_dimensions[2].height = 24


def auto_widths(ws: openpyxl.worksheet.worksheet.Worksheet, widths: dict[str, int]) -> None:
    for col, w in widths.items():
        ws.column_dimensions[col].width = w


def build_workbook() -> None:
    PROD_DIR.mkdir(parents=True, exist_ok=True)
    CSV_DIR.mkdir(parents=True, exist_ok=True)

    wb = openpyxl.Workbook()

    # ------------------------------------------------------------------
    # ABA 1: RESUMO & METAS (AGORA COM IR REGRESSIVO)
    # ------------------------------------------------------------------
    ws1 = wb.active
    ws1.title = "1_Resumo_Metas"
    ws1.views.sheetView[0].showGridLines = False
    set_title_banner(
        ws1,
        "RUMO AOS JUROS v2 — METAS, INFLAÇÃO E IR NO RESGATE",
        "AVISO: Edite APENAS células AZUIS. Simulação educacional aproximada (sem come-cotas/IOF) — não é recomendação de investimento.",
        "E",
    )

    ws1.merge_cells("A4:C4")
    ws1["A4"] = "1. SUAS PREMISSAS (EDITE AQUI)"
    ws1["A4"].font = FONT_SECTION
    ws1["A4"].fill = FILL_ACCENT
    ws1["A4"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws1.row_dimensions[4].height = 22

    inputs = [
        ("Patrimônio inicial já investido", 1000, BRL_FMT, "Valor já aplicado hoje"),
        ("Aporte mensal previsto", 500, BRL_FMT, "Quanto pretende investir por mês"),
        ("Rentabilidade nominal esperada (a.a.)", 0.10, PCT_FMT, "Exemplo hipotético bruto"),
        ("Inflação média estimada (a.a.)", 0.045, PCT_FMT, "Para calcular poder de compra real"),
        ("Prazo de acumulação (anos)", 25, INT_FMT, "Entre 1 e 30 anos na aba 2"),
        ("Taxa anual de retirada segura (a.a.)", 0.04, PCT_FMT, "Ex.: 4,00% a.a. (≈ 0,33%/mês)"),
        ("Renda passiva mensal desejada (hoje)", 3000, BRL_FMT, "Em poder de compra atual"),
        ("Gasto mensal fixo essencial", 2500, BRL_FMT, "Base para reserva de emergência"),
        ("Meses desejados de reserva", 6, INT_FMT, "Comum entre 6 e 12 meses"),
        ("Alíquota IR no resgate (ganho nominal)", 0.15, PCT_FMT, "15% p/ > 720 dias; use 0% p/ isentos"),
    ]

    for idx, (label, val, fmt, hint) in enumerate(inputs, start=5):
        ws1[f"A{idx}"] = label
        ws1[f"A{idx}"].font = FONT_LABEL
        ws1[f"A{idx}"].fill = FILL_SOFT
        ws1[f"A{idx}"].border = BORDER
        ws1[f"A{idx}"].alignment = Alignment(vertical="center", indent=1)

        cell = ws1[f"B{idx}"]
        cell.value = val
        cell.font = FONT_INPUT
        cell.fill = FILL_INPUT
        cell.border = BORDER
        cell.number_format = fmt
        cell.alignment = Alignment(horizontal="right", vertical="center")

        ws1[f"C{idx}"] = hint
        ws1[f"C{idx}"].font = FONT_NOTE
        ws1[f"C{idx}"].border = BORDER
        ws1[f"C{idx}"].alignment = Alignment(vertical="center", indent=1)
        ws1.row_dimensions[idx].height = 20

    ws1.merge_cells("A16:C16")
    ws1["A16"] = "2. RESULTADOS AUTOMÁTICOS (LÍQUIDO DE IR + INFLAÇÃO)"
    ws1["A16"].font = FONT_SECTION
    ws1["A16"].fill = FILL_DARK
    ws1["A16"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws1.row_dimensions[16].height = 22

    outputs = [
        ("Taxa nominal mensal equivalente", "=(1+B7)^(1/12)-1", "0.0000%", "Base do crescimento nominal"),
        ("Taxa real anual bruta (Fisher)", "=(1+B7)/(1+B8)-1", PCT_FMT, "Antes do Imposto de Renda"),
        ("Taxa real mensal bruta", "=(1+B18)^(1/12)-1", "0.0000%", "Base da meta inversa (PMT)"),
        ("Patrimônio-alvo para a renda desejada", "=IFERROR((B11*12)/B10,0)", BRL_FMT, "Valor real necessário"),
        ("Reserva de emergência alvo", "=B12*B13", BRL_FMT, "Liquidez diária segura"),
        ("Total desembolsado (aportes + inicial)", "=B5+B6*B9*12", BRL_FMT, "Dinheiro saído do bolso"),
        ("Bruto nominal ('de vitrine')", "=IF(B17=0,B22,-FV(B17,B9*12,B6,B5))", BRL_FMT, "Sem descontar IR nem inflação"),
        ("IR nominal estimado no resgate", "=MAX(0,B23-B22)*B14", BRL_FMT, "Incide sobre o lucro nominal"),
        ("Patrimônio LÍQUIDO REAL (hoje)", "=(B23-B24)/((1+B8)^B9)", BRL_FMT, "O que sobra de verdade no bolso"),
        ("Renda mensal real líquida estimada", "=(B25*B10)/12", BRL_FMT, "Aplicando taxa de retirada B10"),
        ("Aporte necessário p/ alvo (bruto real)", "=IF(B19=0,MAX(0,(B20-B5)/(B9*12)),MAX(0,PMT(B19,B9*12,B5,-B20)))", BRL_FMT, "Estimativa antes de IR"),
        ("Prazo p/ alvo c/ aporte atual (anos)", "=IFERROR(IF(B5>=B20,0,NPER(B19,-B6,-B5,B20)/12),\"Não atinge\")", "0.0", "Base bruta real"),
    ]

    for idx, (label, formula, fmt, note) in enumerate(outputs, start=17):
        ws1[f"A{idx}"] = label
        ws1[f"A{idx}"].font = FONT_LABEL_BOLD
        ws1[f"A{idx}"].fill = FILL_SOFT
        ws1[f"A{idx}"].border = BORDER
        ws1[f"A{idx}"].alignment = Alignment(vertical="center", indent=1)

        cell = ws1[f"B{idx}"]
        cell.value = formula
        cell.font = FONT_VALUE
        cell.border = BORDER
        cell.number_format = fmt
        cell.alignment = Alignment(horizontal="right", vertical="center")

        ws1[f"C{idx}"] = note
        ws1[f"C{idx}"].font = FONT_NOTE
        ws1[f"C{idx}"].border = BORDER
        ws1[f"C{idx}"].alignment = Alignment(vertical="center", indent=1)
        ws1.row_dimensions[idx].height = 20

    ws1.merge_cells("D4:E14")
    ws1["D4"] = (
        "DIFERENCIAL DESTA PLANILHA:\n"
        "A maioria só mostra o valor bruto nominal (B23).\n"
        "Aqui você vê:\n"
        "1) Quanto o IR leva sobre o ganho nominal (B24).\n"
        "2) O que sobra em poder de compra de HOJE (B25).\n"
        "3) Na aba 5_Contas_Pagas, quais contas os seus juros já pagam!"
    )
    ws1["D4"].font = Font(name="Calibri", size=10, color="0F172A")
    ws1["D4"].fill = FILL_SOFT
    ws1["D4"].border = BORDER
    ws1["D4"].alignment = Alignment(horizontal="left", vertical="top", wrap_text=True, indent=1)

    auto_widths(ws1, {"A": 40, "B": 22, "C": 36, "D": 22, "E": 20})

    # ------------------------------------------------------------------
    # ABA 2: SIMULAÇÃO ANUAL (30 ANOS — NOMINAL, IR E LÍQUIDO REAL)
    # ------------------------------------------------------------------
    ws2 = wb.create_sheet("2_Simulacao_Anual")
    set_title_banner(
        ws2,
        "EVOLUÇÃO ANUAL: APORTADO vs. BRUTO NOMINAL vs. LÍQUIDO REAL (30 ANOS)",
        "Usa as premissas da aba 1_Resumo_Metas (taxa nominal mensal B17, inflação B8 e IR B14).",
        "G",
    )

    headers_2 = [
        "Ano",
        "Total Aportado",
        "Bruto Nominal",
        "IR Nominal Est.",
        "Líquido Real (hoje)",
        "Renda Mensal Real",
        "% da Meta",
    ]
    for col_i, h in enumerate(headers_2, start=1):
        c = ws2.cell(row=4, column=col_i, value=h)
        c.font = FONT_HEADER
        c.fill = FILL_DARK
        c.border = BORDER
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws2.row_dimensions[4].height = 24

    for year in range(1, 31):
        r = 4 + year
        ws2.cell(row=r, column=1, value=year).number_format = INT_FMT
        ws2.cell(row=r, column=2, value=f"='1_Resumo_Metas'!$B$5+'1_Resumo_Metas'!$B$6*A{r}*12").number_format = BRL_FMT
        ws2.cell(
            row=r,
            column=3,
            value=(
                f"=IF('1_Resumo_Metas'!$B$17=0,"
                f"B{r},"
                f"-FV('1_Resumo_Metas'!$B$17,A{r}*12,'1_Resumo_Metas'!$B$6,'1_Resumo_Metas'!$B$5))"
            ),
        ).number_format = BRL_FMT
        ws2.cell(row=r, column=4, value=f"=MAX(0,C{r}-B{r})*'1_Resumo_Metas'!$B$14").number_format = BRL_FMT
        ws2.cell(row=r, column=5, value=f"=(C{r}-D{r})/((1+'1_Resumo_Metas'!$B$8)^A{r})").number_format = BRL_FMT
        ws2.cell(row=r, column=6, value=f"=(E{r}*'1_Resumo_Metas'!$B$10)/12").number_format = BRL_FMT
        ws2.cell(row=r, column=7, value=f"=IFERROR(E{r}/'1_Resumo_Metas'!$B$20,0)").number_format = PCT_FMT
        for col_i in range(1, 8):
            cell = ws2.cell(row=r, column=col_i)
            cell.border = BORDER
            cell.font = FONT_LABEL if col_i > 1 else FONT_LABEL_BOLD
            if year % 2 == 0:
                cell.fill = FILL_SOFT
            cell.alignment = Alignment(horizontal="center" if col_i == 1 else "right", vertical="center")

    chart = AreaChart()
    chart.title = "Líquido Real vs. Total Aportado (30 anos)"
    chart.style = 10
    chart.y_axis.title = "R$ (poder de compra de hoje)"
    chart.x_axis.title = "Ano"
    data_ref = Reference(ws2, min_col=2, max_col=2, min_row=4, max_row=34)
    net_ref = Reference(ws2, min_col=5, max_col=5, min_row=4, max_row=34)
    cats_ref = Reference(ws2, min_col=1, min_row=5, max_row=34)
    chart.add_data(data_ref, titles_from_data=True)
    chart.add_data(net_ref, titles_from_data=True)
    chart.set_categories(cats_ref)
    chart.width = 18
    chart.height = 10
    ws2.add_chart(chart, "I4")

    auto_widths(ws2, {"A": 7, "B": 17, "C": 17, "D": 16, "E": 19, "F": 18, "G": 13})

    # ------------------------------------------------------------------
    # ABA 3: CONTROLE MENSAL DE APORTES (24 MESES)
    # ------------------------------------------------------------------
    ws3 = wb.create_sheet("3_Controle_Aportes")
    set_title_banner(
        ws3,
        "REGISTRO MENSAL DE APORTES & DIVIDENDOS (24 MESES)",
        "Preencha as colunas azuis todo mês após receber seu salário. O acumulado e a taxa de poupança atualizam sozinhos.",
        "H",
    )

    headers_3 = [
        "Mês",
        "Renda Líquida",
        "Gastos Totais",
        "Aporte Realizado",
        "Dividendos/Juros",
        "Taxa Poupança",
        "Total Aportado Acum.",
        "% Meta Patrimônio",
    ]
    for col_i, h in enumerate(headers_3, start=1):
        c = ws3.cell(row=4, column=col_i, value=h)
        c.font = FONT_HEADER
        c.fill = FILL_ACCENT
        c.border = BORDER
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws3.row_dimensions[4].height = 24

    for m in range(1, 25):
        r = 4 + m
        ws3.cell(row=r, column=1, value=f"Mês {m:02d}").font = FONT_LABEL_BOLD
        ws3.cell(row=r, column=1).alignment = Alignment(horizontal="center")

        for col_i in (2, 3, 4, 5):
            c = ws3.cell(row=r, column=col_i, value=0)
            c.font = FONT_INPUT
            c.fill = FILL_INPUT
            c.number_format = BRL_FMT
            c.alignment = Alignment(horizontal="right")

        ws3.cell(row=r, column=6, value=f"=IFERROR(D{r}/B{r},0)").number_format = PCT_FMT
        if m == 1:
            ws3.cell(row=r, column=7, value=f"='1_Resumo_Metas'!$B$5+D{r}+E{r}").number_format = BRL_FMT
        else:
            ws3.cell(row=r, column=7, value=f"=G{r-1}+D{r}+E{r}").number_format = BRL_FMT
        ws3.cell(row=r, column=8, value=f"=IFERROR(G{r}/'1_Resumo_Metas'!$B$20,0)").number_format = PCT_FMT

        for col_i in range(1, 9):
            c = ws3.cell(row=r, column=col_i)
            c.border = BORDER
            if col_i in (6, 7, 8):
                c.font = FONT_LABEL
                c.alignment = Alignment(horizontal="right")

    total_row = 29
    ws3.cell(row=total_row, column=1, value="TOTAL").font = FONT_HEADER
    ws3.cell(row=total_row, column=1).fill = FILL_DARK
    ws3.cell(row=total_row, column=1).alignment = Alignment(horizontal="center")
    for col_i in (2, 3, 4, 5):
        col_l = get_column_letter(col_i)
        c = ws3.cell(row=total_row, column=col_i, value=f"=SUM({col_l}5:{col_l}28)")
        c.font = FONT_HEADER
        c.fill = FILL_DARK
        c.number_format = BRL_FMT
        c.alignment = Alignment(horizontal="right")
    for col_i, fml, fmt in [
        (6, "=IFERROR(D29/B29,0)", PCT_FMT),
        (7, "=G28", BRL_FMT),
        (8, "=IFERROR(G29/'1_Resumo_Metas'!$B$20,0)", PCT_FMT),
    ]:
        c = ws3.cell(row=total_row, column=col_i, value=fml)
        c.font = FONT_HEADER
        c.fill = FILL_DARK
        c.number_format = fmt
        c.alignment = Alignment(horizontal="right")
    for col_i in range(1, 9):
        ws3.cell(row=total_row, column=col_i).border = BORDER

    auto_widths(ws3, {"A": 10, "B": 16, "C": 16, "D": 18, "E": 18, "F": 15, "G": 20, "H": 17})

    # ------------------------------------------------------------------
    # ABA 4: CUSTO DE ESPERAR (LÍQUIDO REAL)
    # ------------------------------------------------------------------
    ws4 = wb.create_sheet("4_Comparativo_Prazo")
    set_title_banner(
        ws4,
        "O CUSTO REAL DE ADIAR OS APORTES (LÍQUIDO DE IR + INFLAÇÃO)",
        "Compara começar hoje versus atrasar 3, 5 ou 10 anos usando a mesma taxa nominal, inflação e IR da aba 1.",
        "E",
    )

    headers_4 = ["Cenário", "Anos Investindo", "Total Aportado", "Líquido Real Final", "Perda vs. Hoje"]
    for col_i, h in enumerate(headers_4, start=1):
        c = ws4.cell(row=4, column=col_i, value=h)
        c.font = FONT_HEADER
        c.fill = FILL_DARK
        c.border = BORDER
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws4.row_dimensions[4].height = 24

    for i, (label, delay) in enumerate([("Começar HOJE", 0), ("Esperar 3 anos", 3), ("Esperar 5 anos", 5), ("Esperar 10 anos", 10)], start=5):
        ws4.cell(row=i, column=1, value=label).font = FONT_LABEL_BOLD
        ws4.cell(row=i, column=2, value=f"=MAX(0,'1_Resumo_Metas'!$B$9-{delay})").number_format = INT_FMT
        ws4.cell(row=i, column=3, value=f"='1_Resumo_Metas'!$B$5+'1_Resumo_Metas'!$B$6*B{i}*12").number_format = BRL_FMT
        gross_nom = f"IF('1_Resumo_Metas'!$B$17=0,C{i},-FV('1_Resumo_Metas'!$B$17,B{i}*12,'1_Resumo_Metas'!$B$6,'1_Resumo_Metas'!$B$5))"
        ws4.cell(
            row=i,
            column=4,
            value=f"=({gross_nom}-MAX(0,({gross_nom})-C{i})*'1_Resumo_Metas'!$B$14)/((1+'1_Resumo_Metas'!$B$8)^B{i})",
        ).number_format = BRL_FMT
        ws4.cell(row=i, column=5, value=f"=D{i}-$D$5").number_format = BRL_FMT
        for col_i in range(1, 6):
            c = ws4.cell(row=i, column=col_i)
            c.border = BORDER
            c.alignment = Alignment(horizontal="left" if col_i == 1 else "right", vertical="center")
            if i % 2 == 0:
                c.fill = FILL_SOFT

    auto_widths(ws4, {"A": 22, "B": 16, "C": 20, "D": 22, "E": 22})

    # ------------------------------------------------------------------
    # ABA 5: ESCADA DE CONTAS PAGAS
    # ------------------------------------------------------------------
    ws5 = wb.create_sheet("5_Contas_Pagas")
    set_title_banner(
        ws5,
        "ESCADA DE LIBERDADE — QUANDO OS JUROS PAGAM CADA CONTA",
        "Edite os valores azuis com suas contas mensais. Compara com seu patrimônio líquido real projetado ('1_Resumo_Metas'!B25).",
        "E",
    )

    headers_5 = ["Conta Fixa", "Valor Mensal (R$)", "Patrimônio-Alvo Real", "% Coberto no Prazo", "Status no Prazo"]
    for col_i, h in enumerate(headers_5, start=1):
        c = ws5.cell(row=4, column=col_i, value=h)
        c.font = FONT_HEADER
        c.fill = FILL_ACCENT
        c.border = BORDER
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws5.row_dimensions[4].height = 24

    for idx, (name, bill) in enumerate(DEFAULT_BILLS, start=5):
        ws5.cell(row=idx, column=1, value=name).font = FONT_LABEL_BOLD
        c_bill = ws5.cell(row=idx, column=2, value=bill)
        c_bill.font = FONT_INPUT
        c_bill.fill = FILL_INPUT
        c_bill.number_format = BRL_FMT
        ws5.cell(row=idx, column=3, value=f"=IFERROR((B{idx}*12)/'1_Resumo_Metas'!$B$10,0)").number_format = BRL_FMT
        ws5.cell(row=idx, column=4, value=f"=IFERROR(MIN(1,'1_Resumo_Metas'!$B$25/C{idx}),0)").number_format = PCT_FMT
        ws5.cell(row=idx, column=5, value=f'=IF(D{idx}>=1,"CONTA PAGA","Em construção")').font = FONT_VALUE
        for col_i in range(1, 6):
            c = ws5.cell(row=idx, column=col_i)
            c.border = BORDER
            c.alignment = Alignment(horizontal="left" if col_i == 1 else ("center" if col_i == 5 else "right"), vertical="center")

    auto_widths(ws5, {"A": 26, "B": 18, "C": 22, "D": 20, "E": 18})

    wb.save(XLSX_PATH)

    # CSVs de apoio atualizados
    rows = after_tax_real_simulation(
        initial=1000.0,
        monthly_contribution=500.0,
        nominal_annual=0.10,
        inflation_annual=0.045,
        years=30,
        tax_rate=0.15,
        safe_withdrawal_annual=0.04,
    )
    csv_sim_path = CSV_DIR / "simulacao_liquida_real_30anos.csv"
    with csv_sim_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["Ano", "Aportado_BRL", "Bruto_Nominal_BRL", "IR_Nominal_BRL", "Liquido_Real_BRL", "Renda_Mensal_Real_BRL"])
        for row in rows:
            writer.writerow([
                row.year,
                f"{row.total_contributed:.2f}".replace(".", ","),
                f"{row.gross_nominal:.2f}".replace(".", ","),
                f"{row.tax_nominal:.2f}".replace(".", ","),
                f"{row.net_real:.2f}".replace(".", ","),
                f"{row.net_monthly_income_real:.2f}".replace(".", ","),
            ])

    print(f"XLSX v2 gerado (5 abas): {XLSX_PATH}")


if __name__ == "__main__":
    build_workbook()
