"""
Excel Report Generator
Exports the cleaned data to a formatted, styled Excel workbook
with summary tables — a companion to the main pipeline.
"""

import pandas as pd
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import (PatternFill, Font, Alignment, Border, Side,
                              GradientFill)
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, PieChart, LineChart, Reference
from openpyxl.chart.series import DataPoint
import os

OUT_DIR = "reports"
os.makedirs(OUT_DIR, exist_ok=True)


# ── helpers ───────────────────────────────────────
def _header_fill(r, g, b):
    return PatternFill("solid", fgColor=f"{r:02X}{g:02X}{b:02X}")

def _border():
    thin = Side(style="thin", color="E5E7EB")
    return Border(left=thin, right=thin, top=thin, bottom=thin)

def _write_header_row(ws, headers, row=1, fill_color="1A56DB"):
    fill = PatternFill("solid", fgColor=fill_color)
    font = Font(bold=True, color="FFFFFF", size=10)
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=h)
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = _border()

def _write_row(ws, data, row, even):
    bg = "F9FAFB" if even else "FFFFFF"
    fill = PatternFill("solid", fgColor=bg)
    for col, val in enumerate(data, 1):
        cell = ws.cell(row=row, column=col, value=val)
        cell.fill = fill
        cell.border = _border()
        cell.alignment = Alignment(vertical="center")
        if isinstance(val, float):
            cell.number_format = '#,##0.00'

def _auto_width(ws, min_w=10, max_w=28):
    for col in ws.columns:
        length = max(len(str(c.value or "")) for c in col)
        ws.column_dimensions[get_column_letter(col[0].column)].width = \
            min(max_w, max(min_w, length + 4))


