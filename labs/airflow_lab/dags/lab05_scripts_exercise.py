"""
Lab 05 (Exercise): External Scripts + Branching
-----------------------------------------------
เรียก script ดึงข้อมูล API ตามใบงานข้อ 6.2–6.3 พร้อมแบบฝึกหัด
  5.1 fetch_todos_bash : BashOperator เรียก scripts/fetch_todos.py
  5.2 log_count        : pull "post_count" แล้ว print จำนวน posts
  5.3 branch_by_count  : BranchPythonOperator เลือก many_posts (>= 10) หรือ few_posts (< 10)

Trigger ด้วย config {"user_id": 1, "top_n": 5}
  - user_id 1–10 มีคนละ 10 posts → ไปทาง many_posts
  - user_id 11 ไม่มีอยู่จริง ได้ 0 posts → ไปทาง few_posts
"""

import sys
from datetime import datetime, timedelta
from pathlib import Path

from airflow import DAG

try:
    from airflow.providers.standard.operators.python import BranchPythonOperator, PythonOperator
    from airflow.providers.standard.operators.bash import BashOperator
except ImportError:
    from airflow.operators.python import BranchPythonOperator, PythonOperator
    from airflow.operators.bash import BashOperator

# เพิ่ม path เพื่อ import function จาก folder scripts/
SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
from analyze_data import analyze_posts

default_args = {
    "owner": "sc677704",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=1),
    "email_on_failure": False,
}


# ============================================================
# แบบฝึกหัด 5.2: แสดงจำนวน posts จาก XCom
# ============================================================
def log_count(**context):
    count = context["ti"].xcom_pull(task_ids="analyze_python", key="post_count")
    print(f"User มี {count} posts")


# ============================================================
# แบบฝึกหัด 5.3: เลือกเส้นทางตามจำนวน posts
# ============================================================
def choose_branch(**context):
    """return task_id ของ task ที่ต้องการให้รันต่อ อีกทางจะถูก skip"""
    count = context["ti"].xcom_pull(task_ids="analyze_python", key="post_count")
    chosen = "many_posts" if count >= 10 else "few_posts"
    print(f"[branch] post_count={count} → {chosen}")
    return chosen


# ============================================================
# สร้าง DAG
# ============================================================
with DAG(
    dag_id="lab05_scripts_exercise",
    description="Lab 05 (Exercise): external scripts, XCom หลาย key และ BranchPythonOperator",
    default_args=default_args,
    start_date=datetime(2024, 1, 1),
    schedule="@daily",
    catchup=False,
    params={"user_id": 1, "top_n": 5},
    tags=["lab", "scripts", "operator", "exercise"],
) as dag:

    # แนวทางที่ 1: BashOperator + argparse
    task_fetch = BashOperator(
        task_id="fetch_api_bash",
        bash_command=(
            f'python3 "{SCRIPTS_DIR}/fetch_api.py" '
            "--user-id {{ params.user_id }} --date {{ ds }}"
        ),
    )

    # แบบฝึกหัด 5.1
    task_todos = BashOperator(
        task_id="fetch_todos_bash",
        bash_command=f'python3 "{SCRIPTS_DIR}/fetch_todos.py" ' "--user-id {{ params.user_id }}",
    )

    # แนวทางที่ 2: PythonOperator + op_kwargs
    task_analyze = PythonOperator(
        task_id="analyze_python",
        python_callable=analyze_posts,
        op_kwargs={"user_id": "{{ params.user_id }}", "top_n": "{{ params.top_n }}"},
    )

    # แบบฝึกหัด 5.2
    task_log_count = PythonOperator(
        task_id="log_count",
        python_callable=log_count,
    )

    # แบบฝึกหัด 5.3
    task_branch = BranchPythonOperator(
        task_id="branch_by_count",
        python_callable=choose_branch,
    )

    task_many = BashOperator(
        task_id="many_posts",
        bash_command='echo "User {{ params.user_id }} มี posts ตั้งแต่ 10 ขึ้นไป"',
    )

    task_few = BashOperator(
        task_id="few_posts",
        bash_command='echo "User {{ params.user_id }} มี posts น้อยกว่า 10"',
    )

    task_fetch >> [task_analyze, task_todos]
    task_analyze >> [task_log_count, task_branch]
    task_branch >> [task_many, task_few]
