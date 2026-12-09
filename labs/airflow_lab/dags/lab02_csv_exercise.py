"""
Lab 02 (Exercise): CSV Processing DAG
-------------------------------------
  1. วิเคราะห์ยอดขายรายวัน (groupby("date")) ใน filter_and_analyze() แล้ว push XCom key "daily_sales"
  2. เพิ่ม task ชื่อ save_report ที่ pull XCom จาก filter_analyze และบันทึก Electronics data เป็นไฟล์ report_{{ds_nodash}}.csv
  3. Push ชื่อสินค้า top-1 (amount สูงสุด) จาก filter_analyze แล้ว pull มาแสดงใน summarize ว่า "สินค้าขายดีสุด: ..."
"""

import os
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd
from airflow import DAG

try:
    from airflow.providers.standard.operators.python import PythonOperator
    from airflow.providers.standard.operators.bash import BashOperator
except ImportError:
    from airflow.operators.python import PythonOperator
    from airflow.operators.bash import BashOperator

# ============================================================
# กำหนด path ของไฟล์ข้อมูลและโฟลเดอร์เก็บรายงาน
# ============================================================
BASE_DIR = Path(__file__).parent.parent
DATA_PATH = BASE_DIR / "data" / "sales_sample.csv"
REPORT_DIR = BASE_DIR / "reports"

default_args = {
    "owner": "sc677704",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
    "email_on_failure": False,
}


# ============================================================
# ฟังก์ชัน: อ่านและตรวจสอบข้อมูล
# ============================================================
def read_and_validate(**context):
    """อ่าน CSV และตรวจสอบความถูกต้องของข้อมูล"""
    print(f"[Task 1] กำลังอ่านไฟล์: {DATA_PATH}")

    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(f"ไม่พบไฟล์: {DATA_PATH}")

    df = pd.read_csv(DATA_PATH)

    print(f"[Task 1] จำนวนแถว: {len(df)}")
    print(f"[Task 1] คอลัมน์: {list(df.columns)}")
    print(f"[Task 1] ตัวอย่างข้อมูล:\n{df.head()}")

    # ตรวจสอบ missing values
    missing = df.isnull().sum()
    print(f"[Task 1] Missing values:\n{missing}")

    # ส่งจำนวนแถวไปยัง task ถัดไปผ่าน XCom
    context["ti"].xcom_push(key="row_count", value=len(df))

    return "อ่านข้อมูลสำเร็จ"


# ============================================================
# ฟังก์ชัน: กรองและวิเคราะห์ข้อมูล (+ แบบฝึกหัดข้อ 1 และข้อ 3)
# ============================================================
def filter_and_analyze(**context):
    """กรองเฉพาะ Electronics, วิเคราะห์ยอดขายรายวัน และหาสินค้าขายดีสุด"""
    print("[Task 2] กำลังกรองข้อมูล Electronics...")

    df = pd.read_csv(DATA_PATH)
    ti = context["ti"]

    # กรองเฉพาะหมวด Electronics
    df_electronics = df[df["category"] == "Electronics"].copy()
    print(f"[Task 2] Electronics: {len(df_electronics)} รายการ")

    # คำนวณสถิติหมวด Electronics
    stats = {
        "total_revenue": float(df_electronics["amount"].sum()),
        "avg_price": float(df_electronics["amount"].mean()),
        "max_price": float(df_electronics["amount"].max()),
        "total_items": int(df_electronics["quantity"].sum()),
    }

    print(f"[Task 2] รายได้รวม Electronics: {stats['total_revenue']:,.2f} บาท")
    print(f"[Task 2] ราคาเฉลี่ย: {stats['avg_price']:,.2f} บาท")
    ti.xcom_push(key="electronics_stats", value=stats)

    # --------------------------------------------------------
    # แบบฝึกหัดข้อ 1: วิเคราะห์ยอดขายรายวัน (groupby("date"))
    # --------------------------------------------------------
    daily_sales = {
        str(date): float(total)
        for date, total in df.groupby("date")["amount"].sum().items()
    }
    print(f"[Task 2] ยอดขายรายวัน ({len(daily_sales)} วัน): {daily_sales}")
    ti.xcom_push(key="daily_sales", value=daily_sales)

    # --------------------------------------------------------
    # แบบฝึกหัดข้อ 3: หาชื่อสินค้า top-1 (amount สูงสุด)
    # --------------------------------------------------------
    top_row = df.loc[df["amount"].idxmax()]
    top_product = str(top_row["product"])
    print(
        f"[Task 2] สินค้าขายดีสุด: {top_product} "
        f"(amount = {float(top_row['amount']):,.2f} บาท)"
    )
    ti.xcom_push(key="top_product", value=top_product)


