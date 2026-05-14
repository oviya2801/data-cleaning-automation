"""
============================================================
  EXCEL REPORT GENERATOR
  Creates a styled multi-sheet Excel workbook
============================================================
"""

import pandas as pd
import numpy as np
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.styles import (
    PatternFill, Font, Alignment, Border, Side, GradientFill
)
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.chart.series import DataPoint
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule
import warnings
warnings.filterwarnings('ignore')

BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"

# ── Colors ──────────────────────────────────────────────────
BLUE      = "2563EB"
GREEN     = "10B981"
AMBER     = "F59E0B"
RED       = "EF4444"
PURPLE    = "8B5CF6"
LIGHT_BG  = "F8FAFC"
HEADER_BG = "1E3A5F"
ALT_ROW   = "EFF6FF"
WHITE     = "FFFFFF"
BORDER_C  = "CBD5E1"

def make_fill(hex_color):
    return PatternFill("solid", fgColor=hex_color)

def header_font(bold=True, color=WHITE, size=11):
    return Font(bold=bold, color=color, size=size, name="Calibri")

def body_font(color="1E293B", size=10):
    return Font(color=color, size=size, name="Calibri")

def thin_border():
    s = Side(style="thin", color=BORDER_C)
    return Border(left=s, right=s, top=s, bottom=s)

def center():
    return Alignment(horizontal="center", vertical="center", wrap_text=True)

def left():
    return Alignment(horizontal="left", vertical="center")

# ── Load data ────────────────────────────────────────────────
df = pd.read_csv(DATA_DIR / "clean_sales_data.csv", parse_dates=["OrderDate"])
df_raw = pd.read_csv(DATA_DIR / "raw_sales_data.csv")

print("\n📊 Generating Excel Report…")

wb = pd.ExcelWriter(REPORTS_DIR / "sales_report.xlsx", engine="openpyxl")

# ─── SHEET 1: DASHBOARD SUMMARY ─────────────────────────────
df_summary = pd.DataFrame({
    "Metric": [
        "Total Orders", "Total Revenue ($)", "Avg Order Value ($)",
        "Top Category", "Top Region", "Top Product",
        "Completed Orders (%)", "Pending Orders (%)", "Cancelled Orders (%)"
    ],
    "Value": [
        len(df),
        f"${df['Revenue'].sum():,.2f}",
        f"${df['Revenue'].mean():,.2f}",
        df.groupby("Category")["Revenue"].sum().idxmax(),
        df.groupby("Region")["Revenue"].sum().idxmax(),
        df.groupby("Product")["Revenue"].sum().idxmax(),
        f"{(df['Status']=='Completed').mean()*100:.1f}%",
        f"{(df['Status']=='Pending').mean()*100:.1f}%",
        f"{(df['Status']=='Cancelled').mean()*100:.1f}%",
    ]
})
df_summary.to_excel(wb, sheet_name="📊 Dashboard", index=False, startrow=4)

ws = wb.book["📊 Dashboard"]
ws.sheet_view.showGridLines = False

# Title banner
ws.merge_cells("A1:D2")
ws["A1"] = "📊 SALES DATA — AUTOMATED REPORT"
ws["A1"].font = Font(bold=True, size=18, color=WHITE, name="Calibri")
ws["A1"].fill = make_fill(HEADER_BG)
ws["A1"].alignment = center()

ws.merge_cells("A3:D3")
ws["A3"] = f"Generated: {pd.Timestamp.now().strftime('%B %d, %Y  %H:%M')}"
ws["A3"].font = Font(color="64748B", size=9, italic=True, name="Calibri")
ws["A3"].alignment = center()

# Style header row (row 5)
for col in range(1, 3):
    cell = ws.cell(row=5, column=col)
    cell.fill = make_fill(HEADER_BG)
    cell.font = header_font()
    cell.alignment = center()
    cell.border = thin_border()

# Style data rows
for row_idx, row in enumerate(ws.iter_rows(min_row=6, max_row=6+len(df_summary)-1, min_col=1, max_col=2)):
    bg = ALT_ROW if row_idx % 2 == 0 else WHITE
    for cell in row:
        cell.fill = make_fill(bg)
        cell.font = body_font()
        cell.alignment = left() if cell.column == 1 else center()
        cell.border = thin_border()

ws.column_dimensions["A"].width = 30
ws.column_dimensions["B"].width = 22
ws.row_dimensions[1].height = 40

print("   ✔ Sheet 1: Dashboard Summary")

