#!/usr/bin/env python3
"""
检查题目的 duration 状态
"""
import sys
import os
import json
sys.path.insert(0, os.path.dirname(__file__))

from app.core.database import SessionLocal
from app.models.question import Question


def check_all_questions():
    """检查所有题目的 duration 状态"""
    db = SessionLocal()
    try:
        questions = db.query(Question).all()

        print(f"总共找到 {len(questions)} 个题目\n")

        type_names = {
            1: "imitation (模仿朗读)",
            2: "listening (听选信息)",
            3: "answering (回答问题)",
            4: "retelling (短文复述)"
        }

        for q in questions:
            type_name = type_names.get(q.question_type, f"unknown ({q.question_type})")

            # 检查是否有 duration
            has_duration = check_duration_in_json(q.content_json)

            status = "✅ 有 duration" if has_duration else "❌ 无 duration"
            print(f"ID {q.id}: {q.title[:30]} - {type_name} - {status}")

            # 如果没有 duration，显示 audio_url
            if not has_duration:
                audio_urls = extract_audio_urls(q.content_json)
                if audio_urls:
                    print(f"     Audio URLs: {audio_urls[:2]}...")  # 只显示前2个

    finally:
        db.close()


def check_duration_in_json(data, path=""):
    """递归检查 JSON 中是否有 duration 字段"""
    if isinstance(data, dict):
        if "duration" in data:
            return True
        for value in data.values():
            if check_duration_in_json(value, path):
                return True
    elif isinstance(data, list):
        for item in data:
            if check_duration_in_json(item, path):
                return True
    return False


def extract_audio_urls(data, urls=None):
    """提取所有 audio_url"""
    if urls is None:
        urls = []

    if isinstance(data, dict):
        if "audio_url" in data and data["audio_url"]:
            urls.append(data["audio_url"])
        for value in data.values():
            extract_audio_urls(value, urls)
    elif isinstance(data, list):
        for item in data:
            extract_audio_urls(item, urls)

    return urls


if __name__ == "__main__":
    check_all_questions()
