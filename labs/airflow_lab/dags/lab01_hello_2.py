"""
Lab 01: Hello Airflow DAG 2
------------------------
DAG แรกของเรา — 3 tasks แบบง่าย ๆ ด้วย BashOperator
นักศึกษาจะได้เรียนรู้: DAG definition, task dependencies, และ Scheduler
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator

# ============================================================
# Default Arguments — ใช้กับทุก task ใน DAG นี้
# ============================================================
default_args = {
    "owner": "sc677704",           # เจ้าของ DAG
    "depends_on_past": False,       # ไม่รอ run ก่อนหน้าสำเร็จ
    "retries": 1,                   # retry 1 ครั้งถ้าล้มเหลว
    "retry_delay": timedelta(minutes=5),
    "email_on_failure": False,
}

# ============================================================
# สร้าง DAG object
# ============================================================
with DAG(
    dag_id="lab01_hello_airflow_2",           # ชื่อ DAG (ต้อง unique)
    description="Lab 01: DAG แรกของฉัน",
    default_args=default_args,
    start_date=datetime(2024, 1, 1),        # วันเริ่มต้น
    schedule="@daily",                      # รันทุกวัน
    catchup=False,                          # ไม่ย้อนหลัง run เก่า
    tags=["lab", "beginner"],
) as dag:

    # ============================================================
    # Task 1: พิมพ์ข้อความต้อนรับ
    # ============================================================
    t1_greet = BashOperator(
        task_id="greet",
        bash_command='echo "สวัสดีครับ! ยินดีต้อนรับสู่ Apache Airflow"',
    )

    # ============================================================
    # Task 2: แสดงวันที่ปัจจุบัน (ใช้ Jinja template)
    # ============================================================
    t2_date = BashOperator(
        task_id="show_date",
        # {{ ds }} = execution date ในรูปแบบ YYYY-MM-DD
        bash_command='echo "Execution date: {{ ds }}" && date',
    )

    # ============================================================
    # Task 3: จบการทำงาน
    # ============================================================
    t3_done = BashOperator(
        task_id="done",
        bash_command='echo "Lab 01 เสร็จสมบูรณ์! ✓"',
    )

    # ============================================================
    # กำหนด dependencies: [t1_greet,t2_date] >> t3_done
    # หมายความว่า: t1 , t2 เสร็จก่อน → t3 ทำงาน
    # ============================================================
    [t1_greet,t2_date] >> t3_done
