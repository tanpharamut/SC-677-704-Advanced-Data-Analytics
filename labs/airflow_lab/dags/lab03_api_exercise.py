"""
Lab 03 (Exercise): API Pipeline DAG
-----------------------------------
  1. เพิ่ม task fetch_todos ที่ดึง /todos?userId=1 นับ completed=True vs completed=False แล้ว push XCom key "todos_summary"
  2. เพิ่มสรุป todos completion rate ใน generate_report()
  3. Simulate error: Trigger ด้วย config {"simulate_error": true} เพื่อให้ fetch_posts เรียก URL ผิด แล้วดูการ retry
"""

from datetime import datetime, timedelta

import requests
from airflow import DAG

try:
    from airflow.providers.standard.operators.python import PythonOperator
    from airflow.providers.standard.operators.bash import BashOperator
except ImportError:
    from airflow.operators.python import PythonOperator
    from airflow.operators.bash import BashOperator

# API ทดสอบสาธารณะ — ไม่ต้อง key, ใช้งานฟรี
API_BASE = "https://jsonplaceholder.typicode.com"

default_args = {
    "owner": "sc677704",
    "depends_on_past": False,
    "retries": 2,                           # รันครั้งแรก + retry 2 ครั้ง = สูงสุด 3 ครั้ง
    "retry_delay": timedelta(minutes=1),
    "email_on_failure": False,
}


# ============================================================
# ฟังก์ชันช่วย: เรียก API พร้อม error handling
# ============================================================
def call_api(path, params=None):
    """เรียก GET แล้วคืน JSON ถ้าผิดพลาดให้ raise เพื่อให้ Airflow retry"""
    url = f"{API_BASE}{path}"
    print(f"[call_api] GET {url} params={params}")
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()         # raise ถ้า status เป็น 4xx/5xx
    except requests.exceptions.Timeout as e:
        raise RuntimeError("API timeout — Airflow จะ retry อัตโนมัติ") from e
    except requests.exceptions.HTTPError as e:
        raise RuntimeError(f"HTTP Error: {e}") from e
    return response.json()


# ============================================================
# Task 1: ดึงรายชื่อ Users
# ============================================================
def fetch_users(**context):
    """ดึง users ทั้งหมด แล้ว push เฉพาะ summary"""
    users = call_api("/users")
    print(f"[fetch_users] ดึงได้ {len(users)} users")

    users_summary = {"count": len(users), "names": [u["name"] for u in users]}
    context["ti"].xcom_push(key="users_summary", value=users_summary)
    context["ti"].xcom_push(key="user_ids", value=[u["id"] for u in users])


# ============================================================
# Task 2: ดึง Posts (+ แบบฝึกหัดข้อ 3)
# ============================================================
def fetch_posts(**context):
    """ดึง posts ของ users 3 คนแรก"""
    ti = context["ti"]

    # --------------------------------------------------------
    # แบบฝึกหัดข้อ 3: จำลอง error ด้วย URL ที่ไม่มีอยู่จริง (404)
    # --------------------------------------------------------
    path = "/posts"
    if context["params"]["simulate_error"]:
        path = "/posts_wrong_url"
        print(f"[fetch_posts] simulate_error=True (try_number={ti.try_number})")

    user_ids = ti.xcom_pull(task_ids="fetch_users", key="user_ids")
    all_posts = []
    for uid in user_ids[:3]:
        posts = call_api(path, params={"userId": uid})
        print(f"[fetch_posts] user {uid}: {len(posts)} posts")
        all_posts.extend(posts)

    posts_summary = [
        {"userId": p["userId"], "id": p["id"], "title": p["title"][:50]}
        for p in all_posts
    ]
    ti.xcom_push(key="posts_summary", value=posts_summary)
    ti.xcom_push(key="post_count", value=len(all_posts))


# ============================================================
# Task 3: ดึง Comments ของ Post แรก
# ============================================================
def fetch_comments(**context):
    """ดึง comments ของ post 1"""
    comments = call_api("/posts/1/comments")
    print(f"[fetch_comments] จำนวน comments: {len(comments)}")
    context["ti"].xcom_push(key="comment_count", value=len(comments))