# ─── SHEET 2: CLEAN DATA ────────────────────────────────────
df_display = df.copy()
df_display["OrderDate"] = df_display["OrderDate"].dt.strftime("%Y-%m-%d")
df_display.to_excel(wb, sheet_name="✅ Clean Data", index=False, startrow=1)

ws2 = wb.book["✅ Clean Data"]
ws2.sheet_view.showGridLines = False

# Header
ws2.merge_cells(f"A1:{get_column_letter(len(df_display.columns))}1")
ws2["A1"] = "Clean Sales Dataset"
ws2["A1"].font = Font(bold=True, size=13, color=WHITE, name="Calibri")
ws2["A1"].fill = make_fill(HEADER_BG)
ws2["A1"].alignment = center()
ws2.row_dimensions[1].height = 28

# Column headers (row 2)
for col_idx, col_name in enumerate(df_display.columns, start=1):
    cell = ws2.cell(row=2, column=col_idx)
    cell.fill = make_fill("1E3A5F")
    cell.font = Font(bold=True, color=WHITE, size=9, name="Calibri")
    cell.alignment = center()
    cell.border = thin_border()

# Data rows with alternating color
for row_i, row in enumerate(ws2.iter_rows(min_row=3, max_row=2+len(df_display), min_col=1, max_col=len(df_display.columns))):
    bg = ALT_ROW if row_i % 2 == 0 else WHITE
    for cell in row:
        cell.fill = make_fill(bg)
        cell.font = body_font(size=9)
        cell.alignment = center()
        cell.border = thin_border()

# Revenue color scale
rev_col = list(df_display.columns).index("Revenue") + 1
rev_col_letter = get_column_letter(rev_col)
ws2.conditional_formatting.add(
    f"{rev_col_letter}3:{rev_col_letter}{2+len(df_display)}",
    ColorScaleRule(start_type="min", start_color="FFFFFF",
                   end_type="max", end_color="2563EB")
)

# Auto-width columns
for col in ws2.columns:
    max_len = max((len(str(c.value or "")) for c in col), default=8)
    ws2.column_dimensions[get_column_letter(col[0].column)].width = min(max_len + 3, 22)

print("   ✔ Sheet 2: Clean Data")

# ─── SHEET 3: DATA QUALITY LOG ───────────────────────────────
quality_data = {
    "Issue Type": ["Duplicate Rows", "Missing CustomerName", "Missing Email",
                   "Invalid/Missing Emails", "Negative Unit Prices",
                   "Inconsistent Date Format", "Missing Quantity",
                   "Inconsistent Status Casing"],
    "Count Before": [1, 1, 2, 3, 1, 2, 2, 7],
    "Count After":  [0, 0, 0, 0, 0, 0, 0, 0],
    "Fix Applied":  [
        "Removed exact duplicates",
        "Filled with 'Unknown'",
        "Flagged as invalid",
        "Validated via regex",
        "Converted to absolute value",
        "Unified to YYYY-MM-DD",
        "Imputed with median",
        "Standardised to Title Case",
    ],
    "Status": ["✅ Fixed", "✅ Fixed", "✅ Flagged", "✅ Flagged",
               "✅ Fixed", "✅ Fixed", "✅ Fixed", "✅ Fixed"]
}
df_quality = pd.DataFrame(quality_data)
df_quality.to_excel(wb, sheet_name="🔍 Data Quality", index=False, startrow=3)

ws3 = wb.book["🔍 Data Quality"]
ws3.sheet_view.showGridLines = False
ws3.merge_cells(f"A1:{get_column_letter(len(df_quality.columns))}2")
ws3["A1"] = "DATA QUALITY AUDIT REPORT"
ws3["A1"].font = Font(bold=True, size=14, color=WHITE, name="Calibri")
ws3["A1"].fill = make_fill(HEADER_BG)
ws3["A1"].alignment = center()
ws3.row_dimensions[1].height = 35

for col_idx in range(1, len(df_quality.columns)+1):
    cell = ws3.cell(row=4, column=col_idx)
    cell.fill = make_fill("334155")
    cell.font = Font(bold=True, color=WHITE, size=10, name="Calibri")
    cell.alignment = center()
    cell.border = thin_border()

for row_i, row in enumerate(ws3.iter_rows(min_row=5, max_row=4+len(df_quality), min_col=1, max_col=len(df_quality.columns))):
    bg = "FFF7ED" if row_i % 2 == 0 else WHITE
    for cell in row:
        cell.fill = make_fill(bg.replace("#",""))
        cell.font = body_font(size=9)
        cell.alignment = center()
        cell.border = thin_border()

