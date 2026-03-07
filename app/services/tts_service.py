"""
TTS (Text-to-Speech) Service using Aliyun TTS
使用 AccessKey 通过 OpenAPI 自动获取并刷新 Token，配置只需 AccessKey ID 和 Secret。
"""
import json
import base64
import ssl
import uuid
import websocket
import threading
import time
from typing import Optional
from io import BytesIO

from app.core.config import settings
from app.services.aliyun_token import CachedToken


class TTSService:
    """Aliyun TTS Service using WebSocket，Token 由 AccessKey 自动获取并刷新"""

    def __init__(self):
        self.url = settings.ALIYUN_TTS_URL
        self.appkey = settings.ALIYUN_TTS_APPKEY
        self.voice = settings.ALIYUN_TTS_VOICE
        self.format = settings.ALIYUN_TTS_FORMAT
        self.sample_rate = settings.ALIYUN_TTS_SAMPLE_RATE
        self.speech_rate = getattr(settings, "ALIYUN_TTS_SPEECH_RATE", 0)
        self.pitch_rate = getattr(settings, "ALIYUN_TTS_PITCH_RATE", 0)
        self.volume = getattr(settings, "ALIYUN_TTS_VOLUME", 50)
        # 使用 AccessKey 自动获取并刷新 Token
        self._token_cache: Optional[CachedToken] = None
        if settings.ALIYUN_ACCESS_KEY_ID and settings.ALIYUN_ACCESS_KEY_SECRET:
            self._token_cache = CachedToken(
                settings.ALIYUN_ACCESS_KEY_ID,
                settings.ALIYUN_ACCESS_KEY_SECRET,
                region_id=settings.ALIYUN_TTS_REGION_ID,
            )

    def _get_token(self) -> str:
        """获取当前有效 Token（自动刷新）"""
        if not self._token_cache:
            raise ValueError(
                "请配置 ALIYUN_ACCESS_KEY_ID 和 ALIYUN_ACCESS_KEY_SECRET，"
                "参考：https://help.aliyun.com/zh/isi/getting-started/start-here"
            )
        return self._token_cache.get_token()

    def synthesize(
        self,
        text: str,
        voice: Optional[str] = None,
        audio_format: Optional[str] = None,
        sample_rate: Optional[int] = None,
        speech_rate: Optional[int] = None,
        pitch_rate: Optional[int] = None,
        volume: Optional[int] = None,
    ) -> bytes:
        """
        Synthesize text to speech audio
        
        Args:
            text: Text to synthesize (max 300 characters)
            voice: 发音人/音色 (default: from config ALIYUN_TTS_VOICE)
            audio_format: Audio format: pcm, wav, mp3 (default: mp3)
            sample_rate: Sample rate: 8000, 16000, 24000, 48000 (default: 16000)
            speech_rate: 语速 -500~500，0 为正常 (default: from config)
            pitch_rate: 语调 -500~500，0 为正常 (default: from config)
            volume: 音量 0~100 (default: from config)
            
        Returns:
            Audio data as bytes
        """
        if not self.appkey:
            raise ValueError("请配置 ALIYUN_TTS_APPKEY（控制台创建项目得到）")
        
        if len(text) > 300:
            raise ValueError("Text length exceeds 300 characters limit")
        
        # 每次合成时从配置读取，修改 config.yaml 后重启服务即可生效（配置在进程启动时加载）
        voice = voice or getattr(settings, "ALIYUN_TTS_VOICE", "xiaoyun")
        audio_format = audio_format or self.format
        sample_rate = sample_rate or self.sample_rate
        speech_rate = speech_rate if speech_rate is not None else getattr(settings, "ALIYUN_TTS_SPEECH_RATE", 0)
        pitch_rate = pitch_rate if pitch_rate is not None else getattr(settings, "ALIYUN_TTS_PITCH_RATE", 0)
        volume = volume if volume is not None else getattr(settings, "ALIYUN_TTS_VOLUME", 50)
        
        if getattr(settings, "DEBUG", False):
            print(f"[TTS] synthesize: voice={voice!r}, speech_rate={speech_rate}, pitch_rate={pitch_rate}, volume={volume}")
        
        # Token 必须在握手时携带：阿里云支持 X-NLS-Token；网关/Envoy 常要求 Authorization
        # 参考：https://help.aliyun.com/zh/isi/developer-reference/websocket
        token = self._get_token()
        handshake_headers = {
            "X-NLS-Token": token,
            "Authorization": f"Bearer {token}",
        }
        
        # Collect audio data
        audio_data = BytesIO()
        error_message = None
        completed = False
        
        def on_message(ws, message, message_type=None):
            nonlocal error_message, completed
            try:
                # Check if message is binary
                if isinstance(message, bytes):
                    # Binary audio data
                    audio_data.write(message)
                    return
                
                # Text message (JSON)
                response = json.loads(message)
                header = response.get("header", {})
                name = header.get("name")
                
                if name == "SynthesisCompleted":
                    completed = True
                    ws.close()
                elif name == "TaskFailed":
                    error_message = header.get("status_text", "TTS synthesis failed")
                    completed = True
                    ws.close()
                elif name == "Binary":
                    # Receive audio data (binary data comes as base64 in payload)
                    payload = response.get("payload", "")
                    if payload:
                        try:
                            audio_chunk = base64.b64decode(payload)
                            audio_data.write(audio_chunk)
                        except Exception as e:
                            print(f"Error decoding audio chunk: {str(e)}")
            except json.JSONDecodeError:
                # If not JSON, might be binary data
                if isinstance(message, bytes):
                    audio_data.write(message)
            except Exception as e:
                error_message = f"Error processing message: {str(e)}"
                completed = True
                ws.close()
        
        def on_error(ws, error):
            nonlocal error_message, completed
            error_message = f"WebSocket error: {str(error)}"
            completed = True
        
        def on_close(ws, close_status_code, close_msg):
            nonlocal completed
            completed = True
        
        def on_open(ws):
            # message_id / task_id 须为 32 位唯一 ID（官方协议要求），见阿里云 WebSocket 协议说明
            msg_id = uuid.uuid4().hex
            start_request = {
                "header": {
                    "appkey": self.appkey,
                    "token": token,
                    "message_id": msg_id,
                    "task_id": msg_id,
                    "namespace": "SpeechSynthesizer",
                    "name": "StartSynthesis",
                    "status": 20000000
                },
                "context": {},
                "payload": {
                    "text": text,
                    "voice": voice,
                    "format": audio_format,
                    "sample_rate": sample_rate,
                    "volume": volume,
                    "speech_rate": speech_rate,
                    "pitch_rate": pitch_rate
                }
            }
            ws.send(json.dumps(start_request))
        
        # Create WebSocket connection（握手时携带鉴权头，见官方协议说明）
        ws_url = self.url.replace("wss://", "wss://").replace("ws://", "ws://")
        ws = websocket.WebSocketApp(
            ws_url,
            header=handshake_headers,
            on_message=on_message,
            on_error=on_error,
            on_close=on_close,
            on_open=on_open
        )
        
        # SSL: 本地/内网证书异常时可通过 ALIYUN_TTS_SSL_VERIFY=False 跳过证书验证
        run_kwargs: dict = {}
        if not getattr(settings, "ALIYUN_TTS_SSL_VERIFY", True):
            run_kwargs["sslopt"] = {"cert_reqs": ssl.CERT_NONE}
        
        # Run WebSocket in a separate thread with timeout
        wst = threading.Thread(target=ws.run_forever, kwargs=run_kwargs)
        wst.daemon = True
        wst.start()
        
        # Wait for completion with timeout (60 seconds)
        timeout = 60
        start_time = time.time()
        while not completed and (time.time() - start_time) < timeout:
            time.sleep(0.1)
        
        if error_message:
            raise Exception(f"TTS synthesis failed: {error_message}")
        
        if not completed:
            ws.close()
            raise Exception("TTS synthesis timeout")
        
        audio_bytes = audio_data.getvalue()
        if len(audio_bytes) == 0:
            raise Exception("No audio data received")
        
        return audio_bytes
