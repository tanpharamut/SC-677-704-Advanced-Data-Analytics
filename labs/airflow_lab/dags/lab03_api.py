"""
Lab 03: API Pipeline DAG
------------------------
ดึงข้อมูลจาก REST API (JSONPlaceholder - ไม่ต้อง API key)
แล้วประมวลผลและส่งต่อผ่าน XCom
นักศึกษาจะได้เรียนรู้: HTTP requests, XCom, task branching
"""

import json
import requests
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator

# API ทดสอบสาธารณะ — ไม่ต้อง key, ใช้งานฟรี
API_BASE = "https://jsonplaceholder.typicode.com"

default_args = {
    "owner": "sc677704",
    "depends_on_past": False,
    "retries": 2,                           # retry 2 ครั้ง (เผื่อ network ไม่เสถียร)
    "retry_delay": timedelta(minutes=1),
    "email_on_failure": False,
}


# ============================================================
# Task 1: ดึงรายชื่อ Users จาก API
# ============================================================
def fetch_users(**context):
    """ดึงรายชื่อ users ทั้งหมดจาก API"""
    url = f"{API_BASE}/users"
    print(f"[fetch_users] กำลังเรียก API: {url}")

    response = requests.get(url, timeout=30)
    response.raise_for_status()             # raise exception ถ้า status != 200

    users = response.json()
    print(f"[fetch_users] ดึงได้ {len(users)} users")

    # แสดงข้อมูล 3 คนแรก
    for user in users[:3]:
        print(f"  - {user['id']}: {user['name']} ({user['email']})")

    # Push list ของ user IDs ไปยัง XCom
    user_ids = [u["id"] for u in users]
    context["ti"].xcom_push(key="user_ids", value=user_ids)
    context["ti"].xcom_push(key="user_count", value=len(users))

    # Push เฉพาะ summary (จำนวน + รายชื่อ) ตามใบงาน ไม่ push raw JSON ทั้งหมด
    users_summary = {"count": len(users), "names": [u["name"] for u in users]}
    context["ti"].xcom_push(key="users_summary", value=users_summary)

    return user_ids


# ============================================================
# Task 2: ดึง Posts ของแต่ละ User
# ============================================================
def fetch_posts(**context):
    """ดึง posts ของ users 3 คนแรก (ประหยัด API calls)"""
    ti = context["ti"]
    user_ids = ti.xcom_pull(task_ids="fetch_users", key="user_ids")

    # ดึงเฉพาะ 3 คนแรกเพื่อความเร็ว
    sample_ids = user_ids[:3]
    all_posts = []

    for uid in sample_ids:
        url = f"{API_BASE}/posts?userId={uid}"
        print(f"[fetch_posts] ดึง posts ของ user {uid}...")
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        posts = response.json()
        all_posts.extend(posts)
        print(f"  → user {uid}: {len(posts)} posts")

    print(f"[fetch_posts] รวม posts ทั้งหมด: {len(all_posts)}")

    # Push สรุปข้อมูล (ไม่ push ข้อมูลทั้งหมดเพราะ XCom มีขนาดจำกัด)
    posts_summary = [
        {
            "userId": p["userId"],
            "id": p["id"],
            "title": p["title"][:50],  # ตัดให้สั้น
        }
        for p in all_posts
    ]

    ti.xcom_push(key="posts_summary", value=posts_summary)
    ti.xcom_push(key="post_count", value=len(all_posts))


# ============================================================
# Task 3: ดึง Comments ของ Post แรก
# ============================================================
def fetch_comments(**context):
    """ดึง comments ของ post แรก เพื่อดูโครงสร้างข้อมูล"""
    url = f"{API_BASE}/posts/1/comments"
    print(f"[fetch_comments] ดึง comments จาก post 1...")

    response = requests.get(url, timeout=30)
    response.raise_for_status()

    comments = response.json()
    print(f"[fetch_comments] จำนวน comments: {len(comments)}")

    for c in comments[:2]:
        print(f"  - {c['name']}: {c['body'][:60]}...")

    context["ti"].xcom_push(key="comment_count", value=len(comments))


# ============================================================
# Task 4: สรุปผลทั้งหมด
# ============================================================
def generate_report(**context):
    """รวบรวมข้อมูลจากทุก task และสร้างรายงาน"""
    ti = context["ti"]

    user_count = ti.xcom_pull(task_ids="fetch_users", key="user_count")
    post_count = ti.xcom_pull(task_ids="fetch_posts", key="post_count")
    comment_count = ti.xcom_pull(task_ids="fetch_comments", key="comment_count")
    posts_summary = ti.xcom_pull(task_ids="fetch_posts", key="posts_summary")

    print("\n" + "=" * 55)
    print("   🌐 รายงานข้อมูลจาก JSONPlaceholder API")
    print("=" * 55)
    print(f"  Execution Date  : {context['ds']}")
    print(f"  Users ทั้งหมด   : {user_count} คน")
    print(f"  Posts (sample)  : {post_count} โพสต์")
    print(f"  Comments/Post1  : {comment_count} ความคิดเห็น")
    print("\n  📝 ตัวอย่าง Posts:")
    for p in (posts_summary or [])[:5]:
        print(f"    [{p['id']}] User{p['userId']}: {p['title']}")
    print("=" * 55)
    print("  Pipeline เสร็จสมบูรณ์ ✓")
    print("=" * 55)


# ============================================================
# สร้าง DAG
# ============================================================
with DAG(
    dag_id="lab03_api_pipeline",
    description="Lab 03: ดึงและประมวลผลข้อมูลจาก REST API",
    default_args=default_args,
    start_date=datetime(2024, 1, 1),
    schedule="@daily",
    catchup=False,
    tags=["lab", "api", "xcom"],
) as dag:

    # กำหนด tasks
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

    task_report = PythonOperator(
        task_id="generate_report",
        python_callable=generate_report,
    )

    task_done = BashOperator(
        task_id="done",
        bash_command='echo "Lab 03 Done! Date={{ ds }}"',
    )

    # Pipeline:
    # fetch_users → fetch_posts ↘
    #                            → generate_report → done
    # fetch_users → fetch_comments ↗
    task_users >> [task_posts, task_comments] >> task_report >> task_done
