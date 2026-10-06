"""
MiniMax TTS (Text-to-Speech) Service
使用 speech-2.8-hd 模型进行语音合成
API 文档: https://platform.minimaxi.com/docs/api-reference/speech-t2a-http
"""
import requests
import binascii
from typing import Optional
from io import BytesIO

from app.core.config import settings


class TTSService:
    """MiniMax TTS Service using speech-2.8-hd model"""

    def __init__(self):
        self.api_key = getattr(settings, "MINIMAX_API_KEY", "")
        self.base_url = getattr(settings, "MINIMAX_TTS_BASE_URL", "https://api.minimaxi.com/v1/t2a_v2")
        self.model = getattr(settings, "MINIMAX_TTS_MODEL", "speech-2.8-hd")
        self.voice_id = getattr(settings, "MINIMAX_TTS_VOICE", "female-tianmei")
        self.speed = getattr(settings, "MINIMAX_TTS_SPEED", 1.0)
        self.volume = getattr(settings, "MINIMAX_TTS_VOLUME", 1.0)
        self.pitch = getattr(settings, "MINIMAX_TTS_PITCH", 0)
        self.format = getattr(settings, "MINIMAX_TTS_FORMAT", "mp3")
        self.sample_rate = getattr(settings, "MINIMAX_TTS_SAMPLE_RATE", 32000)

    def synthesize(
        self,
        text: str,
        voice: Optional[str] = None,
        audio_format: Optional[str] = None,
        sample_rate: Optional[int] = None,
        speech_rate: Optional[float] = None,
        pitch_rate: Optional[int] = None,
        volume: Optional[float] = None,
    ) -> bytes:
        """
        Synthesize text to speech audio using MiniMax speech-2.8-hd model

        Args:
            text: Text to synthesize (max 10000 characters)
            voice: 音色ID (default: from config MINIMAX_TTS_VOICE)
            audio_format: Audio format: mp3, wav, flac (default: mp3)
            sample_rate: Sample rate in Hz (default: 32000)
            speech_rate: 语速 0.5~2.0，1.0 为正常 (default: from config)
            pitch_rate: 音调 -12~12，0 为正常 (default: from config)
            volume: 音量 0.1~10.0，1.0 为正常 (default: from config)

        Returns:
            Audio data as bytes
        """
        if not self.api_key:
            raise ValueError(
                "请配置 MINIMAX_API_KEY，参考：https://www.minimaxi.com/user-center/basic-information/interface-key"
            )

        if not text or not text.strip():
            raise ValueError("Text cannot be empty")

        # 每次合成时从配置读取
        voice_id = voice or self.voice_id
        audio_format = audio_format or self.format
        sample_rate = sample_rate or self.sample_rate
        speed = speech_rate if speech_rate is not None else self.speed
        pitch = pitch_rate if pitch_rate is not None else self.pitch
        vol = volume if volume is not None else self.volume

        # 构建请求 payload（按照 MiniMax API 文档）
        payload = {
            "model": self.model,
            "text": text,
            "stream": False,
            "voice_setting": {
                "voice_id": voice_id,
                "speed": speed,
                "vol": vol,
                "pitch": pitch,
            },
            "audio_setting": {
                "sample_rate": sample_rate,
                "format": audio_format,
                "channel": 1,
            },
            "output_format": "hex",  # 返回 hex 编码的音频数据
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        if getattr(settings, "DEBUG", False):
            print(f"[MiniMax TTS] synthesize: voice_id={voice_id!r}, speed={speed}, vol={vol}, pitch={pitch}")

        print(f"[MiniMax TTS] synthesize: voice_id={voice_id!r}, text={text[:50]!r}...")

        try:
            response = requests.post(
                self.base_url,
                headers=headers,
                json=payload,
                timeout=60,  # 60 seconds timeout
            )

            response.raise_for_status()

            # 解析响应
            result = response.json()

            # 检查响应状态
            base_resp = result.get("base_resp", {})
            if base_resp.get("status_code") != 0:
                error_msg = base_resp.get("status_msg", "Unknown error")
                raise Exception(f"MiniMax API error: {error_msg}")

            # 获取音频数据（hex 编码）
            data = result.get("data")
            if not data:
                raise Exception("No data in response")

            audio_hex = data.get("audio")
            if not audio_hex:
                raise Exception("No audio data in response")

            # 将 hex 字符串转换为 bytes
            audio_bytes = binascii.unhexlify(audio_hex)

            if len(audio_bytes) == 0:
                raise Exception("Audio data is empty after decoding")

            return audio_bytes

        except requests.exceptions.HTTPError as e:
            error_msg = f"MiniMax API HTTP error: {e}"
            try:
                error_detail = response.json()
                base_resp = error_detail.get("base_resp", {})
                status_msg = base_resp.get("status_msg", "")
                if status_msg:
                    error_msg += f" - {status_msg}"
            except:
                if response.text:
                    error_msg += f" - {response.text[:200]}"
            raise Exception(error_msg)
        except requests.exceptions.Timeout:
            raise Exception("MiniMax API request timeout")
        except requests.exceptions.RequestException as e:
            raise Exception(f"MiniMax API request failed: {str(e)}")
        except Exception as e:
            raise Exception(f"MiniMax TTS synthesis failed: {str(e)}")
