"""
Lab 04 (Exercise): Scheduled Daily Report DAG
---------------------------------------------
  1. เปลี่ยน schedule ให้รันจันทร์–ศุกร์ 08:00 เวลาไทย (= 01:00 UTC)
  2. alert_on_failure สร้างไฟล์ alerts/fail_{{ds}}.txt บันทึก dag_id, task_id และ execution date
  3. เพิ่ม task export_csv ที่บันทึก KPIs เป็น report_{{ds_nodash}}.csv

ทดสอบ failure: Trigger ด้วย config {"data_file": "wrong.csv"} แทนการแก้ DATA_PATH ในโค้ด
"""

from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
from airflow import DAG

try:
    from airflow.providers.standard.operators.python import PythonOperator
except ImportError:
    from airflow.operators.python import PythonOperator

# ============================================================
# กำหนด paths
# ============================================================
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
ALERT_DIR = BASE_DIR / "alerts"
# แยกโฟลเดอร์ เพราะ Lab 02 ใช้ชื่อ reports/report_{{ds_nodash}}.csv ไปแล้ว ถ้าใช้ที่เดียวกันจะเขียนทับกัน
REPORT_DIR = BASE_DIR / "reports" / "lab04"

# ใบงานใช้ 5 นาที แต่รวม backoff แล้วต้องรออย่างน้อย 35 นาทีกว่าจะเห็น alert
# ที่นี่ลดเหลือ 10 วินาทีเพื่อให้ทดสอบ failure ได้เร็ว (ค่าจริงใช้ timedelta(minutes=5))
RETRY_DELAY = timedelta(seconds=10)


# ============================================================
# แบบฝึกหัดข้อ 2: Callback เมื่อ task ล้มเหลวครบทุก retry
# ============================================================
def alert_on_failure(context):
    """สร้างไฟล์ alerts/fail_{{ds}}.txt"""
    ti = context["task_instance"]
    ds = context.get("ds", "unknown")

    ALERT_DIR.mkdir(parents=True, exist_ok=True)
    alert_path = ALERT_DIR / f"fail_{ds}.txt"
    alert_path.write_text(
        f"dag_id         : {ti.dag_id}\n"
        f"task_id        : {ti.task_id}\n"
        f"execution_date : {ds}\n"
        f"run_id         : {context.get('run_id')}\n"
        f"try_number     : {ti.try_number}\n"
        f"error          : {context.get('exception')}\n",
        encoding="utf-8",
    )
    print(f"[ALERT] DAG={ti.dag_id} Task={ti.task_id} ล้มเหลวถาวร! บันทึกที่ {alert_path}")


def log_retry(context):
    """เรียกทุกครั้งที่ task ล้มแต่ยังมี retry เหลือ"""
    ti = context["task_instance"]
    print(f"[RETRY] Task '{ti.task_id}' ครั้งที่ {ti.try_number} ล้มเหลว กำลังรอ retry...")


default_args = {
    "owner": "sc677704",
    "depends_on_past": False,
    "retries": 3,                               # รัน 1 + 3 = 4 ครั้ง ก่อนเรียก alert_on_failure
    "retry_delay": RETRY_DELAY,
    "retry_exponential_backoff": True,          # ระยะรอเพิ่มเป็นเท่าตัวทุกครั้ง
    "max_retry_delay": timedelta(minutes=30),
    "execution_timeout": timedelta(minutes=30),
    "email_on_failure": False,
    "on_failure_callback": alert_on_failure,
    "on_retry_callback": log_retry,
}


def load_data(context):
    """อ่านไฟล์ข้อมูลตาม params.data_file ถ้าไม่พบให้ raise เพื่อให้เกิด retry"""
    data_path = DATA_DIR / context["params"]["data_file"]
    if not data_path.exists():
        raise FileNotFoundError(f"ไม่พบไฟล์: {data_path}")
    return pd.read_csv(data_path)


# ============================================================
# Task 1: ตรวจสอบข้อมูล
# ============================================================
def prepare_data(**context):
    """โหลดและตรวจสอบข้อมูล"""
    print(f"[prepare] เตรียมรายงานสำหรับวันที่: {context['ds']}")
    df = load_data(context)
    print(f"[prepare] โหลดข้อมูลสำเร็จ: {len(df)} แถว")
    context["ti"].xcom_push(key="row_count", value=len(df))