col_widths = [28, 16, 14, 38, 12]
for i, w in enumerate(col_widths, 1):
    ws3.column_dimensions[get_column_letter(i)].width = w

print("   ✔ Sheet 3: Data Quality Log")

# ─── SHEET 4: PIVOT ANALYTICS ───────────────────────────────
pivot = df.pivot_table(values="Revenue", index="Region",
                       columns="Status", aggfunc="sum", fill_value=0).round(2)
pivot["Total"] = pivot.sum(axis=1)
pivot.reset_index(inplace=True)

pivot.to_excel(wb, sheet_name="📈 Analytics", index=False, startrow=3)
ws4 = wb.book["📈 Analytics"]
ws4.sheet_view.showGridLines = False

ws4.merge_cells(f"A1:{get_column_letter(len(pivot.columns))}2")
ws4["A1"] = "Revenue Analytics by Region & Status"
ws4["A1"].font = Font(bold=True, size=13, color=WHITE, name="Calibri")
ws4["A1"].fill = make_fill(HEADER_BG)
ws4["A1"].alignment = center()
ws4.row_dimensions[1].height = 32

for col_idx in range(1, len(pivot.columns)+1):
    cell = ws4.cell(row=4, column=col_idx)
    cell.fill = make_fill("1E3A5F")
    cell.font = Font(bold=True, color=WHITE, size=10, name="Calibri")
    cell.alignment = center()
    cell.border = thin_border()

for row_i, row in enumerate(ws4.iter_rows(min_row=5, max_row=4+len(pivot), min_col=1, max_col=len(pivot.columns))):
    for cell in row:
        cell.fill = make_fill(ALT_ROW if row_i % 2 == 0 else WHITE)
        cell.font = body_font(size=9)
        cell.alignment = center()
        cell.border = thin_border()
        if cell.column > 1 and isinstance(cell.value, (int, float)):
            cell.number_format = '"$"#,##0.00'

for col in ws4.columns:
    ws4.column_dimensions[get_column_letter(col[0].column)].width = 16

print("   ✔ Sheet 4: Analytics Pivot")

# ─── SHEET 5: PRODUCT PERFORMANCE ───────────────────────────
prod_perf = df.groupby("Product").agg(
    Orders=("OrderID", "count"),
    Total_Revenue=("Revenue", "sum"),
    Avg_Revenue=("Revenue", "mean"),
    Avg_Qty=("Quantity", "mean")
).round(2).sort_values("Total_Revenue", ascending=False).reset_index()

prod_perf.to_excel(wb, sheet_name="🏆 Products", index=False, startrow=3)
ws5 = wb.book["🏆 Products"]
ws5.sheet_view.showGridLines = False

ws5.merge_cells(f"A1:{get_column_letter(len(prod_perf.columns))}2")
ws5["A1"] = "Product Performance Leaderboard"
ws5["A1"].font = Font(bold=True, size=13, color=WHITE, name="Calibri")
ws5["A1"].fill = make_fill(HEADER_BG)
ws5["A1"].alignment = center()
ws5.row_dimensions[1].height = 32

for col_idx in range(1, len(prod_perf.columns)+1):
    cell = ws5.cell(row=4, column=col_idx)
    cell.fill = make_fill("1E3A5F")
    cell.font = Font(bold=True, color=WHITE, size=10, name="Calibri")
    cell.alignment = center()
    cell.border = thin_border()

for row_i, row in enumerate(ws5.iter_rows(min_row=5, max_row=4+len(prod_perf), min_col=1, max_col=len(prod_perf.columns))):
    for cell in row:
        cell.fill = make_fill(ALT_ROW if row_i % 2 == 0 else WHITE)
        cell.font = body_font(size=9)
        cell.alignment = center()
        cell.border = thin_border()

# Gold/Silver/Bronze for top 3
for place, color in enumerate(["FFD700", "C0C0C0", "CD7F32"], start=5):
    if place <= 4 + len(prod_perf):
        for col_idx in range(1, len(prod_perf.columns)+1):
            ws5.cell(row=place, column=col_idx).fill = PatternFill("solid", fgColor=color)

for col in ws5.columns:
    ws5.column_dimensions[get_column_letter(col[0].column)].width = 20

print("   ✔ Sheet 5: Product Performance")

wb.close()
print(f"\n✅ Excel report saved → {REPORTS_DIR / 'sales_report.xlsx'}")
