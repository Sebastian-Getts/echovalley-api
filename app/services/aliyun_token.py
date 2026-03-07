"""
Aliyun NLS (Intelligent Speech) Token - 使用 AccessKey 通过 OpenAPI 获取 Token，支持自动刷新。
参考：https://help.aliyun.com/zh/isi/getting-started/use-http-or-https-to-obtain-an-access-token
"""
import time
import uuid
import hmac
import base64
import hashlib
from urllib.parse import quote
from typing import Optional, Tuple

import requests


# 上海地域 NLS Meta 地址（与 TTS 网关地域一致）
NLS_META_ENDPOINT = "https://nls-meta.cn-shanghai.aliyuncs.com/"
DEFAULT_REGION = "cn-shanghai"


def _percent_encode(s: str) -> str:
    """阿里云 POP 协议要求的编码：A-Za-z0-9、-_.~ 不编码，空格为 %20"""
    return quote(str(s), safe="-_.~").replace("+", "%20").replace("*", "%2A")


def _sign(access_key_secret: str, method: str, query: str) -> str:
    """计算 POP 签名"""
    string_to_sign = f"{method}&%2F&{_percent_encode(query)}"
    key = (access_key_secret + "&").encode("utf-8")
    h = hmac.new(key, string_to_sign.encode("utf-8"), hashlib.sha1)
    return base64.b64encode(h.digest()).decode("utf-8")


def get_token(access_key_id: str, access_key_secret: str, region_id: str = DEFAULT_REGION) -> Tuple[str, int]:
    """
    使用 AccessKey 调用 CreateToken 获取 NLS 访问令牌。

    Args:
        access_key_id: 阿里云 AccessKey ID
        access_key_secret: 阿里云 AccessKey Secret
        region_id: 地域 ID，默认 cn-shanghai

    Returns:
        (token_id, expire_time): 令牌字符串与过期时间戳（秒）

    Raises:
        Exception: 请求失败或响应错误
    """
    # 公共参数（按字母序）
    timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    params = {
        "AccessKeyId": access_key_id,
        "Action": "CreateToken",
        "Format": "JSON",
        "RegionId": region_id,
        "SignatureMethod": "HMAC-SHA1",
        "SignatureNonce": str(uuid.uuid4()),
        "SignatureVersion": "1.0",
        "Timestamp": timestamp,
        "Version": "2019-02-28",
    }
    # 按 key 排序后拼接
    sorted_keys = sorted(params.keys())
    query_parts = [f"{k}={_percent_encode(str(params[k]))}" for k in sorted_keys]
    query_string = "&".join(query_parts)
    signature = _sign(access_key_secret, "POST", query_string)
    params["Signature"] = signature

    resp = requests.post(NLS_META_ENDPOINT, data=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    token_obj = data.get("Token") or {}
    token_id = token_obj.get("Id")
    expire_time = int(token_obj.get("ExpireTime", 0))

    if not token_id:
        raise Exception(f"CreateToken 响应无效: {data}")

    return token_id, expire_time


class CachedToken:
    """带缓存的 Token，在过期前 60 秒自动刷新"""

    def __init__(self, access_key_id: str, access_key_secret: str, region_id: str = DEFAULT_REGION):
        self.access_key_id = access_key_id
        self.access_key_secret = access_key_secret
        self.region_id = region_id
        self._token: Optional[str] = None
        self._expire_time: int = 0
        self._refresh_before_seconds = 60

    def get_token(self) -> str:
        now = int(time.time())
        if self._token and self._expire_time > now + self._refresh_before_seconds:
            return self._token
        self._token, self._expire_time = get_token(
            self.access_key_id, self.access_key_secret, self.region_id
        )
        return self._token
