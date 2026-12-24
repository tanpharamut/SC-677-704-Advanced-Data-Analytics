"""
fetch_api.py — แนวทางที่ 1: BashOperator + argparse
ดึง posts ของ user จาก JSONPlaceholder API แล้วบันทึกเป็น /tmp/posts_{user_id}.json

ทดสอบ: python3 scripts/fetch_api.py --user-id 1 --date 2024-01-15
"""

import argparse
import json

import requests

API_URL = "https://jsonplaceholder.typicode.com/posts"


def fetch_user_posts(user_id, date):
    """ดึง posts แล้วเขียนไฟล์ให้ task ถัดไปอ่าน"""
    response = requests.get(API_URL, params={"userId": user_id}, timeout=10)
    response.raise_for_status()
    posts = response.json()
    print(f"[fetch_api] user_id={user_id}, date={date}, posts={len(posts)}")

    output_path = f"/tmp/posts_{user_id}.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(posts, f)
    print(f"[fetch_api] บันทึกที่ {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch posts by user id")
    parser.add_argument("--user-id", type=int, default=1)
    parser.add_argument("--date", default="2024-01-01")
    args = parser.parse_args()
    fetch_user_posts(args.user_id, args.date)
