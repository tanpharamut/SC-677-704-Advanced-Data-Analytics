"""
fetch_todos.py — แบบฝึกหัด 5.1
ดึง /todos?userId={id} จาก JSONPlaceholder แล้ว print จำนวน completed vs pending

ทดสอบ: python3 scripts/fetch_todos.py --user-id 1
"""

import argparse

import requests

API_URL = "https://jsonplaceholder.typicode.com/todos"


def fetch_todos(user_id):
    """นับ todos ที่เสร็จแล้วและยังไม่เสร็จ"""
    response = requests.get(API_URL, params={"userId": user_id}, timeout=10)
    response.raise_for_status()
    todos = response.json()

    completed = sum(1 for t in todos if t["completed"])
    pending = len(todos) - completed
    print(f"[fetch_todos] user_id={user_id}, completed={completed}, pending={pending}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Count completed vs pending todos")
    parser.add_argument("--user-id", type=int, default=1)
    args = parser.parse_args()
    fetch_todos(args.user_id)
