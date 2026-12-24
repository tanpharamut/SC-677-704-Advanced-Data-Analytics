"""
extract_data.py — Script ที่ใช้ argparse รับ parameter จาก command line
ตัวอย่าง: python3 extract_data.py --category Electronics --date 2024-01-01

เรียกจาก Airflow ด้วย BashOperator:
  bash_command="python3 ~/airflow_lab/scripts/extract_data.py --category {{ params.category }} --date {{ ds }}"
"""

import argparse
import os
import sys
import json
from pathlib import Path
import pandas as pd

DATA_PATH = Path(__file__).parent.parent / "data" / "sales_sample.csv"


def extract(category: str, date: str) -> dict:
    """กรองข้อมูลตาม category และบันทึกสรุปผล"""
    if not os.path.exists(DATA_PATH):
        print(f"[extract] ERROR: ไม่พบไฟล์ {DATA_PATH}", file=sys.stderr)
        sys.exit(1)

    df = pd.read_csv(DATA_PATH)

    # กรองตาม category
    if category != "ALL":
        df = df[df["category"] == category]

    result = {
        "category": category,
        "run_date": date,
        "rows": len(df),
        "total_amount": float(df["amount"].sum()),
        "total_qty": int(df["quantity"].sum()),
    }

    print(f"[extract] category={category}, date={date}")
    print(f"[extract] พบข้อมูล {result['rows']} แถว")
    print(f"[extract] ยอดรวม: {result['total_amount']:,.2f} บาท")
    print(f"[extract] RESULT_JSON={json.dumps(result)}")   # Airflow จะ capture output นี้

    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract sales data by category")
    parser.add_argument("--category", default="ALL", help="หมวดหมู่สินค้า เช่น Electronics")
    parser.add_argument("--date",     default="2024-01-01", help="วันที่รัน (YYYY-MM-DD)")
    args = parser.parse_args()

    extract(args.category, args.date)