# ============================================================
# แบบฝึกหัดข้อ 1: ดึง Todos แล้วนับ completed / pending
# ============================================================
def fetch_todos(**context):
    """ดึง todos ของ user 1 และนับสถานะ"""
    todos = call_api("/todos", params={"userId": 1})

    completed = sum(1 for t in todos if t["completed"])
    todos_summary = {
        "total": len(todos),
        "completed": completed,
        "pending": len(todos) - completed,
    }
    print(f"[fetch_todos] completed=True : {todos_summary['completed']}")
    print(f"[fetch_todos] completed=False: {todos_summary['pending']}")
    context["ti"].xcom_push(key="todos_summary", value=todos_summary)


# ============================================================
# Task 5: สรุปผลทั้งหมด (+ แบบฝึกหัดข้อ 2)
# ============================================================
def generate_report(**context):
    """รวบรวม XCom จากทุก task และสร้างรายงาน"""
    ti = context["ti"]

    users_summary = ti.xcom_pull(task_ids="fetch_users", key="users_summary")
    post_count = ti.xcom_pull(task_ids="fetch_posts", key="post_count")
    posts_summary = ti.xcom_pull(task_ids="fetch_posts", key="posts_summary")
    comment_count = ti.xcom_pull(task_ids="fetch_comments", key="comment_count")
    todos = ti.xcom_pull(task_ids="fetch_todos", key="todos_summary")

    # แบบฝึกหัดข้อ 2: completion rate = completed / total
    completion_rate = todos["completed"] / todos["total"] * 100 if todos["total"] else 0.0

    print("\n" + "=" * 55)
    print("   🌐 รายงานข้อมูลจาก JSONPlaceholder API")
    print("=" * 55)
    print(f"  Execution Date  : {context['ds']}")
    print(f"  Users ทั้งหมด   : {users_summary['count']} คน")
    print(f"  Posts (sample)  : {post_count} โพสต์")
    print(f"  Comments/Post1  : {comment_count} ความคิดเห็น")
    print(f"  Todos (user 1)  : {todos['completed']}/{todos['total']} เสร็จแล้ว")
    print(f"  Completion rate : {completion_rate:.1f}%")
    print("\n  📝 ตัวอย่าง Posts:")
    for p in posts_summary[:5]:
        print(f"    [{p['id']}] User{p['userId']}: {p['title']}")
    print("=" * 55)


# ============================================================
# สร้าง DAG
# ============================================================
with DAG(
    dag_id="lab03_api_exercise",
    description="Lab 03 (Exercise): เพิ่ม fetch_todos, completion rate และจำลอง error",
    default_args=default_args,
    start_date=datetime(2024, 1, 1),
    schedule="@daily",
    catchup=False,
    params={"simulate_error": False},       # แบบฝึกหัดข้อ 3: เปลี่ยนเป็น true ตอน Trigger
    tags=["lab", "api", "xcom", "exercise"],
) as dag:

    task_users = PythonOperator(
        task_id="fetch_users",
        python_callable=fetch_users,
    )

    task_posts = PythonOperator(
        task_id="fetch_posts",
        python_callable=fetch_posts,
    )

    task_comments = PythonOperator(
        task_id="fetch_comments",
        python_callable=fetch_comments,
    )

    # แบบฝึกหัดข้อ 1
    task_todos = PythonOperator(
        task_id="fetch_todos",
        python_callable=fetch_todos,
    )

    task_report = PythonOperator(
        task_id="generate_report",
        python_callable=generate_report,
    )

    task_done = BashOperator(
        task_id="done",
        bash_command='echo "Lab 03 Exercise Done! Date={{ ds }}"',
    )

    # fan-out: fetch_users → 3 tasks พร้อมกัน → generate_report → done
    task_users >> [task_posts, task_comments, task_todos] >> task_report >> task_done
