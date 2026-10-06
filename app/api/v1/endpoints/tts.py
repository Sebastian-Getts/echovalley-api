"""
TTS endpoints
"""
from typing import List
from fastapi import APIRouter, status
from pydantic import BaseModel, Field

from app.core.response import ApiResponse

router = APIRouter()


class Voice(BaseModel):
    """Voice model"""
    code: str = Field(max_length=50)
    name: str = Field(max_length=100)
    language: str


class VoiceResponse(BaseModel):
    """Voice response model"""
    code: str
    name: str
    language: str


# Available voices list (MiniMax speech-2.8-hd)
AVAILABLE_VOICES = [
    # ===== 中文普通话 - 女声 =====
    {"code": "female-shaonv", "name": "【中文-女声】少女音色", "language": "zh"},
    {"code": "female-yujie", "name": "【中文-女声】御姐音色", "language": "zh"},
    {"code": "female-chengshu", "name": "【中文-女声】成熟女性音色", "language": "zh"},
    {"code": "female-tianmei", "name": "【中文-女声】甜美女性音色", "language": "zh"},
    {"code": "female-shaonv-jingpin", "name": "【中文-女声】少女音色-beta", "language": "zh"},
    {"code": "female-yujie-jingpin", "name": "【中文-女声】御姐音色-beta", "language": "zh"},
    {"code": "female-chengshu-jingpin", "name": "【中文-女声】成熟女性音色-beta", "language": "zh"},
    {"code": "female-tianmei-jingpin", "name": "【中文-女声】甜美女性音色-beta", "language": "zh"},
    {"code": "lovely_girl", "name": "【中文-女声】萌萌女童", "language": "zh"},
    {"code": "cartoon_pig", "name": "【中文-女声】卡通猪小琪", "language": "zh"},
    {"code": "tianxin_xiaoling", "name": "【中文-女声】甜心小玲", "language": "zh"},
    {"code": "qiaopi_mengmei", "name": "【中文-女声】俏皮萌妹", "language": "zh"},
    {"code": "wumei_yujie", "name": "【中文-女声】妩媚御姐", "language": "zh"},
    {"code": "diadia_xuemei", "name": "【中文-女声】嗲嗲学妹", "language": "zh"},
    {"code": "danya_xuejie", "name": "【中文-女声】淡雅学姐", "language": "zh"},
    {"code": "Chinese (Mandarin)_News_Anchor", "name": "【中文-女声】新闻女声", "language": "zh"},
    {"code": "Chinese (Mandarin)_Mature_Woman", "name": "【中文-女声】傲娇御姐", "language": "zh"},
    {"code": "Arrogant_Miss", "name": "【中文-女声】嚣张小姐", "language": "zh"},
    {"code": "Chinese (Mandarin)_HK_Flight_Attendant", "name": "【中文-女声】港普空姐", "language": "zh"},
    {"code": "Chinese (Mandarin)_Warm_Bestie", "name": "【中文-女声】温暖闺蜜", "language": "zh"},
    {"code": "Chinese (Mandarin)_Sweet_Lady", "name": "【中文-女声】甜美女声", "language": "zh"},
    {"code": "Chinese (Mandarin)_Wise_Women", "name": "【中文-女声】阅历姐姐", "language": "zh"},
    {"code": "Chinese (Mandarin)_Warm_Girl", "name": "【中文-女声】温暖少女", "language": "zh"},
    {"code": "Chinese (Mandarin)_Kind-hearted_Elder", "name": "【中文-女声】花甲奶奶", "language": "zh"},
    {"code": "Chinese (Mandarin)_Cute_Spirit", "name": "【中文-女声】憨憨萌兽", "language": "zh"},
    {"code": "Chinese (Mandarin)_Gentle_Senior", "name": "【中文-女声】温柔学姐", "language": "zh"},
    {"code": "Chinese (Mandarin)_Crisp_Girl", "name": "【中文-女声】清脆少女", "language": "zh"},
    {"code": "Chinese (Mandarin)_Soft_Girl", "name": "【中文-女声】柔和少女", "language": "zh"},

    # ===== 中文普通话 - 男声 =====
    {"code": "male-qn-qingse", "name": "【中文-男声】青涩青年音色", "language": "zh"},
    {"code": "male-qn-jingying", "name": "【中文-男声】精英青年音色", "language": "zh"},
    {"code": "male-qn-badao", "name": "【中文-男声】霸道青年音色", "language": "zh"},
    {"code": "male-qn-daxuesheng", "name": "【中文-男声】青年大学生音色", "language": "zh"},
    {"code": "male-qn-qingse-jingpin", "name": "【中文-男声】青涩青年音色-beta", "language": "zh"},
    {"code": "male-qn-jingying-jingpin", "name": "【中文-男声】精英青年音色-beta", "language": "zh"},
    {"code": "male-qn-badao-jingpin", "name": "【中文-男声】霸道青年音色-beta", "language": "zh"},
    {"code": "male-qn-daxuesheng-jingpin", "name": "【中文-男声】青年大学生音色-beta", "language": "zh"},
    {"code": "clever_boy", "name": "【中文-男声】聪明男童", "language": "zh"},
    {"code": "cute_boy", "name": "【中文-男声】可爱男童", "language": "zh"},
    {"code": "bingjiao_didi", "name": "【中文-男声】病娇弟弟", "language": "zh"},
    {"code": "junlang_nanyou", "name": "【中文-男声】俊朗男友", "language": "zh"},
    {"code": "chunzhen_xuedi", "name": "【中文-男声】纯真学弟", "language": "zh"},
    {"code": "lengdan_xiongzhang", "name": "【中文-男声】冷淡学长", "language": "zh"},
    {"code": "badao_shaoye", "name": "【中文-男声】霸道少爷", "language": "zh"},
    {"code": "Chinese (Mandarin)_Reliable_Executive", "name": "【中文-男声】沉稳高管", "language": "zh"},
    {"code": "Chinese (Mandarin)_Unrestrained_Young_Man", "name": "【中文-男声】不羁青年", "language": "zh"},
    {"code": "Robot_Armor", "name": "【中文-男声】机械战甲", "language": "zh"},
    {"code": "Chinese (Mandarin)_Kind-hearted_Antie", "name": "【中文-男声】热心大婶", "language": "zh"},
    {"code": "Chinese (Mandarin)_Humorous_Elder", "name": "【中文-男声】搞笑大爷", "language": "zh"},
    {"code": "Chinese (Mandarin)_Gentleman", "name": "【中文-男声】温润男声", "language": "zh"},
    {"code": "Chinese (Mandarin)_Male_Announcer", "name": "【中文-男声】播报男声", "language": "zh"},
    {"code": "Chinese (Mandarin)_Southern_Young_Man", "name": "【中文-男声】南方小哥", "language": "zh"},
    {"code": "Chinese (Mandarin)_Gentle_Youth", "name": "【中文-男声】温润青年", "language": "zh"},
    {"code": "Chinese (Mandarin)_Radio_Host", "name": "【中文-男声】电台男主播", "language": "zh"},
    {"code": "Chinese (Mandarin)_Lyrical_Voice", "name": "【中文-男声】抒情男声", "language": "zh"},
    {"code": "Chinese (Mandarin)_Straightforward_Boy", "name": "【中文-男声】率真弟弟", "language": "zh"},
    {"code": "Chinese (Mandarin)_Sincere_Adult", "name": "【中文-男声】真诚青年", "language": "zh"},
    {"code": "Chinese (Mandarin)_Stubborn_Friend", "name": "【中文-男声】嘴硬竹马", "language": "zh"},
    {"code": "Chinese (Mandarin)_Pure-hearted_Boy", "name": "【中文-男声】清澈邻家弟弟", "language": "zh"},

    # ===== 英文 - 女声 =====
    {"code": "Charming_Lady", "name": "【英文-女声】Charming Lady", "language": "en"},
    {"code": "Sweet_Girl", "name": "【英文-女声】Sweet Girl", "language": "en"},
    {"code": "Cute_Elf", "name": "【英文-女声】Cute Elf", "language": "en"},
    {"code": "Attractive_Girl", "name": "【英文-女声】Attractive Girl", "language": "en"},
    {"code": "Serene_Woman", "name": "【英文-女声】Serene Woman", "language": "en"},
    {"code": "English_Graceful_Lady", "name": "【英文-女声】Graceful Lady", "language": "en"},
    {"code": "English_Whispering_girl", "name": "【英文-女声】Whispering Girl", "language": "en"},

    # ===== 英文 - 男声 =====
    {"code": "Santa_Claus", "name": "【英文-男声】Santa Claus", "language": "en"},
    {"code": "Grinch", "name": "【英文-男声】Grinch", "language": "en"},
    {"code": "Rudolph", "name": "【英文-男声】Rudolph", "language": "en"},
    {"code": "Arnold", "name": "【英文-男声】Arnold", "language": "en"},
    {"code": "Charming_Santa", "name": "【英文-男声】Charming Santa", "language": "en"},
    {"code": "English_Trustworthy_Man", "name": "【英文-男声】Trustworthy Man", "language": "en"},
    {"code": "English_Aussie_Bloke", "name": "【英文-男声】Aussie Bloke", "language": "en"},
    {"code": "English_Diligent_Man", "name": "【英文-男声】Diligent Man", "language": "en"},
    {"code": "English_Gentle-voiced_man", "name": "【英文-男声】Gentle-voiced Man", "language": "en"},
]


@router.get("/voices", response_model=ApiResponse[List[VoiceResponse]])
async def list_voices():
    """Get available TTS voices"""
    return ApiResponse(
        code=200,
        message="ok",
        data=AVAILABLE_VOICES
    )