#!/usr/bin/env python3
"""
run_all.py — Single entry point for the full automation pipeline.
Run this file to execute all steps in sequence:
  1. Data cleaning pipeline  (Python + Matplotlib)
  2. Excel report generation (openpyxl)
"""

import subprocess
import sys
import os

def run(script: str):
    print(f"\n{'='*55}")
    print(f"  ▶  Running: {script}")
    print(f"{'='*55}")
    result = subprocess.run([sys.executable, script], capture_output=False)
    if result.returncode != 0:
        print(f"  ✗  {script} failed with code {result.returncode}")
        sys.exit(1)

if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    run("python_scripts/data_cleaning_pipeline.py")
    run("python_scripts/excel_report_generator.py")
    print("\n" + "="*55)
    print("  🎉  ALL DONE — outputs in /reports/")
    print("  📄  Open reports/automated_report.html in a browser")
    print("  📊  Open reports/sales_analysis_report.xlsx in Excel")
    print("="*55 + "\n")
