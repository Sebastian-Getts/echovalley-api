"""
测试题目语音时长计算功能
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.services.question_service import QuestionService
from app.core.database import SessionLocal
from app.services.tts_factory import get_tts_service
from app.services.storage_service import StorageService
from tinytag import TinyTag
import tempfile

def test_tts_duration():
    """测试 TTS 生成并计算时长"""
    print("=" * 60)
    print("测试 TTS 和时长计算...")
    print("=" * 60)

    tts = get_tts_service()
    text = "This is a test for audio duration calculation."

    try:
        # 生成语音
        audio_data = tts.synthesize(text)
        print(f"✓ TTS 生成成功，音频大小: {len(audio_data)} bytes")

        # 计算时长
        file_ext = tts.format or "mp3"
        duration = None

        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=f'.{file_ext}') as tmp_file:
                tmp_file.write(audio_data)
                tmp_file_path = tmp_file.name

            try:
                audio_tag = TinyTag.get(tmp_file_path)
                duration = audio_tag.duration
                print(f"✓ 音频时长: {duration:.2f} 秒")
            finally:
                os.unlink(tmp_file_path)
        except Exception as e:
            print(f"✗ 时长计算失败: {str(e)}")

        if duration is not None:
            print("\n✅ 测试通过！TTS 生成 + 时长计算功能正常")
            return True
        else:
            print("\n✗ 测试失败：无法获取音频时长")
            return False

    except Exception as e:
        print(f"\n✗ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_question_service():
    """测试 QuestionService 的音频生成方法"""
    print("\n" + "=" * 60)
    print("测试 QuestionService 音频生成...")
    print("=" * 60)

    db = SessionLocal()
    try:
        service = QuestionService(db)

        # 测试 _generate_audio_for_text 方法
        print("\n测试 _generate_audio_for_text 方法...")
        audio_url, duration = service._generate_audio_for_text(
            "Test audio duration calculation.",
            question_id=999,  # 使用测试 ID
            index=0
        )

        if audio_url:
            print(f"✓ 音频 URL: {audio_url}")
            print(f"✓ 音频时长: {duration:.2f} 秒" if duration else "✗ 时长: None")

            if duration is not None:
                print("\n✅ 测试通过！QuestionService 音频生成 + 时长计算功能正常")
                return True
            else:
                print("\n✗ 测试失败：时长为 None")
                return False
        else:
            print("\n✗ 测试失败：音频生成失败")
            return False

    except Exception as e:
        print(f"\n✗ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()

if __name__ == "__main__":
    print("开始测试题目语音时长计算功能\n")

    test1 = test_tts_duration()
    test2 = test_question_service()

    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    print(f"TTS + 时长计算: {'✅ 通过' if test1 else '✗ 失败'}")
    print(f"QuestionService 音频生成: {'✅ 通过' if test2 else '✗ 失败'}")
    print("=" * 60)

    if test1 and test2:
        print("\n🎉 所有测试通过！")
        sys.exit(0)
    else:
        print("\n⚠️  部分测试失败")
        sys.exit(1)