# ============================================================
# Task 2: คำนวณ KPIs
# ============================================================
def calculate_kpis(**context):
    """คำนวณ Key Performance Indicators"""
    df = load_data(context)
    by_category = df.groupby("category")["amount"].sum()

    kpis = {
        "total_revenue": float(df["amount"].sum()),
        "total_orders": len(df),
        "avg_order_value": float(df["amount"].mean()),
        "total_items_sold": int(df["quantity"].sum()),
        "top_category": str(by_category.idxmax()),
        "top_category_revenue": float(by_category.max()),
    }
    print(f"[kpi] {kpis}")
    context["ti"].xcom_push(key="kpis", value=kpis)


# ============================================================
# Task 3: สร้างไฟล์รายงาน .txt
# ============================================================
def generate_report(**context):
    """เขียนรายงานประจำวันเป็นไฟล์ข้อความ"""
    ti = context["ti"]
    kpis = ti.xcom_pull(task_ids="calculate_kpis", key="kpis")
    row_count = ti.xcom_pull(task_ids="prepare_data", key="row_count")

    content = (
        f"รายงานยอดขายประจำวัน {context['ds']}\n"
        f"{'=' * 45}\n"
        f"แถวข้อมูล          : {row_count}\n"
        f"รายได้รวม          : {kpis['total_revenue']:,.2f} บาท\n"
        f"จำนวน Orders       : {kpis['total_orders']:,} รายการ\n"
        f"มูลค่าเฉลี่ย/Order : {kpis['avg_order_value']:,.2f} บาท\n"
        f"สินค้าที่ขายได้    : {kpis['total_items_sold']:,} ชิ้น\n"
        f"หมวดยอดนิยม        : {kpis['top_category']} ({kpis['top_category_revenue']:,.2f} บาท)\n"
    )

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    report_path = REPORT_DIR / f"daily_report_{context['ds']}.txt"
    report_path.write_text(content, encoding="utf-8")
    print(content)
    print(f"[report] บันทึกรายงานที่: {report_path}")


# ============================================================
# แบบฝึกหัดข้อ 3: บันทึก KPIs เป็น CSV
# ============================================================
def export_csv(output_filename, **context):
    """Pull KPIs จาก XCom แล้วบันทึกเป็น report_{{ds_nodash}}.csv"""
    kpis = context["ti"].xcom_pull(task_ids="calculate_kpis", key="kpis")

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = REPORT_DIR / output_filename
    pd.DataFrame(kpis.items(), columns=["kpi", "value"]).to_csv(
        output_path, index=False, encoding="utf-8-sig"
    )
    print(f"[export_csv] บันทึก {len(kpis)} KPIs ที่: {output_path}")
    return str(output_path)


# ============================================================
# สร้าง DAG
# ============================================================
with DAG(
    dag_id="lab04_report_exercise",
    description="Lab 04 (Exercise): schedule จ.–ศ. 08:00 ไทย, alert file และ CSV report",
    default_args=default_args,
    # start_date ไม่ระบุ timezone → DAG เป็น UTC จึงต้องแปลงเวลาใน cron เอง
    start_date=datetime(2024, 1, 1),
    # แบบฝึกหัดข้อ 1: 08:00 ไทย − 7 ชั่วโมง = 01:00 UTC (ยังเป็นวันเดียวกัน จ.–ศ. = 1-5)
    schedule="0 1 * * 1-5",
    catchup=False,
    params={"data_file": "sales_sample.csv"},   # เปลี่ยนเป็น wrong.csv เพื่อทดสอบ failure
    tags=["lab", "report", "scheduled", "exercise"],
) as dag:

    task_prepare = PythonOperator(
        task_id="prepare_data",
        python_callable=prepare_data,
    )

    task_kpi = PythonOperator(
        task_id="calculate_kpis",
        python_callable=calculate_kpis,
    )

    task_report = PythonOperator(
        task_id="generate_report",
        python_callable=generate_report,
    )

    # แบบฝึกหัดข้อ 3
    task_export = PythonOperator(
        task_id="export_csv",
        python_callable=export_csv,
        op_kwargs={"output_filename": "report_{{ ds_nodash }}.csv"},
    )

    task_prepare >> task_kpi >> [task_report, task_export]
