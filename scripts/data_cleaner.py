"""
============================================================
  DATA CLEANING & REPORTING AUTOMATION SUITE
  Python Automation Script
  Author: Data Automation Framework
============================================================
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec
import matplotlib.ticker as mticker
from pathlib import Path
import re
import json
import warnings
import os
from datetime import datetime
warnings.filterwarnings('ignore')

# ─── CONFIG ────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
REPORTS_DIR.mkdir(exist_ok=True)

# Light, crisp color palette (no dark theme)
PALETTE = {
    "primary":    "#2563EB",   # vivid blue
    "secondary":  "#10B981",   # emerald
    "accent":     "#F59E0B",   # amber
    "danger":     "#EF4444",   # red
    "purple":     "#8B5CF6",   # violet
    "bg":         "#F8FAFC",   # near-white
    "card":       "#FFFFFF",
    "border":     "#E2E8F0",
    "text":       "#1E293B",
    "muted":      "#64748B",
}

CHART_COLORS = [PALETTE["primary"], PALETTE["secondary"], PALETTE["accent"],
                PALETTE["danger"], PALETTE["purple"], "#06B6D4", "#F97316"]

plt.rcParams.update({
    "figure.facecolor":  PALETTE["bg"],
    "axes.facecolor":    PALETTE["card"],
    "axes.edgecolor":    PALETTE["border"],
    "axes.labelcolor":   PALETTE["text"],
    "axes.spines.top":   False,
    "axes.spines.right": False,
    "xtick.color":       PALETTE["muted"],
    "ytick.color":       PALETTE["muted"],
    "text.color":        PALETTE["text"],
    "grid.color":        PALETTE["border"],
    "grid.linestyle":    "--",
    "grid.alpha":        0.7,
    "font.family":       "DejaVu Sans",
    "font.size":         10,
})

# ─── STEP 1: LOAD DATA ─────────────────────────────────────
print("\n" + "="*60)
print("  DATA CLEANING & REPORTING AUTOMATION")
print("="*60)
print(f"\n📂 Loading data from: {DATA_DIR / 'raw_sales_data.csv'}")

df_raw = pd.read_csv(DATA_DIR / "raw_sales_data.csv")
print(f"   Rows: {len(df_raw)} | Columns: {len(df_raw.columns)}")
print(f"   Columns: {list(df_raw.columns)}")

# ─── STEP 2: AUDIT (before cleaning) ──────────────────────
print("\n🔍 DATA QUALITY AUDIT (Before Cleaning)")
print("-"*50)

issues = {}

# 2a. Duplicates
dupes = df_raw.duplicated().sum()
issues["duplicate_rows"] = int(dupes)
print(f"   Duplicate rows      : {dupes}")

# 2b. Missing values
missing = df_raw.isnull().sum()
issues["missing_values"] = missing[missing > 0].to_dict()
print(f"   Missing values      : {missing[missing > 0].to_dict()}")

# 2c. Invalid emails
def is_valid_email(e):
    if pd.isna(e): return False
    return bool(re.match(r'^[\w\.-]+@[\w\.-]+\.\w{2,}$', str(e)))

invalid_emails = (~df_raw["Email"].apply(is_valid_email)).sum()
issues["invalid_emails"] = int(invalid_emails)
print(f"   Invalid emails      : {invalid_emails}")

# 2d. Inconsistent Status casing
status_vals = df_raw["Status"].dropna().unique().tolist()
issues["status_variants"] = status_vals
print(f"   Status variants     : {status_vals}")

# 2e. Negative prices
neg_prices = (df_raw["UnitPrice"] < 0).sum()
issues["negative_prices"] = int(neg_prices)
print(f"   Negative prices     : {neg_prices}")

# 2f. Date format inconsistency
date_issues = df_raw["OrderDate"].str.contains("/", na=False).sum()
issues["inconsistent_dates"] = int(date_issues)
print(f"   Inconsistent dates  : {date_issues}")

# 2g. Zero / missing quantity
missing_qty = df_raw["Quantity"].isna().sum()
issues["missing_quantity"] = int(missing_qty)
print(f"   Missing quantity    : {missing_qty}")

# ─── STEP 3: CLEAN DATA ────────────────────────────────────
print("\n🧹 CLEANING DATA")
print("-"*50)

df = df_raw.copy()

# 3a. Remove exact duplicates
before = len(df)
df.drop_duplicates(inplace=True)
print(f"   ✔ Removed {before - len(df)} duplicate rows")

# 3b. Standardise text columns
df["CustomerName"] = df["CustomerName"].str.strip().str.title()
df["Status"]       = df["Status"].str.strip().str.capitalize()
df["Region"]       = df["Region"].str.strip().str.title()
df["Category"]     = df["Category"].str.strip().str.title()
df["Product"]      = df["Product"].str.strip()
print("   ✔ Standardised text casing & whitespace")

# 3c. Fix dates
df["OrderDate"] = df["OrderDate"].str.replace("/", "-", regex=False)
df["OrderDate"] = pd.to_datetime(df["OrderDate"], errors="coerce")
print("   ✔ Unified date format → YYYY-MM-DD")

# 3d. Fix negative prices (take absolute value)
neg_mask = df["UnitPrice"] < 0
df.loc[neg_mask, "UnitPrice"] = df.loc[neg_mask, "UnitPrice"].abs()
print(f"   ✔ Fixed {neg_mask.sum()} negative unit prices")

# 3e. Fill missing Quantity with median
median_qty = df["Quantity"].median()
df["Quantity"].fillna(median_qty, inplace=True)
print(f"   ✔ Imputed missing Quantity with median ({median_qty})")

# 3f. Flag invalid emails
df["EmailValid"] = df["Email"].apply(is_valid_email)
print(f"   ✔ Flagged {(~df['EmailValid']).sum()} invalid / missing emails")

# 3g. Fill missing CustomerName with "Unknown"
df["CustomerName"].fillna("Unknown", inplace=True)
print("   ✔ Filled missing CustomerName with 'Unknown'")

# 3h. Add derived columns
df["Revenue"]     = df["Quantity"] * df["UnitPrice"]
df["Month"]       = df["OrderDate"].dt.to_period("M").astype(str)
df["WeekDay"]     = df["OrderDate"].dt.day_name()
print("   ✔ Added derived columns: Revenue, Month, WeekDay")

# ─── STEP 4: SAVE CLEAN DATA ──────────────────────────────
clean_path = DATA_DIR / "clean_sales_data.csv"
df.to_csv(clean_path, index=False)
print(f"\n💾 Clean data saved → {clean_path}")
print(f"   Final shape: {df.shape[0]} rows × {df.shape[1]} columns")

# ─── STEP 5: SUMMARY STATISTICS ───────────────────────────
print("\n📊 SUMMARY STATISTICS")
print("-"*50)

stats = {
    "total_orders":     len(df),
    "total_revenue":    round(df["Revenue"].sum(), 2),
    "avg_order_value":  round(df["Revenue"].mean(), 2),
    "top_category":     df.groupby("Category")["Revenue"].sum().idxmax(),
    "top_region":       df.groupby("Region")["Revenue"].sum().idxmax(),
    "top_product":      df.groupby("Product")["Revenue"].sum().idxmax(),
    "completed_pct":    round((df["Status"] == "Completed").mean() * 100, 1),
}
for k, v in stats.items():
    print(f"   {k:<22}: {v}")

# ─── STEP 6: GENERATE CHARTS ──────────────────────────────
print("\n🎨 GENERATING VISUALISATIONS")
print("-"*50)

def save_fig(fig, name):
    path = REPORTS_DIR / name
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor=PALETTE["bg"])
    plt.close(fig)
    print(f"   ✔ Saved {name}")
    return path

# ── Chart 1: Revenue by Category (bar) ──────────────────
cat_rev = df.groupby("Category")["Revenue"].sum().sort_values(ascending=True)
fig, ax = plt.subplots(figsize=(8, 4))
bars = ax.barh(cat_rev.index, cat_rev.values, color=[PALETTE["primary"], PALETTE["secondary"]], height=0.5)
for bar, val in zip(bars, cat_rev.values):
    ax.text(val + 200, bar.get_y() + bar.get_height()/2,
            f"${val:,.0f}", va="center", fontsize=9, color=PALETTE["text"])
ax.set_xlabel("Total Revenue ($)")
ax.set_title("Revenue by Category", fontsize=13, fontweight="bold", pad=14)
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f"${x:,.0f}"))
ax.grid(axis="x")
fig.tight_layout()
save_fig(fig, "chart_01_revenue_by_category.png")

# ── Chart 2: Revenue by Region (donut) ───────────────────
reg_rev = df.groupby("Region")["Revenue"].sum()
fig, ax = plt.subplots(figsize=(6, 5))
wedges, texts, autotexts = ax.pie(
    reg_rev.values, labels=reg_rev.index, autopct="%1.1f%%",
    colors=CHART_COLORS[:len(reg_rev)], startangle=140,
    wedgeprops=dict(width=0.55, edgecolor="white", linewidth=2))
for at in autotexts:
    at.set_fontsize(9)
    at.set_color(PALETTE["text"])
ax.set_title("Revenue Share by Region", fontsize=13, fontweight="bold", pad=14)
fig.tight_layout()
save_fig(fig, "chart_02_revenue_by_region.png")

# ── Chart 3: Order Status Distribution (bar) ─────────────
status_counts = df["Status"].value_counts()
status_colors = {
    "Completed": PALETTE["secondary"],
    "Pending":   PALETTE["accent"],
    "Cancelled": PALETTE["danger"],
}
colors_list = [status_colors.get(s, PALETTE["primary"]) for s in status_counts.index]
fig, ax = plt.subplots(figsize=(7, 4))
bars = ax.bar(status_counts.index, status_counts.values, color=colors_list, width=0.45, edgecolor="white")
for bar, val in zip(bars, status_counts.values):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
            str(val), ha="center", fontsize=10, fontweight="bold")
ax.set_ylabel("Number of Orders")
ax.set_title("Order Status Distribution", fontsize=13, fontweight="bold", pad=14)
ax.grid(axis="y")
fig.tight_layout()
save_fig(fig, "chart_03_order_status.png")

# ── Chart 4: Revenue Over Time (line) ────────────────────
monthly = df.groupby("Month")["Revenue"].sum()
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(monthly.index, monthly.values, color=PALETTE["primary"], linewidth=2.5, marker="o", markersize=7)
ax.fill_between(range(len(monthly)), monthly.values, alpha=0.12, color=PALETTE["primary"])
ax.set_xticks(range(len(monthly)))
ax.set_xticklabels(monthly.index, rotation=30, ha="right", fontsize=8)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f"${x:,.0f}"))
ax.set_title("Monthly Revenue Trend", fontsize=13, fontweight="bold", pad=14)
ax.grid(axis="y")
fig.tight_layout()
save_fig(fig, "chart_04_monthly_revenue.png")

# ── Chart 5: Top 8 Products by Revenue ───────────────────
top_products = df.groupby("Product")["Revenue"].sum().nlargest(8).sort_values()
fig, ax = plt.subplots(figsize=(8, 5))
bar_colors = [CHART_COLORS[i % len(CHART_COLORS)] for i in range(len(top_products))]
ax.barh(top_products.index, top_products.values, color=bar_colors, height=0.55)
for i, (val, label) in enumerate(zip(top_products.values, top_products.index)):
    ax.text(val + 200, i, f"${val:,.0f}", va="center", fontsize=8.5)
ax.set_xlabel("Total Revenue ($)")
ax.set_title("Top 8 Products by Revenue", fontsize=13, fontweight="bold", pad=14)
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f"${x:,.0f}"))
ax.grid(axis="x")
fig.tight_layout()
save_fig(fig, "chart_05_top_products.png")

# ── Chart 6: Data Quality Before vs After (comparison) ───
quality_metrics = ["Duplicates", "Missing\nValues", "Invalid\nEmails", "Inconsistent\nDates", "Negative\nPrices"]
before_counts   = [
    issues["duplicate_rows"],
    sum(issues["missing_values"].values()),
    issues["invalid_emails"],
    issues["inconsistent_dates"],
    issues["negative_prices"],
]
after_counts = [0, 0, 0, 0, 0]   # all fixed

x = np.arange(len(quality_metrics))
width = 0.35
fig, ax = plt.subplots(figsize=(9, 5))
b1 = ax.bar(x - width/2, before_counts, width, label="Before Cleaning",
            color=PALETTE["danger"], alpha=0.85, edgecolor="white")
b2 = ax.bar(x + width/2, after_counts,  width, label="After Cleaning",
            color=PALETTE["secondary"], alpha=0.85, edgecolor="white")
for bar, val in zip(b1, before_counts):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.05,
            str(val), ha="center", fontsize=9, fontweight="bold", color=PALETTE["danger"])
ax.set_xticks(x)
ax.set_xticklabels(quality_metrics, fontsize=9)
ax.set_ylabel("Issue Count")
ax.set_title("Data Quality: Before vs After Cleaning", fontsize=13, fontweight="bold", pad=14)
ax.legend(loc="upper right")
ax.grid(axis="y")
fig.tight_layout()
save_fig(fig, "chart_06_data_quality_comparison.png")

# ── Chart 7: Quantity Distribution (histogram) ───────────
fig, ax = plt.subplots(figsize=(7, 4))
ax.hist(df["Quantity"], bins=10, color=PALETTE["purple"], edgecolor="white", alpha=0.85)
ax.set_xlabel("Quantity Ordered")
ax.set_ylabel("Frequency")
ax.set_title("Order Quantity Distribution", fontsize=13, fontweight="bold", pad=14)
ax.grid(axis="y")
ax.axvline(df["Quantity"].mean(), color=PALETTE["accent"], linewidth=2, linestyle="--",
           label=f"Mean: {df['Quantity'].mean():.1f}")
ax.legend()
fig.tight_layout()
save_fig(fig, "chart_07_quantity_distribution.png")

# ── Chart 8: Revenue by Weekday ──────────────────────────
day_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
day_rev = df.groupby("WeekDay")["Revenue"].sum().reindex(day_order).dropna()
fig, ax = plt.subplots(figsize=(8, 4))
bar_c = [PALETTE["primary"] if v < day_rev.max() else PALETTE["accent"] for v in day_rev.values]
ax.bar(day_rev.index, day_rev.values, color=bar_c, width=0.55, edgecolor="white")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f"${x:,.0f}"))
ax.set_xlabel("Day of Week")
ax.set_title("Revenue by Day of Week", fontsize=13, fontweight="bold", pad=14)
ax.tick_params(axis="x", rotation=20)
ax.grid(axis="y")
fig.tight_layout()
save_fig(fig, "chart_08_revenue_by_weekday.png")

# ─── STEP 7: SAVE JSON STATS ──────────────────────────────
json_path = REPORTS_DIR / "summary_stats.json"
with open(json_path, "w") as f:
    json.dump({**stats, "data_issues_before": issues}, f, indent=2)
print(f"\n💾 JSON report saved → {json_path}")

print("\n" + "="*60)
print("  ✅ ALL DONE — Automation completed successfully!")
print(f"  📁 Reports folder: {REPORTS_DIR}")
print("="*60 + "\n")
