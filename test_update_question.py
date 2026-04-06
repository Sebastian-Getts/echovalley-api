"""
测试更新题目时是否添加 duration
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.services.question_service import QuestionService
from app.core.database import SessionLocal
import json

def test_update_question():
    """测试更新题目时是否添加 duration"""
    print("=" * 60)
    print("测试更新题目添加 duration")
    print("=" * 60)

    db = SessionLocal()
    try:
        service = QuestionService(db)

        # 查询一个模仿朗读题目 (ID=1)
        question = service.repository.get(1)
        if not question:
            print("题目 ID=1 不存在")
            return False

        print(f"\n原始 content_json:")
        print(json.dumps(question.content_json, ensure_ascii=False, indent=2))

        # 模拟更新：修改 content_json 中的 content 文本（触发重新生成音频）
        original_content = question.content_json.get("content", "")
        test_content = "This is a test for audio duration calculation in question content."

        update_data = {
            "content_json": {
                "content": test_content,
                "audio_url": ""  # 清空 audio_url，触发重新生成
            }
        }

        print(f"\n更新题目...")
        result = service.update_question(1, update_data)

        # 重新查询，查看更新后的 content_json
        updated_question = service.repository.get(1)
        print(f"\n更新后的 content_json:")
        print(json.dumps(updated_question.content_json, ensure_ascii=False, indent=2))

        # 检查是否有 duration 字段
        if "duration" in updated_question.content_json:
            duration = updated_question.content_json["duration"]
            print(f"\n✅ 成功！duration 字段已添加: {duration} 秒")
            return True
        else:
            print(f"\n✗ 失败：content_json 中没有 duration 字段")
            return False

    except Exception as e:
        print(f"\n✗ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()

if __name__ == "__main__":
    success = test_update_question()
    sys.exit(0 if success else 1)