# ── main ──────────────────────────────────────────
def generate_excel_report():
    print("📊  Generating Excel workbook …")

    # Load cleaned data
    df = pd.read_csv(f"{OUT_DIR}/sales_data_cleaned.csv", parse_dates=["OrderDate"])

    wb = Workbook()

    # ── Sheet 1: Cleaned Data ──────────────────────
    ws1 = wb.active
    ws1.title = "Cleaned Data"
    ws1.sheet_view.showGridLines = False
    ws1.row_dimensions[1].height = 24

    headers = list(df.columns)
    _write_header_row(ws1, headers, fill_color="1A56DB")

    for i, (_, row) in enumerate(df.iterrows(), 2):
        vals = [str(v)[:50] for v in row]
        _write_row(ws1, vals, i, i % 2 == 0)
        ws1.row_dimensions[i].height = 18

    _auto_width(ws1)

    # ── Sheet 2: Regional Summary ──────────────────
    ws2 = wb.create_sheet("Regional Summary")
    ws2.sheet_view.showGridLines = False

    region_summary = (df.groupby("Region")
                        .agg(Orders=("OrderID","count"),
                             Revenue=("TotalAmount","sum"),
                             AvgOrder=("TotalAmount","mean"))
                        .reset_index()
                        .sort_values("Revenue", ascending=False))

    _write_header_row(ws2, ["Region","Orders","Total Revenue ($)","Avg Order ($)"],
                      fill_color="0E9F6E")
    for i, row in enumerate(region_summary.itertuples(), 2):
        _write_row(ws2, [row.Region, row.Orders,
                          round(row.Revenue,2), round(row.AvgOrder,2)],
                   i, i%2==0)
        ws2.row_dimensions[i].height = 18

    _auto_width(ws2)

    # Bar chart — Regional Revenue
    chart1 = BarChart()
    chart1.type = "col"
    chart1.title = "Revenue by Region"
    chart1.y_axis.title = "Revenue ($)"
    chart1.x_axis.title = "Region"
    data_ref   = Reference(ws2, min_col=3, min_row=1,
                           max_row=len(region_summary)+1)
    cats_ref   = Reference(ws2, min_col=1, min_row=2,
                           max_row=len(region_summary)+1)
    chart1.add_data(data_ref, titles_from_data=True)
    chart1.set_categories(cats_ref)
    chart1.shape = 4
    chart1.width = 22; chart1.height = 14
    ws2.add_chart(chart1, "F2")

    # ── Sheet 3: Product Summary ───────────────────
    ws3 = wb.create_sheet("Product Summary")
    ws3.sheet_view.showGridLines = False

    prod_summary = (df.groupby("Product")
                      .agg(Orders=("OrderID","count"),
                           Revenue=("TotalAmount","sum"))
                      .reset_index()
                      .sort_values("Revenue", ascending=False))

    _write_header_row(ws3, ["Product","Orders","Total Revenue ($)"],
                      fill_color="7E3AF2")
    for i, row in enumerate(prod_summary.itertuples(), 2):
        _write_row(ws3, [row.Product, row.Orders, round(row.Revenue,2)],
                   i, i%2==0)
        ws3.row_dimensions[i].height = 18

    _auto_width(ws3)

    # Pie chart — Product share
    pie = PieChart()
    pie.title = "Revenue Share by Product"
    pie_data = Reference(ws3, min_col=3, min_row=1,
                          max_row=len(prod_summary)+1)
    pie_cats = Reference(ws3, min_col=1, min_row=2,
                          max_row=len(prod_summary)+1)
    pie.add_data(pie_data, titles_from_data=True)
    pie.set_categories(pie_cats)
    pie.width = 20; pie.height = 16
    ws3.add_chart(pie, "E2")

    # ── Sheet 4: Salesperson KPIs ──────────────────
    ws4 = wb.create_sheet("Salesperson KPIs")
    ws4.sheet_view.showGridLines = False

    sp_summary = (df.groupby("Salesperson")
                    .agg(Orders=("OrderID","count"),
                         Revenue=("TotalAmount","sum"),
                         AvgOrder=("TotalAmount","mean"))
                    .reset_index()
                    .sort_values("Revenue", ascending=False))

    _write_header_row(ws4,
        ["Salesperson","Orders","Total Revenue ($)","Avg Order ($)"],
        fill_color="FF5A1F")
    for i, row in enumerate(sp_summary.itertuples(), 2):
        _write_row(ws4,
            [row.Salesperson, row.Orders,
             round(row.Revenue,2), round(row.AvgOrder,2)],
            i, i%2==0)
        ws4.row_dimensions[i].height = 18

    _auto_width(ws4)

    # ── Sheet 5: Monthly Trend ─────────────────────
    ws5 = wb.create_sheet("Monthly Trend")
    ws5.sheet_view.showGridLines = False

    df["Month"] = df["OrderDate"].dt.to_period("M").astype(str)
    monthly = (df.groupby("Month")
                 .agg(Orders=("OrderID","count"),
                      Revenue=("TotalAmount","sum"))
                 .reset_index())

    _write_header_row(ws5, ["Month","Orders","Total Revenue ($)"],
                      fill_color="1A56DB")
    for i, row in enumerate(monthly.itertuples(), 2):
        _write_row(ws5, [row.Month, row.Orders, round(row.Revenue,2)],
                   i, i%2==0)
        ws5.row_dimensions[i].height = 18

    _auto_width(ws5)

    line = LineChart()
    line.title = "Monthly Revenue Trend"
    line.y_axis.title = "Revenue ($)"
    line.x_axis.title = "Month"
    line_data = Reference(ws5, min_col=3, min_row=1,
                           max_row=len(monthly)+1)
    line_cats = Reference(ws5, min_col=1, min_row=2,
                           max_row=len(monthly)+1)
    line.add_data(line_data, titles_from_data=True)
    line.set_categories(line_cats)
    line.width = 22; line.height = 14
    ws5.add_chart(line, "E2")

    # ── Save ──────────────────────────────────────
    path = f"{OUT_DIR}/sales_analysis_report.xlsx"
    wb.save(path)
    print(f"   ✔  Excel workbook saved → {path}")


if __name__ == "__main__":
    generate_excel_report()
