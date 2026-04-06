#!/usr/bin/env python3
"""
批量修复缺失的 duration 字段
为所有题目的音频文件计算并添加 duration
"""
import sys
import os
import json
import tempfile
import requests
sys.path.insert(0, os.path.dirname(__file__))

from app.core.database import SessionLocal
from app.models.question import Question
from tinytag import TinyTag


def download_and_calculate_duration(audio_url: str) -> float:
    """下载音频文件并计算 duration"""
    try:
        # 跳过示例 URL 和无效 URL
        if "example.com" in audio_url or not audio_url.startswith("http"):
            print(f"     ⚠️  跳过示例/无效 URL: {audio_url}")
            return None

        # 下载音频文件
        response = requests.get(audio_url, timeout=10)
        if response.status_code != 200:
            print(f"     ⚠️  下载失败: {audio_url} (status: {response.status_code})")
            return None

        audio_data = response.content

        # 判断文件格式
        if audio_url.endswith(".mp3"):
            file_ext = "mp3"
        elif audio_url.endswith(".wav"):
            file_ext = "wav"
        elif audio_url.endswith(".flac"):
            file_ext = "flac"
        else:
            # 尝试从 Content-Type 判断
            content_type = response.headers.get("Content-Type", "")
            if "mpeg" in content_type or "mp3" in content_type:
                file_ext = "mp3"
            elif "wav" in content_type or "wave" in content_type:
                file_ext = "wav"
            else:
                file_ext = "mp3"  # 默认

        # 保存到临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix=f'.{file_ext}') as tmp_file:
            tmp_file.write(audio_data)
            tmp_file_path = tmp_file.name

        try:
            # 使用 TinyTag 读取 duration
            audio_tag = TinyTag.get(tmp_file_path)
            duration = audio_tag.duration

            if duration and duration > 0:
                print(f"     ✅ Duration: {duration:.2f}s")
                return round(duration, 2)
            else:
                print(f"     ⚠️  Duration 为 0 或 None")
                return None
        finally:
            os.unlink(tmp_file_path)

    except Exception as e:
        print(f"     ❌ 错误: {str(e)}")
        return None


def add_duration_to_json(data, audio_urls_with_duration):
    """递归地为 JSON 中的 audio_url 添加 duration"""
    if isinstance(data, dict):
        # 如果有 audio_url 但没有 duration，添加 duration
        if "audio_url" in data and data["audio_url"]:
            audio_url = data["audio_url"]
            if audio_url in audio_urls_with_duration and "duration" not in data:
                data["duration"] = audio_urls_with_duration[audio_url]

        # 递归处理嵌套结构
        for key, value in list(data.items()):
            data[key] = add_duration_to_json(value, audio_urls_with_duration)

    elif isinstance(data, list):
        for i, item in enumerate(data):
            data[i] = add_duration_to_json(item, audio_urls_with_duration)

    return data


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


def fix_question_durations():
    """为所有题目修复缺失的 duration"""
    db = SessionLocal()
    try:
        questions = db.query(Question).all()

        print(f"总共找到 {len(questions)} 个题目\n")

        type_names = {
            1: "imitation",
            2: "listening",
            3: "answering",
            4: "retelling"
        }

        fixed_count = 0
        skipped_count = 0

        for q in questions:
            type_name = type_names.get(q.question_type, f"unknown ({q.question_type})")

            # 检查是否已经有 duration
            has_duration = check_duration_in_json(q.content_json)

            if has_duration:
                print(f"ID {q.id}: {q.title[:40]} - {type_name}")
                print(f"     ✅ 已有 duration，跳过\n")
                skipped_count += 1
                continue

            # 提取所有 audio_url
            audio_urls = extract_audio_urls(q.content_json)

            if not audio_urls:
                print(f"ID {q.id}: {q.title[:40]} - {type_name}")
                print(f"     ⚠️  没有 audio_url，跳过\n")
                skipped_count += 1
                continue

            print(f"ID {q.id}: {q.title[:40]} - {type_name}")
            print(f"     📵 找到 {len(audio_urls)} 个音频文件")

            # 为每个 audio_url 计算 duration
            audio_urls_with_duration = {}
            for audio_url in audio_urls:
                print(f"     🌐 {audio_url[:60]}...")
                duration = download_and_calculate_duration(audio_url)
                if duration is not None:
                    audio_urls_with_duration[audio_url] = duration

            if not audio_urls_with_duration:
                print(f"     ⚠️  没有成功计算任何 duration，跳过\n")
                skipped_count += 1
                continue

            # 更新 content_json
            updated_content_json = add_duration_to_json(q.content_json, audio_urls_with_duration)

            # 保存到数据库
            q.content_json = updated_content_json
            db.commit()
            db.refresh(q)

            print(f"     ✅ 已更新并保存到数据库\n")
            fixed_count += 1

        print("=" * 60)
        print(f"✅ 修复完成！")
        print(f"   - 成功修复: {fixed_count} 个题目")
        print(f"   - 跳过: {skipped_count} 个题目")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ 错误: {str(e)}")
        import traceback
        traceback.print_exc()
        db.rollback()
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


if __name__ == "__main__":
    print("\n🔧 批量修复缺失的 Duration 字段")
    print("=" * 60)
    print("⚠️  注意：此脚本会修改数据库中的题目数据")
    print("⚠️  建议先备份数据库\n")

    response = input("是否继续？(yes/no): ")
    if response.lower() in ["yes", "y"]:
        fix_question_durations()
    else:
        print("❌ 已取消")