# ============================================================
# ฟังก์ชัน: สรุปผลรวม (+ แบบฝึกหัดข้อ 1 และข้อ 3)
# ============================================================
def summarize(**context):
    """สรุปผลการวิเคราะห์ทั้งหมด รวมถึงยอดขายรายวันและสินค้าขายดีสุด"""
    ti = context["ti"]

    # ดึงข้อมูลจาก task ก่อนหน้าผ่าน XCom
    row_count = ti.xcom_pull(task_ids="read_validate", key="row_count")
    stats = ti.xcom_pull(task_ids="filter_analyze", key="electronics_stats")
    daily_sales = ti.xcom_pull(task_ids="filter_analyze", key="daily_sales")
    top_product = ti.xcom_pull(task_ids="filter_analyze", key="top_product")

    df = pd.read_csv(DATA_PATH)

    print("\n" + "=" * 50)
    print("   📊 สรุปผลการวิเคราะห์ข้อมูลยอดขาย")
    print("=" * 50)
    print(f"  จำนวนข้อมูลทั้งหมด    : {row_count} แถว")
    print(f"  หมวดหมู่สินค้า        : {df['category'].nunique()} หมวด")
    print(f"  รายได้รวมทั้งหมด      : {df['amount'].sum():,.2f} บาท")
    print(f"  รายได้ Electronics    : {stats['total_revenue']:,.2f} บาท")
    print(f"  ราคาเฉลี่ย Electronics: {stats['avg_price']:,.2f} บาท")
    print(f"  สินค้าที่แพงที่สุด     : {stats['max_price']:,.2f} บาท")
    # แบบฝึกหัดข้อ 3: แสดงสินค้าขายดีสุดจาก XCom
    print(f"  สินค้าขายดีสุด: {top_product}")
    print("=" * 50)

    # สรุปยอดขายตามหมวด
    print("\n📦 ยอดขายแยกตามหมวดหมู่:")
    summary = df.groupby("category")["amount"].sum().sort_values(ascending=False)
    for cat, total in summary.items():
        print(f"  {cat:20s}: {total:>10,.2f} บาท")

    # แบบฝึกหัดข้อ 1: แสดงยอดขายรายวันจาก XCom
    print("\n📅 ยอดขายรายวัน (จาก XCom key 'daily_sales'):")
    for sale_date, total in sorted(daily_sales.items()):
        print(f"  {sale_date}: {total:>10,.2f} บาท")


# ============================================================
# แบบฝึกหัดข้อ 2: บันทึกรายงาน Electronics เป็น CSV
# ============================================================
def save_report(output_filename=None, **context):
    """Pull XCom จาก filter_analyze และบันทึกข้อมูล Electronics เป็น report_{{ds_nodash}}.csv"""
    ti = context["ti"]

    # ดึงผลวิเคราะห์จาก filter_analyze ผ่าน XCom
    stats = ti.xcom_pull(task_ids="filter_analyze", key="electronics_stats")
    top_product = ti.xcom_pull(task_ids="filter_analyze", key="top_product")

    if not output_filename:
        ds_nodash = context.get("ds_nodash", "unknown")
        output_filename = f"report_{ds_nodash}.csv"

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = REPORT_DIR / output_filename

    # อ่านข้อมูลและกรองเฉพาะ Electronics แล้วบันทึกเป็น CSV
    df = pd.read_csv(DATA_PATH)
    df_electronics = df[df["category"] == "Electronics"].copy()
    df_electronics.to_csv(output_path, index=False, encoding="utf-8-sig")

    print(f"[Task save_report] บันทึกไฟล์สำเร็จ: {output_path}")
    print(f"[Task save_report] จำนวนรายการ Electronics: {len(df_electronics)} แถว")
    print(f"[Task save_report] รายได้รวม Electronics (จาก XCom): {stats['total_revenue']:,.2f} บาท")
    print(f"[Task save_report] สินค้าขายดีสุด (จาก XCom): {top_product}")

    return str(output_path)


# ============================================================
# สร้าง DAG
# ============================================================
with DAG(
    dag_id="lab02_csv_exercise",
    description="Lab 02 (Exercise): อ่าน วิเคราะห์ และบันทึกรายงานข้อมูล CSV",
    default_args=default_args,
    start_date=datetime(2024, 1, 1),
    schedule="@daily",
    catchup=False,
    tags=["lab", "csv", "pandas", "exercise"],
) as dag:

    # Task 1: อ่านและตรวจสอบข้อมูล
    task_read = PythonOperator(
        task_id="read_validate",
        python_callable=read_and_validate,
    )

    # Task 2: กรอง วิเคราะห์รายวัน และหาสินค้าขายดีสุด
    task_filter = PythonOperator(
        task_id="filter_analyze",
        python_callable=filter_and_analyze,
    )

    # Task 3: สรุปผล
    task_summary = PythonOperator(
        task_id="summarize_results",
        python_callable=summarize,
    )

    # Task 4 (แบบฝึกหัดข้อ 2): บันทึก Electronics data เป็น report_{{ds_nodash}}.csv
    task_save_report = PythonOperator(
        task_id="save_report",
        python_callable=save_report,
        op_kwargs={"output_filename": "report_{{ ds_nodash }}.csv"},
    )

    # Task 5: บันทึกว่าเสร็จแล้ว
    task_done = BashOperator(
        task_id="done",
        bash_command='echo "Lab 02 Exercise เสร็จสมบูรณ์! Execution date: {{ ds }}"',
    )

    # กำหนด pipeline
    task_read >> task_filter >> task_summary >> task_save_report >> task_done
