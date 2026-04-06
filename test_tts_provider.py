#!/usr/bin/env python3
"""测试 TTS_PROVIDER 配置是否正确加载"""
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from app.core.config import settings
from app.services.tts_factory import get_tts_service

def test_tts_provider_config():
    """测试 TTS_PROVIDER 配置"""
    print("=" * 60)
    print("TTS_PROVIDER 配置测试")
    print("=" * 60)

    # 1. 检查配置值
    print(f"\n1. 配置值读取:")
    print(f"   TTS_PROVIDER = '{settings.TTS_PROVIDER}'")

    # 2. 验证配置值是否有效
    valid_providers = ["minimax", "aliyun"]
    if settings.TTS_PROVIDER.lower() not in valid_providers:
        print(f"   ❌ 错误: TTS_PROVIDER 值无效，有效值为 {valid_providers}")
        return False
    else:
        print(f"   ✅ 配置值有效")

    # 3. 尝试获取 TTS 服务
    print(f"\n2. TTS 服务实例化:")
    try:
        tts_service = get_tts_service()
        service_type = type(tts_service).__module__
        print(f"   ✅ 成功获取 TTS 服务实例")
        print(f"   服务类型: {service_type}")

        # 判断是哪个服务
        if "minimax" in service_type.lower():
            actual_provider = "minimax"
        elif "aliyun" in service_type.lower() or "tts_service" in service_type:
            actual_provider = "aliyun"
        else:
            actual_provider = "unknown"

        print(f"   实际使用的 provider: {actual_provider}")

        # 验证是否匹配
        if actual_provider == settings.TTS_PROVIDER.lower():
            print(f"   ✅ Provider 匹配成功")
        else:
            print(f"   ❌ Provider 不匹配: 配置={settings.TTS_PROVIDER}, 实际={actual_provider}")
            return False

    except ValueError as e:
        print(f"   ❌ 获取 TTS 服务失败: {e}")
        return False
    except Exception as e:
        print(f"   ❌ 未知错误: {e}")
        return False

    # 4. 显示相关配置
    print(f"\n3. 当前 TTS 配置:")
    provider = settings.TTS_PROVIDER.lower()
    if provider == "minimax":
        print(f"   MiniMax API Key: {'已配置' if settings.MINIMAX_API_KEY else '未配置'}")
        print(f"   MiniMax Model: {settings.MINIMAX_TTS_MODEL}")
        print(f"   MiniMax Voice: {settings.MINIMAX_TTS_VOICE}")
    elif provider == "aliyun":
        print(f"   Aliyun AppKey: {'已配置' if settings.ALIYUN_TTS_APPKEY else '未配置'}")
        print(f"   Aliyun Voice: {settings.ALIYUN_TTS_VOICE}")

    print("\n" + "=" * 60)
    print("✅ 所有测试通过")
    print("=" * 60)
    return True

if __name__ == "__main__":
    success = test_tts_provider_config()
    sys.exit(0 if success else 1)
