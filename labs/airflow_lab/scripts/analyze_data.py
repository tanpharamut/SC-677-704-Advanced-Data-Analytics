"""
analyze_data.py — แนวทางที่ 2: PythonOperator + op_kwargs
วิเคราะห์ posts ที่ fetch_api.py บันทึกไว้ แล้ว push XCom

ทดสอบ: python3 scripts/analyze_data.py   (ต้องรัน fetch_api.py ก่อน)
"""

import json


def analyze_posts(user_id=1, top_n=5, **context):
    """นับ posts และสรุป title"""
    user_id, top_n = int(user_id), int(top_n)   # ค่าจาก Jinja ใน op_kwargs เป็น string
    exec_date = context.get("ds", "N/A")

    with open(f"/tmp/posts_{user_id}.json", encoding="utf-8") as f:
        posts = json.load(f)

    result = {
        "user_id": user_id,
        "total_posts": len(posts),
        "exec_date": exec_date,
        "titles": [p["title"][:40] for p in posts[:top_n]],
    }

    # แบบฝึกหัด 5.2: push แยก 2 key
    if "ti" in context:
        context["ti"].xcom_push(key="analysis_result", value=result)
        context["ti"].xcom_push(key="post_count", value=len(posts))

    print(f"[analyze] user={user_id}, posts={len(posts)}, date={exec_date}")
    for i, title in enumerate(result["titles"], 1):
        print(f"  {i}. {title}")
    return result


if __name__ == "__main__":
    analyze_posts(user_id=1, top_n=3)
