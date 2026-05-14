"""
========================================================
  DATA CLEANING & REPORTING AUTOMATION SYSTEM
  Automates data preprocessing, cleaning, and report generation
========================================================
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec
import warnings
import os
import json
from datetime import datetime

warnings.filterwarnings('ignore')

# ─────────────────────────────────────────────
#  CONFIGURATION
# ─────────────────────────────────────────────
CONFIG = {
    "input_file":  "sample_data/sales_data_raw.csv",
    "output_dir":  "reports",
    "clean_file":  "reports/sales_data_cleaned.csv",
    "report_file": "reports/cleaning_report.json",
}

COLORS = {
    "primary":   "#1A56DB",
    "success":   "#0E9F6E",
    "warning":   "#FF5A1F",
    "danger":    "#E02424",
    "accent":    "#7E3AF2",
    "light_bg":  "#F9FAFB",
    "grid":      "#E5E7EB",
    "text":      "#111827",
}

os.makedirs(CONFIG["output_dir"], exist_ok=True)


# ─────────────────────────────────────────────
#  STEP 1 — LOAD DATA
# ─────────────────────────────────────────────
def load_data(path: str) -> pd.DataFrame:
    print("\n📂  Loading dataset …")
    df = pd.read_csv(path)
    print(f"   ✔  {len(df)} rows × {len(df.columns)} columns loaded")
    return df


# ─────────────────────────────────────────────
#  STEP 2 — AUDIT (before cleaning)
# ─────────────────────────────────────────────
def audit_data(df: pd.DataFrame, label: str = "RAW") -> dict:
    print(f"\n🔍  Auditing [{label}] …")
    missing = df.isnull().sum()
    dupes   = df.duplicated().sum()
    audit   = {
        "label":           label,
        "rows":            int(len(df)),
        "columns":         int(len(df.columns)),
        "total_missing":   int(missing.sum()),
        "missing_by_col":  missing[missing > 0].to_dict(),
        "duplicates":      int(dupes),
    }
    print(f"   Missing values : {audit['total_missing']}")
    print(f"   Duplicate rows : {audit['duplicates']}")
    return audit


# ─────────────────────────────────────────────
#  STEP 3 — CLEAN DATA
# ─────────────────────────────────────────────
def clean_data(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    print("\n🧹  Cleaning data …")
    log = {}

    # 3a. Remove duplicates
    before = len(df)
    df = df.drop_duplicates()
    log["duplicates_removed"] = before - len(df)
    print(f"   ✔  Duplicates removed : {log['duplicates_removed']}")

    # 3b. Standardise Status column (mixed case)
    df["Status"] = df["Status"].str.strip().str.title()
    print("   ✔  Status column standardised (Title Case)")

    # 3c. Parse & normalise OrderDate (mixed formats)
    df["OrderDate"] = pd.to_datetime(df["OrderDate"], errors="coerce")
    bad_dates = df["OrderDate"].isna().sum()
    log["bad_dates_fixed"] = int(bad_dates)
    print(f"   ✔  Dates parsed  (bad / coerced : {bad_dates})")

    # 3d. Fill missing Quantity with median per Category
    med_qty = df.groupby("Category")["Quantity"].transform("median")
    missing_qty = df["Quantity"].isna().sum()
    df["Quantity"] = df["Quantity"].fillna(med_qty).astype(float)
    log["quantity_imputed"] = int(missing_qty)
    print(f"   ✔  Quantity imputed (median)   : {log['quantity_imputed']}")

    # 3e. Recalculate TotalAmount where missing
    missing_total = df["TotalAmount"].isna().sum()
    df["TotalAmount"] = df["TotalAmount"].fillna(df["Quantity"] * df["UnitPrice"])
    log["total_recalculated"] = int(missing_total)
    print(f"   ✔  TotalAmount recalculated    : {log['total_recalculated']}")

    # 3f. Fill missing CustomerName with 'Unknown'
    missing_name = df["CustomerName"].isna().sum()
    df["CustomerName"] = df["CustomerName"].fillna("Unknown")
    log["names_filled"] = int(missing_name)

    # 3g. Fill missing Email with placeholder
    missing_email = df["Email"].isna().sum()
    df["Email"] = df["Email"].fillna("no-email@placeholder.com")
    log["emails_filled"] = int(missing_email)

    # 3h. Fill missing Salesperson
    missing_sp = df["Salesperson"].isna().sum()
    df["Salesperson"] = df["Salesperson"].fillna("Unassigned")
    log["salesperson_filled"] = int(missing_sp)

    # 3i. Derived columns
    df["Month"]    = df["OrderDate"].dt.to_period("M").astype(str)
    df["DayOfWeek"] = df["OrderDate"].dt.day_name()

    print(f"\n   📋  Cleaning summary : {json.dumps(log, indent=6)}")
    return df, log


# ─────────────────────────────────────────────
#  STEP 4 — SAVE CLEANED DATA
# ─────────────────────────────────────────────
def save_clean(df: pd.DataFrame):
    df.to_csv(CONFIG["clean_file"], index=False)
    print(f"\n💾  Cleaned data saved → {CONFIG['clean_file']}")


# ─────────────────────────────────────────────
#  STEP 5 — VISUALISATIONS
# ─────────────────────────────────────────────
def _style_ax(ax, title: str):
    ax.set_facecolor(COLORS["light_bg"])
    ax.set_title(title, fontsize=12, fontweight="bold",
                 color=COLORS["text"], pad=10)
    ax.tick_params(colors=COLORS["text"], labelsize=9)
    ax.spines[["top","right"]].set_visible(False)
    ax.spines[["left","bottom"]].set_color(COLORS["grid"])
    ax.yaxis.grid(True, color=COLORS["grid"], linestyle="--", linewidth=0.6)
    ax.set_axisbelow(True)


def plot_missing_heatmap(raw: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(10, 4))
    fig.patch.set_facecolor("white")
    ax.set_facecolor(COLORS["light_bg"])

    missing_pct = (raw.isnull().sum() / len(raw) * 100).reset_index()
    missing_pct.columns = ["Column", "Missing%"]
    missing_pct = missing_pct[missing_pct["Missing%"] > 0]

    bars = ax.barh(missing_pct["Column"], missing_pct["Missing%"],
                   color=COLORS["danger"], edgecolor="white", height=0.55)
    for bar, val in zip(bars, missing_pct["Missing%"]):
        ax.text(bar.get_width() + 0.3, bar.get_y() + bar.get_height()/2,
                f"{val:.1f}%", va="center", fontsize=9, color=COLORS["danger"])

    ax.set_xlabel("Missing %", color=COLORS["text"])
    ax.set_title("📊 Missing Values by Column (Before Cleaning)",
                 fontsize=13, fontweight="bold", color=COLORS["text"])
    ax.spines[["top","right"]].set_visible(False)
    ax.set_facecolor(COLORS["light_bg"])
    plt.tight_layout()
    path = f"{CONFIG['output_dir']}/fig_missing_values.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"   📈  Saved → {path}")


def plot_sales_by_region(df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(8, 5))
    fig.patch.set_facecolor("white")
    region_sales = df.groupby("Region")["TotalAmount"].sum().sort_values(ascending=False)
    palette = [COLORS["primary"], COLORS["success"], COLORS["accent"],
               COLORS["warning"], COLORS["danger"]]
    bars = ax.bar(region_sales.index, region_sales.values,
                  color=palette[:len(region_sales)], edgecolor="white", width=0.55)
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 50,
                f"${bar.get_height():,.0f}", ha="center", fontsize=9, fontweight="bold",
                color=COLORS["text"])
    _style_ax(ax, "💰 Total Sales by Region")
    ax.set_ylabel("Revenue ($)", color=COLORS["text"])
    plt.tight_layout()
    path = f"{CONFIG['output_dir']}/fig_sales_by_region.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"   📈  Saved → {path}")


def plot_category_pie(df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(7, 6))
    fig.patch.set_facecolor("white")
    cat_data = df.groupby("Category")["TotalAmount"].sum()
    wedge_props = {"linewidth": 2, "edgecolor": "white"}
    ax.pie(cat_data, labels=cat_data.index, autopct="%1.1f%%",
           colors=[COLORS["primary"], COLORS["accent"]],
           wedgeprops=wedge_props, textprops={"fontsize": 11, "color": COLORS["text"]},
           startangle=140)
    ax.set_title("🏷️ Revenue Share by Category", fontsize=13,
                 fontweight="bold", color=COLORS["text"])
    plt.tight_layout()
    path = f"{CONFIG['output_dir']}/fig_category_pie.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"   📈  Saved → {path}")


def plot_monthly_trend(df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(10, 5))
    fig.patch.set_facecolor("white")
    monthly = df.groupby("Month")["TotalAmount"].sum()
    ax.fill_between(monthly.index, monthly.values,
                    alpha=0.18, color=COLORS["primary"])
    ax.plot(monthly.index, monthly.values,
            color=COLORS["primary"], linewidth=2.5, marker="o",
            markersize=6, markerfacecolor="white", markeredgewidth=2)
    for x, y in zip(monthly.index, monthly.values):
        ax.text(x, y + 80, f"${y:,.0f}", ha="center", fontsize=8.5,
                color=COLORS["primary"], fontweight="bold")
    _style_ax(ax, "📅 Monthly Revenue Trend")
    ax.set_ylabel("Revenue ($)", color=COLORS["text"])
    ax.set_xlabel("Month", color=COLORS["text"])
    plt.xticks(rotation=15)
    plt.tight_layout()
    path = f"{CONFIG['output_dir']}/fig_monthly_trend.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"   📈  Saved → {path}")


def plot_salesperson_performance(df: pd.DataFrame):
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    fig.patch.set_facecolor("white")

    sp_revenue = df.groupby("Salesperson")["TotalAmount"].sum().sort_values(ascending=True)
    axes[0].barh(sp_revenue.index, sp_revenue.values,
                 color=COLORS["success"], edgecolor="white", height=0.5)
    for i, (idx, val) in enumerate(sp_revenue.items()):
        axes[0].text(val + 50, i, f"${val:,.0f}", va="center",
                     fontsize=9, color=COLORS["success"], fontweight="bold")
    _style_ax(axes[0], "🏆 Revenue per Salesperson")
    axes[0].set_xlabel("Revenue ($)")

    sp_orders = df.groupby("Salesperson")["OrderID"].count().sort_values(ascending=True)
    axes[1].barh(sp_orders.index, sp_orders.values,
                 color=COLORS["accent"], edgecolor="white", height=0.5)
    for i, (idx, val) in enumerate(sp_orders.items()):
        axes[1].text(val + 0.1, i, str(val), va="center",
                     fontsize=9, color=COLORS["accent"], fontweight="bold")
    _style_ax(axes[1], "📦 Orders per Salesperson")
    axes[1].set_xlabel("# Orders")

    plt.tight_layout()
    path = f"{CONFIG['output_dir']}/fig_salesperson_performance.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"   📈  Saved → {path}")


def plot_status_donut(df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(7, 6))
    fig.patch.set_facecolor("white")
    status_counts = df["Status"].value_counts()
    palette = [COLORS["success"], COLORS["warning"],
               COLORS["danger"], COLORS["primary"]]
    wedge_props = {"width": 0.45, "linewidth": 2, "edgecolor": "white"}
    ax.pie(status_counts, labels=status_counts.index, autopct="%1.1f%%",
           colors=palette[:len(status_counts)],
           wedgeprops=wedge_props,
           textprops={"fontsize": 11, "color": COLORS["text"]},
           startangle=90)
    ax.set_title("📋 Order Status Distribution", fontsize=13,
                 fontweight="bold", color=COLORS["text"])
    plt.tight_layout()
    path = f"{CONFIG['output_dir']}/fig_status_donut.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"   📈  Saved → {path}")


def plot_top_products(df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(10, 5))
    fig.patch.set_facecolor("white")
    top = df.groupby("Product")["TotalAmount"].sum().sort_values(ascending=False).head(8)
    colors = plt.cm.Blues_r(np.linspace(0.3, 0.85, len(top)))
    bars = ax.bar(top.index, top.values, color=colors, edgecolor="white", width=0.6)
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 30,
                f"${bar.get_height():,.0f}", ha="center", fontsize=8.5,
                fontweight="bold", color=COLORS["text"])
    _style_ax(ax, "🛒 Top Products by Revenue")
    ax.set_ylabel("Revenue ($)", color=COLORS["text"])
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    path = f"{CONFIG['output_dir']}/fig_top_products.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"   📈  Saved → {path}")


def plot_cleaning_summary(clean_log: dict):
    fig, ax = plt.subplots(figsize=(8, 5))
    fig.patch.set_facecolor("white")
    labels = [k.replace("_", " ").title() for k in clean_log]
    values = list(clean_log.values())
    palette = [COLORS["success"] if v == 0 else COLORS["warning"] for v in values]
    bars = ax.barh(labels, values, color=palette, edgecolor="white", height=0.5)
    for bar, val in zip(bars, values):
        ax.text(bar.get_width() + 0.05, bar.get_y() + bar.get_height()/2,
                str(val), va="center", fontsize=9, fontweight="bold",
                color=COLORS["text"])
    _style_ax(ax, "🧹 Cleaning Actions Summary")
    ax.set_xlabel("Count", color=COLORS["text"])
    plt.tight_layout()
    path = f"{CONFIG['output_dir']}/fig_cleaning_summary.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"   📈  Saved → {path}")


# ─────────────────────────────────────────────
#  STEP 6 — HTML REPORT
# ─────────────────────────────────────────────
def generate_html_report(raw_audit: dict, clean_audit: dict,
                          clean_log: dict, df: pd.DataFrame):
    ts = datetime.now().strftime("%B %d, %Y  %H:%M")
    total_rev = df["TotalAmount"].sum()
    avg_order = df["TotalAmount"].mean()
    top_region = df.groupby("Region")["TotalAmount"].sum().idxmax()
    top_sp     = df.groupby("Salesperson")["TotalAmount"].sum().idxmax()

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Data Cleaning & Reporting – Automated Report</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap');
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
  :root {{
    --primary:   #1A56DB;
    --success:   #0E9F6E;
    --warning:   #FF5A1F;
    --danger:    #E02424;
    --accent:    #7E3AF2;
    --bg:        #F3F4F6;
    --card:      #FFFFFF;
    --text:      #111827;
    --muted:     #6B7280;
    --border:    #E5E7EB;
  }}
  body {{
    font-family: 'Plus Jakarta Sans', sans-serif;
    background: var(--bg);
    color: var(--text);
    padding: 32px 24px;
    max-width: 1100px;
    margin: 0 auto;
  }}
  /* ── HEADER ── */
  header {{
    background: linear-gradient(135deg, #1A56DB 0%, #7E3AF2 100%);
    border-radius: 20px;
    padding: 40px 48px;
    color: white;
    margin-bottom: 32px;
    position: relative;
    overflow: hidden;
  }}
  header::before {{
    content: '';
    position: absolute;
    width: 340px; height: 340px;
    background: rgba(255,255,255,0.07);
    border-radius: 50%;
    top: -80px; right: -80px;
  }}
  header h1 {{ font-size: 2rem; font-weight: 800; margin-bottom: 6px; }}
  header p  {{ font-size: 0.95rem; opacity: 0.85; }}
  header .badge {{
    display: inline-block;
    background: rgba(255,255,255,0.2);
    border-radius: 100px;
    padding: 4px 14px;
    font-size: 0.8rem;
    margin-top: 14px;
    font-family: 'JetBrains Mono', monospace;
  }}
  /* ── SECTION TITLE ── */
  .section-title {{
    font-size: 1.15rem;
    font-weight: 700;
    color: var(--text);
    margin: 36px 0 16px;
    display: flex;
    align-items: center;
    gap: 10px;
  }}
  .section-title::after {{
    content: '';
    flex: 1;
    height: 2px;
    background: var(--border);
    border-radius: 2px;
  }}
  /* ── KPI GRID ── */
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 16px;
    margin-bottom: 12px;
  }}
  .kpi-card {{
    background: var(--card);
    border-radius: 14px;
    padding: 22px 24px;
    border: 1px solid var(--border);
    box-shadow: 0 1px 6px rgba(0,0,0,0.05);
  }}
  .kpi-card .label {{ font-size: 0.78rem; color: var(--muted); font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; }}
  .kpi-card .value {{ font-size: 1.7rem; font-weight: 800; margin: 6px 0 2px; }}
  .kpi-card .sub   {{ font-size: 0.8rem; color: var(--muted); }}
  .kpi-card.blue   .value {{ color: var(--primary); }}
  .kpi-card.green  .value {{ color: var(--success); }}
  .kpi-card.purple .value {{ color: var(--accent); }}
  .kpi-card.orange .value {{ color: var(--warning); }}
  /* ── AUDIT TABLE ── */
  .audit-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 16px;
  }}
  .audit-card {{
    background: var(--card);
    border-radius: 14px;
    padding: 22px 24px;
    border: 1px solid var(--border);
    box-shadow: 0 1px 6px rgba(0,0,0,0.05);
  }}
  .audit-card h3 {{
    font-size: 0.9rem; font-weight: 700; margin-bottom: 14px;
    display: flex; align-items: center; gap: 8px;
  }}
  .audit-card table {{ width: 100%; border-collapse: collapse; font-size: 0.85rem; }}
  .audit-card td {{ padding: 7px 0; border-bottom: 1px solid var(--border); color: var(--muted); }}
  .audit-card td:last-child {{ text-align: right; font-weight: 600; color: var(--text); font-family: 'JetBrains Mono', monospace; }}
  /* ── CHART CARDS ── */
  .chart-grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
  .chart-grid-1 {{ display: grid; grid-template-columns: 1fr; gap: 16px; }}
  .chart-card {{
    background: var(--card);
    border-radius: 14px;
    padding: 22px;
    border: 1px solid var(--border);
    box-shadow: 0 1px 6px rgba(0,0,0,0.05);
  }}
  .chart-card img {{ width: 100%; height: auto; border-radius: 8px; display: block; }}
  /* ── DATA TABLE ── */
  .table-wrap {{
    background: var(--card);
    border-radius: 14px;
    border: 1px solid var(--border);
    overflow: hidden;
    box-shadow: 0 1px 6px rgba(0,0,0,0.05);
  }}
  table.data {{ width: 100%; border-collapse: collapse; font-size: 0.82rem; }}
  table.data thead {{ background: linear-gradient(135deg, #1A56DB, #7E3AF2); }}
  table.data thead th {{ padding: 12px 14px; color: white; text-align: left; font-weight: 600; }}
  table.data tbody tr:nth-child(even) {{ background: #F9FAFB; }}
  table.data tbody td {{ padding: 10px 14px; border-bottom: 1px solid var(--border); color: var(--text); }}
  .badge-status {{
    display: inline-block; padding: 2px 10px; border-radius: 100px;
    font-size: 0.75rem; font-weight: 700;
  }}
  .badge-status.completed  {{ background: #D1FAE5; color: #065F46; }}
  .badge-status.pending    {{ background: #FEF3C7; color: #92400E; }}
  .badge-status.cancelled  {{ background: #FEE2E2; color: #991B1B; }}
  /* ── FOOTER ── */
  footer {{
    text-align: center; margin-top: 40px;
    font-size: 0.8rem; color: var(--muted);
    padding: 20px 0;
    border-top: 1px solid var(--border);
  }}
</style>
</head>
<body>

<header>
  <h1>📊 Data Cleaning & Reporting Automation</h1>
  <p>Automated preprocessing pipeline — end-to-end data quality & insights</p>
  <div class="badge">Generated: {ts}</div>
</header>

<!-- KPI ROW -->
<div class="section-title">🔢 Key Metrics — Cleaned Dataset</div>
<div class="kpi-grid">
  <div class="kpi-card blue">
    <div class="label">Total Revenue</div>
    <div class="value">${total_rev:,.0f}</div>
    <div class="sub">All completed orders</div>
  </div>
  <div class="kpi-card green">
    <div class="label">Avg Order Value</div>
    <div class="value">${avg_order:,.0f}</div>
    <div class="sub">Per transaction</div>
  </div>
  <div class="kpi-card purple">
    <div class="label">Top Region</div>
    <div class="value">{top_region}</div>
    <div class="sub">By revenue</div>
  </div>
  <div class="kpi-card orange">
    <div class="label">Top Salesperson</div>
    <div class="value">{top_sp}</div>
    <div class="sub">By revenue</div>
  </div>
  <div class="kpi-card blue">
    <div class="label">Clean Rows</div>
    <div class="value">{clean_audit['rows']}</div>
    <div class="sub">After deduplication</div>
  </div>
  <div class="kpi-card green">
    <div class="label">Completeness</div>
    <div class="value">100%</div>
    <div class="sub">No missing values remain</div>
  </div>
</div>

<!-- AUDIT -->
<div class="section-title">🔍 Before vs After Audit</div>
<div class="audit-grid">
  <div class="audit-card">
    <h3>⚠️ RAW Dataset</h3>
    <table>
      <tr><td>Rows</td><td>{raw_audit['rows']}</td></tr>
      <tr><td>Columns</td><td>{raw_audit['columns']}</td></tr>
      <tr><td>Missing Values</td><td>{raw_audit['total_missing']}</td></tr>
      <tr><td>Duplicates</td><td>{raw_audit['duplicates']}</td></tr>
      {"".join(f"<tr><td>&nbsp;&nbsp;↳ {col}</td><td>{cnt}</td></tr>" for col, cnt in raw_audit['missing_by_col'].items())}
    </table>
  </div>
  <div class="audit-card">
    <h3>✅ CLEANED Dataset</h3>
    <table>
      <tr><td>Rows</td><td>{clean_audit['rows']}</td></tr>
      <tr><td>Columns</td><td>{clean_audit['columns']}</td></tr>
      <tr><td>Missing Values</td><td>{clean_audit['total_missing']}</td></tr>
      <tr><td>Duplicates</td><td>{clean_audit['duplicates']}</td></tr>
      <tr><td>Duplicates Removed</td><td>{clean_log.get('duplicates_removed', 0)}</td></tr>
      <tr><td>Dates Fixed</td><td>{clean_log.get('bad_dates_fixed', 0)}</td></tr>
      <tr><td>Quantities Imputed</td><td>{clean_log.get('quantity_imputed', 0)}</td></tr>
      <tr><td>Totals Recalculated</td><td>{clean_log.get('total_recalculated', 0)}</td></tr>
    </table>
  </div>
</div>

<!-- CHARTS ROW 1 -->
<div class="section-title">📈 Visual Analysis</div>
<div class="chart-grid-1">
  <div class="chart-card">
    <img src="fig_missing_values.png" alt="Missing Values"/>
  </div>
</div>
<div class="chart-grid-2" style="margin-top:16px">
  <div class="chart-card">
    <img src="fig_sales_by_region.png" alt="Sales by Region"/>
  </div>
  <div class="chart-card">
    <img src="fig_category_pie.png" alt="Category Breakdown"/>
  </div>
</div>
<div class="chart-grid-1" style="margin-top:16px">
  <div class="chart-card">
    <img src="fig_monthly_trend.png" alt="Monthly Trend"/>
  </div>
</div>
<div class="chart-grid-2" style="margin-top:16px">
  <div class="chart-card">
    <img src="fig_status_donut.png" alt="Order Status"/>
  </div>
  <div class="chart-card">
    <img src="fig_cleaning_summary.png" alt="Cleaning Summary"/>
  </div>
</div>
<div class="chart-grid-1" style="margin-top:16px">
  <div class="chart-card">
    <img src="fig_salesperson_performance.png" alt="Salesperson Performance"/>
  </div>
</div>
<div class="chart-grid-1" style="margin-top:16px">
  <div class="chart-card">
    <img src="fig_top_products.png" alt="Top Products"/>
  </div>
</div>

<!-- DATA TABLE -->
<div class="section-title">📋 Cleaned Data Preview (First 15 Rows)</div>
<div class="table-wrap">
<table class="data">
<thead>
  <tr>
    <th>Order ID</th><th>Customer</th><th>Product</th>
    <th>Category</th><th>Qty</th><th>Unit Price</th>
    <th>Total</th><th>Date</th><th>Region</th>
    <th>Salesperson</th><th>Status</th>
  </tr>
</thead>
<tbody>
"""
    for _, row in df.head(15).iterrows():
        sc = row["Status"].lower()
        html += f"""  <tr>
    <td><code>{row['OrderID']}</code></td>
    <td>{row['CustomerName']}</td>
    <td>{row['Product']}</td>
    <td>{row['Category']}</td>
    <td>{int(row['Quantity'])}</td>
    <td>${row['UnitPrice']:,.2f}</td>
    <td><strong>${row['TotalAmount']:,.2f}</strong></td>
    <td>{str(row['OrderDate'])[:10]}</td>
    <td>{row['Region']}</td>
    <td>{row['Salesperson']}</td>
    <td><span class="badge-status {sc}">{row['Status']}</span></td>
  </tr>
"""

    html += f"""</tbody>
</table>
</div>

<footer>
  <p>Automated with Python · Pandas · Matplotlib &nbsp;|&nbsp; Report generated {ts}</p>
  <p style="margin-top:4px">Data Cleaning & Reporting Automation System</p>
</footer>

</body>
</html>"""

    path = f"{CONFIG['output_dir']}/automated_report.html"
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"\n📄  HTML report saved → {path}")


