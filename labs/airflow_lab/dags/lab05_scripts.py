"""
Lab 05: การเรียก External Script จาก Airflow
----------------------------------------------
นักศึกษาจะได้เรียนรู้ 2 แนวทางหลักในการรัน script ภายนอก:

แนวทางที่ 1 — BashOperator + argparse (--param)
  ✓ เหมาะกับ script เดิมที่ใช้ command-line arguments อยู่แล้ว
  ✓ รัน script ในภาษาอะไรก็ได้ (Python, R, bash, ...)
  ✓ ใช้ Jinja template แทรกค่าไดนามิก เช่น {{ ds }}, {{ params.xxx }}

แนวทางที่ 2 — PythonOperator + import function + op_kwargs
  ✓ เหมาะกับ script ที่เขียนใหม่หรือ refactor ได้
  ✓ ส่ง parameter ตรง ๆ เหมือนเรียก Python function ปกติ
  ✓ รับ Airflow context ได้ผ่าน **context (execution date, XCom ฯลฯ)

Pipeline:
  [extract_bash] ──► [transform_python] ──► [report_bash]
        ↑                    ↑
  BashOperator          PythonOperator
  (argparse)            (op_kwargs)
"""

import sys
from pathlib import Path
import os
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator

# เพิ่ม path เพื่อ import script จาก folder scripts/
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
from transform_data import transform_and_rank   # import function โดยตรง


# ============================================================
# Default arguments
# ============================================================
default_args = {
    "owner": "sc677704",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
    "email_on_failure": False,
}


# ============================================================
# สร้าง DAG
# ============================================================
with DAG(
    dag_id="lab05_scripts",
    description="Lab 05: เรียก external script ด้วย BashOperator และ PythonOperator",
    default_args=default_args,
    start_date=datetime(2024, 1, 1),
    schedule="@daily",
    catchup=False,
    params={
        # ค่า default ที่ปรับได้ตอน Trigger DAG
        "category": "Electronics",
        "top_n": 5,
    },
    tags=["lab", "scripts", "operator"],
) as dag:

    # ──────────────────────────────────────────────────────────
    # Task 1: BashOperator เรียก extract_data.py ด้วย argparse
    #
    # {{ ds }}              → execution date เช่น 2024-01-15
    # {{ params.category }} → ค่าจาก params dict ด้านบน
    # ──────────────────────────────────────────────────────────
    task_extract = BashOperator(
        task_id="extract_bash",
        bash_command=(
            "python3 " + str(Path(__file__).parent.parent / "scripts" / "extract_data.py") + " "
            "--category {{ params.category }} "
            "--date {{ ds }}"
        ),
        # หมายเหตุ: ถ้า script อยู่ใน path อื่น เปลี่ยน path ตรงนี้
    )

    # ──────────────────────────────────────────────────────────
    # Task 2: PythonOperator import function จาก transform_data.py
    #
    # op_kwargs  → ส่งเป็น keyword arguments เข้า function โดยตรง
    # provide_context=True → function รับ **context ได้
    #   - context["ds"]  → execution date
    #   - context["ti"]  → TaskInstance (XCom push/pull)
    # ──────────────────────────────────────────────────────────
    task_transform = PythonOperator(
        task_id="transform_python",
        python_callable=transform_and_rank,
        op_kwargs={
            "top_n":    "{{ params.top_n | int }}",   # Jinja ใช้ได้ใน op_kwargs ด้วย
            "category": "{{ params.category }}",
        },
        provide_context=True,   # เปิดให้รับ **context (ds, ti, ฯลฯ)
    )

    # ──────────────────────────────────────────────────────────
    # Task 3: BashOperator สรุปผลจาก XCom ที่ task_transform push ไว้
    #
    # xcom_pull ใน Jinja template:
    #   {{ ti.xcom_pull(task_ids='transform_python', key='transform_result') }}
    # ──────────────────────────────────────────────────────────
    task_report = BashOperator(
        task_id="report_bash",
        bash_command=(
            "echo '=== Lab 05 Report ==='\n"
            "echo 'Execution date : {{ ds }}'\n"
            "echo 'Category       : {{ params.category }}'\n"
            "echo 'Top N          : {{ params.top_n }}'\n"
            "echo 'Transform done : {{ ti.xcom_pull(task_ids=\"transform_python\", key=\"transform_result\") != None }}'\n"
            "echo '====================='"
        ),
    )

    # ──────────────────────────────────────────────────────────
    # กำหนด pipeline
    # ──────────────────────────────────────────────────────────
    task_extract >> task_transform >> task_report
