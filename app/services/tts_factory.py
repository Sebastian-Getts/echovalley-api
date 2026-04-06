"""
TTS Service Factory
根据 TTS_PROVIDER 配置返回对应的 TTS 服务实例
支持 providers: minimax, aliyun
"""
from app.core.config import settings


def get_tts_service():
    """
    获取 TTS 服务实例（根据 TTS_PROVIDER 配置）

    Returns:
        TTSService instance (either MiniMax or Aliyun)

    Raises:
        ValueError: 如果 TTS_PROVIDER 配置无效
    """
    provider = settings.TTS_PROVIDER.lower()

    if provider == "minimax":
        from app.services.minimax_tts_service import TTSService
        return TTSService()
    elif provider == "aliyun":
        from app.services.tts_service import TTSService
        return TTSService()
    else:
        raise ValueError(
            f"Invalid TTS_PROVIDER: {settings.TTS_PROVIDER}. "
            f"Supported providers: minimax, aliyun"
        )