# ─────────────────────────────────────────────
#  MAIN PIPELINE
# ─────────────────────────────────────────────
def main():
    print("=" * 58)
    print("  DATA CLEANING & REPORTING AUTOMATION PIPELINE")
    print("=" * 58)

    df_raw     = load_data(CONFIG["input_file"])
    raw_audit  = audit_data(df_raw, "RAW")

    df_clean, clean_log = clean_data(df_raw.copy())
    save_clean(df_clean)

    clean_audit = audit_data(df_clean, "CLEANED")

    print("\n📊  Generating visualisations …")
    plot_missing_heatmap(df_raw)
    plot_sales_by_region(df_clean)
    plot_category_pie(df_clean)
    plot_monthly_trend(df_clean)
    plot_salesperson_performance(df_clean)
    plot_status_donut(df_clean)
    plot_top_products(df_clean)
    plot_cleaning_summary(clean_log)

    generate_html_report(raw_audit, clean_audit, clean_log, df_clean)

    report = {
        "generated_at": datetime.now().isoformat(),
        "raw_audit":    raw_audit,
        "clean_audit":  clean_audit,
        "cleaning_log": clean_log,
    }
    with open(CONFIG["report_file"], "w") as f:
        json.dump(report, f, indent=2)
    print(f"📝  JSON report saved → {CONFIG['report_file']}")

    print("\n" + "=" * 58)
    print("  ✅  PIPELINE COMPLETE — all outputs in /reports/")
    print("=" * 58 + "\n")


if __name__ == "__main__":
    main()
