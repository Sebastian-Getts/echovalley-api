#!/usr/bin/env python3
"""
Duration 调试脚本
用于验证音频生成时 duration 的计算和存储
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.services.question_service import QuestionService
from app.core.database import SessionLocal
from tinytag import TinyTag
import tempfile


def test_duration_calculation():
    """测试 duration 计算功能"""
    print("=" * 60)
    print("测试 1: Duration 计算功能")
    print("=" * 60)

    db = SessionLocal()
    try:
        service = QuestionService(db)

        # 测试生成音频并计算 duration
        test_text = "This is a test for audio duration calculation."
        question_id = 1  # 使用一个存在的 question_id

        print(f"\n📝 测试文本: {test_text}")
        print(f"🔍 Question ID: {question_id}")

        audio_url, duration = service._generate_audio_for_text(
            text=test_text,
            question_id=question_id,
            index=999  # 使用一个特殊的 index，避免冲突
        )

        print(f"\n✅ 音频生成成功:")
        print(f"   - Audio URL: {audio_url}")
        print(f"   - Duration: {duration} 秒")

        if duration is None:
            print("\n❌ 警告: Duration 为 None！")
            print("   可能的原因:")
            print("   1. TinyTag 无法读取音频格式")
            print("   2. 临时文件创建失败")
            print("   3. 音频数据损坏")
        else:
            print(f"\n✅ Duration 计算正常: {duration:.2f} 秒")

    except Exception as e:
        print(f"\n❌ 错误: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


def test_question_update_flow():
    """测试题目更新时的 duration 存储"""
    print("\n" + "=" * 60)
    print("测试 2: 题目更新时的 Duration 存储")
    print("=" * 60)

    db = SessionLocal()
    try:
        service = QuestionService(db)

        # 获取一个听选信息类型的题目
        from app.models.question import Question
        question = db.query(Question).filter(
            Question.question_type == 2  # listening 类型
        ).first()

        if not question:
            print("\n⚠️  未找到听选信息类型的题目")
            return

        print(f"\n📋 题目 ID: {question.id}")
        print(f"📋 题目标题: {question.title}")
        print(f"📋 题型: listening (2)")

        # 检查 content_json 结构
        import json
        content_json = question.content_json

        print(f"\n📦 Content JSON 结构:")
        print(json.dumps(content_json, indent=2, ensure_ascii=False)[:500] + "...")

        # 检查是否有 duration 字段
        def check_duration(data, path=""):
            has_duration = False
            if isinstance(data, dict):
                if "duration" in data:
                    print(f"✅ 找到 duration 字段: {path}.duration = {data['duration']}")
                    has_duration = True
                for key, value in data.items():
                    if check_duration(value, f"{path}.{key}" if path else key):
                        has_duration = True
            elif isinstance(data, list):
                for i, item in enumerate(data):
                    if check_duration(item, f"{path}[{i}]"):
                        has_duration = True
            return has_duration

        print(f"\n🔍 检查 content_json 中的 duration 字段:")
        has_any_duration = check_duration(content_json)

        if not has_any_duration:
            print("\n❌ 未找到任何 duration 字段！")
            print("   这表明音频生成时 duration 没有被正确保存")

    except Exception as e:
        print(f"\n❌ 错误: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


def test_audio_file_direct():
    """直接测试音频文件的 duration 读取"""
    print("\n" + "=" * 60)
    print("测试 3: 直接测试音频文件 Duration 读取")
    print("=" * 60)

    from app.services.tts_factory import get_tts_service

    try:
        tts = get_tts_service()
        test_text = "Testing audio duration calculation."

        print(f"\n📝 测试文本: {test_text}")

        # 生成音频
        audio_data = tts.synthesize(test_text)
        file_ext = getattr(tts, "format", "mp3") or "mp3"

        print(f"📵 音频格式: {file_ext}")
        print(f"📦 音频大小: {len(audio_data)} bytes")

        # 保存到临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix=f'.{file_ext}') as tmp_file:
            tmp_file.write(audio_data)
            tmp_file_path = tmp_file.name

        try:
            # 使用 TinyTag 读取 duration
            audio_tag = TinyTag.get(tmp_file_path)
            duration = audio_tag.duration

            print(f"\n✅ TinyTag 读取成功:")
            print(f"   - Duration: {duration} 秒")
            print(f"   - Bitrate: {audio_tag.bitrate}")
            print(f"   - Samplerate: {audio_tag.samplerate}")

            if duration is None or duration == 0:
                print("\n❌ 警告: Duration 为 None 或 0！")
            else:
                print(f"\n✅ Duration 计算正常: {duration:.2f} 秒")

        finally:
            os.unlink(tmp_file_path)

    except Exception as e:
        print(f"\n❌ 错误: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    print("\n🔍 EchoValley Duration 调试工具")
    print("=" * 60)

    # 运行测试
    test_audio_file_direct()
    test_duration_calculation()
    test_question_update_flow()

    print("\n" + "=" * 60)
    print("✅ 调试完成")
    print("=" * 60)
