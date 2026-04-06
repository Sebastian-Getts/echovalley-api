"""
Question Type management endpoints
"""
import json
import traceback
import tempfile
import os
from typing import Any, Dict, List, Optional
from io import BytesIO
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.response import ApiResponse
from app.core.security import get_current_user
from app.models.question_type import QuestionType
from app.services.storage_service import StorageService
from app.services.tts_factory import get_tts_service
from app.api.v1.endpoints.tts import AVAILABLE_VOICES
from pydantic import BaseModel, Field
from datetime import datetime
from tinytag import TinyTag


class QuestionTypeBase(BaseModel):
    """Base question type schema"""
    type_code: str
    type_name: str
    score: int = 0
    section_counts: int = 0
    preface_text: str = ""


class QuestionTypeCreate(QuestionTypeBase):
    """Schema for creating a question type"""
    pass


class QuestionTypeUpdate(BaseModel):
    """Schema for updating a question type"""
    type_name: Optional[str] = None
    score: Optional[int] = None
    section_counts: Optional[int] = None
    preface_text: Optional[str] = None


class QuestionTypeResponse(QuestionTypeBase):
    """Schema for question type response"""
    id: int
    created_at: datetime
    updated_at: datetime = None

    class Config:
        from_attributes = True


class PrefaceItemSchema(BaseModel):
    """Single preface item (content + audio_url) for one narration segment"""
    index: int
    content: str
    audio_url: str = ""


class QuestionTypePrefaceSchema(BaseModel):
    """Question type with parsed preface items for 旁白语音 tab"""
    id: int
    type_code: str
    type_name: str
    items: List[PrefaceItemSchema]


class PrefaceSynthesizeRequest(BaseModel):
    """Request model for synthesizing preface items with optional voice parameter"""
    voice: Optional[str] = Field(
        None,
        description="Optional voice code for TTS synthesis. If not provided, uses the default preface voice.",
        max_length=50
    )


def _content_from_item(item: Dict[str, Any]) -> str:
    """Extract narration text from preface item (title_description / title_content / audio_content)."""
    return (
        item.get("title_description")
        or item.get("title_content")
        or item.get("audio_content")
        or ""
    )


def _parse_preface_items(preface_text: Optional[str]) -> List[Dict[str, Any]]:
    """Parse preface_text JSON into list of items. Each item has content key normalized to 'content' for display."""
    if not preface_text or not preface_text.strip():
        return []
    try:
        raw = json.loads(preface_text)
    except json.JSONDecodeError:
        return []
    if isinstance(raw, dict):
        raw = [raw]
    if not isinstance(raw, list):
        return []
    items = []
    for i, node in enumerate(raw):
        if not isinstance(node, dict):
            continue
        content = _content_from_item(node)
        audio_url = node.get("audio_url") or ""
        items.append({"index": i, "content": content, "audio_url": audio_url})
    return items


router = APIRouter()


@router.get("/preface-items", response_model=ApiResponse[List[QuestionTypePrefaceSchema]])
async def list_preface_items(
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all question types with parsed preface_text items (content + audio_url) for 旁白语音 tab."""
    question_types = db.query(QuestionType).order_by(QuestionType.id).all()
    result = []
    for qt in question_types:
        items_data = _parse_preface_items(qt.preface_text)
        items = [
            PrefaceItemSchema(index=it["index"], content=it["content"], audio_url=it["audio_url"])
            for it in items_data
        ]
        result.append(
            QuestionTypePrefaceSchema(
                id=qt.id,
                type_code=qt.type_code or "",
                type_name=qt.type_name or "",
                items=items,
            )
        )
    return ApiResponse(code=200, message="ok", data=result)


@router.post(
    "/{question_type_id}/preface-items/{item_index}/synthesize",
    response_model=ApiResponse[Dict[str, str]],
)
async def synthesize_preface_item(
    question_type_id: int,
    item_index: int,
    request_data: PrefaceSynthesizeRequest = PrefaceSynthesizeRequest(),
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Synthesize one preface narration segment with TTS (preface voice), upload to MinIO, save audio_url to preface_text."""
    db_qt = db.query(QuestionType).filter(QuestionType.id == question_type_id).first()
    if not db_qt:
        raise HTTPException(status_code=404, detail="Question type not found")
    items_data = _parse_preface_items(db_qt.preface_text)
    if item_index < 0 or item_index >= len(items_data):
        raise HTTPException(status_code=400, detail="Invalid item index")
    item = items_data[item_index]
    content = (item["content"] or "").strip()
    if not content:
        raise HTTPException(status_code=400, detail="Preface item has no content")
    # Determine voice to use
    if request_data.voice:
        # Validate the provided voice code
        voice_codes = [voice["code"].lower() for voice in AVAILABLE_VOICES]
        if request_data.voice.lower() not in voice_codes:
            raise HTTPException(status_code=400, detail=f"Invalid voice code. Available voices: {', '.join([voice['code'] for voice in AVAILABLE_VOICES])}")
        selected_voice = request_data.voice
    else:
        # Use preface voice from config (MiniMax)
        selected_voice = getattr(settings, "MINIMAX_TTS_VOICE_PREFACE", settings.MINIMAX_TTS_VOICE)

    tts = get_tts_service()
    storage = StorageService()

    # 🔥 获取文件扩展名（需要在计算 duration 之前定义）
    file_ext = getattr(tts, "format", "wav") or "wav"

    try:
        audio_data = tts.synthesize(text=content, voice=selected_voice)
    except Exception as e:
        print(f"Error in preface TTS synthesize: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"TTS failed: {str(e)}")

    # 🔥 计算音频时长（使用临时文件）
    duration = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=f'.{file_ext}') as tmp_file:
            tmp_file.write(audio_data)
            tmp_file_path = tmp_file.name

        try:
            audio_tag = TinyTag.get(tmp_file_path)
            duration = audio_tag.duration
            print(f"[TTS] Audio duration for item {item_index}: {duration:.2f}s")
        finally:
            os.unlink(tmp_file_path)  # 删除临时文件
    except Exception as e:
        print(f"[TTS] Warning: Failed to calculate audio duration: {str(e)}")
        # 继续执行，duration 保持为 None

    object_name = f"preface/{question_type_id}/audio_{item_index}.{file_ext}"
    try:
        audio_url = storage.upload_file(
            audio_data,
            object_name,
            content_type=f"audio/{file_ext}" if file_ext != "pcm" else "audio/pcm",
        )
    except Exception as e:
        print(f"Error uploading preface audio: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")
    # Update preface_text JSON: set audio_url for the item at item_index
    try:
        raw = json.loads(db_qt.preface_text or "[]")
    except json.JSONDecodeError:
        raw = []
    if isinstance(raw, dict):
        raw = [raw]
    if not isinstance(raw, list) or item_index >= len(raw):
        raise HTTPException(status_code=400, detail="Invalid preface structure")
    if isinstance(raw[item_index], dict):
        raw[item_index]["audio_url"] = audio_url
        # 🔥 保存音频时长到 JSON
        if duration is not None:
            raw[item_index]["duration"] = round(duration, 2)
        db_qt.preface_text = json.dumps(raw, ensure_ascii=False)
        db.commit()
        db.refresh(db_qt)
    return ApiResponse(code=200, message="生成成功", data={"audio_url": audio_url, "duration": duration})


@router.post(
    "/{question_type_id}/preface-items/synthesize-all",
    response_model=ApiResponse[Dict[str, Any]],
)
async def synthesize_all_preface_items(
    question_type_id: int,
    request_data: PrefaceSynthesizeRequest = PrefaceSynthesizeRequest(),
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Synthesize all preface narration segments with TTS (preface voice), upload to MinIO, save audio_url to preface_text."""
    db_qt = db.query(QuestionType).filter(QuestionType.id == question_type_id).first()
    if not db_qt:
        raise HTTPException(status_code=404, detail="Question type not found")

    items_data = _parse_preface_items(db_qt.preface_text)
    if not items_data:
        raise HTTPException(status_code=400, detail="No preface items found")

    # Determine voice to use
    if request_data.voice:
        # Validate the provided voice code
        voice_codes = [voice["code"].lower() for voice in AVAILABLE_VOICES]
        if request_data.voice.lower() not in voice_codes:
            raise HTTPException(status_code=400, detail=f"Invalid voice code. Available voices: {', '.join([voice['code'] for voice in AVAILABLE_VOICES])}")
        selected_voice = request_data.voice
    else:
        # Use preface voice from config (MiniMax)
        selected_voice = getattr(settings, "MINIMAX_TTS_VOICE_PREFACE", settings.MINIMAX_TTS_VOICE)

    tts = get_tts_service()
    storage = StorageService()
    file_ext = getattr(tts, "format", "wav") or "wav"

    # Parse preface_text JSON
    try:
        raw = json.loads(db_qt.preface_text or "[]")
    except json.JSONDecodeError:
        raw = []
    if isinstance(raw, dict):
        raw = [raw]
    if not isinstance(raw, list):
        raise HTTPException(status_code=400, detail="Invalid preface structure")

    # Synthesize all items
    results = []
    errors = []

    for i, item in enumerate(items_data):
        content = (item["content"] or "").strip()
        if not content:
            errors.append(f"Item {i}: no content")
            continue

        try:
            audio_data = tts.synthesize(text=content, voice=selected_voice)

            # 🔥 计算音频时长（使用临时文件）
            duration = None
            try:
                with tempfile.NamedTemporaryFile(delete=False, suffix=f'.{file_ext}') as tmp_file:
                    tmp_file.write(audio_data)
                    tmp_file_path = tmp_file.name

                try:
                    audio_tag = TinyTag.get(tmp_file_path)
                    duration = audio_tag.duration
                    print(f"[TTS] Audio duration for item {i}: {duration:.2f}s")
                finally:
                    os.unlink(tmp_file_path)  # 删除临时文件
            except Exception as e:
                print(f"[TTS] Warning: Failed to calculate audio duration for item {i}: {str(e)}")

            object_name = f"preface/{question_type_id}/audio_{i}.{file_ext}"
            audio_url = storage.upload_file(
                audio_data,
                object_name,
                content_type=f"audio/{file_ext}" if file_ext != "pcm" else "audio/pcm",
            )

            # Update audio_url and duration in raw data
            if i < len(raw) and isinstance(raw[i], dict):
                raw[i]["audio_url"] = audio_url
                # 🔥 保存音频时长到 JSON
                if duration is not None:
                    raw[i]["duration"] = round(duration, 2)

            results.append({"index": i, "audio_url": audio_url, "duration": duration})
        except Exception as e:
            print(f"Error synthesizing preface item {i}: {str(e)}")
            traceback.print_exc()
            errors.append(f"Item {i}: {str(e)}")

    # Save updated preface_text
    db_qt.preface_text = json.dumps(raw, ensure_ascii=False)
    db.commit()
    db.refresh(db_qt)

    return ApiResponse(
        code=200,
        message=f"生成完成：成功 {len(results)} 个，失败 {len(errors)} 个",
        data={"results": results, "errors": errors}
    )


@router.get("/", response_model=List[QuestionTypeResponse])
async def list_question_types(
    skip: int = 0,
    limit: int = 100,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all question types with optional filters"""
    query = db.query(QuestionType)
    
    question_types = query.order_by(QuestionType.id).offset(skip).limit(limit).all()
    return question_types


@router.post("/", response_model=QuestionTypeResponse, status_code=status.HTTP_201_CREATED)
async def create_question_type(
    question_type: QuestionTypeCreate,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new question type"""
    # Check if type_code already exists
    db_question_type = db.query(QuestionType).filter(
        QuestionType.type_code == question_type.type_code
    ).first()
    if db_question_type:
        raise HTTPException(status_code=400, detail="Question type code already exists")
    
    db_question_type = QuestionType(**question_type.dict())
    db.add(db_question_type)
    db.commit()
    db.refresh(db_question_type)
    return db_question_type


@router.get("/{question_type_id}", response_model=QuestionTypeResponse)
async def get_question_type(
    question_type_id: int,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get a question type by ID"""
    question_type = db.query(QuestionType).filter(QuestionType.id == question_type_id).first()
    if not question_type:
        raise HTTPException(status_code=404, detail="Question type not found")
    return question_type


@router.put("/{question_type_id}", response_model=QuestionTypeResponse)
async def update_question_type(
    question_type_id: int,
    question_type_update: QuestionTypeUpdate,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update a question type"""
    db_question_type = db.query(QuestionType).filter(QuestionType.id == question_type_id).first()
    if not db_question_type:
        raise HTTPException(status_code=404, detail="Question type not found")
    
    update_data = question_type_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_question_type, key, value)
    
    db.commit()
    db.refresh(db_question_type)
    return db_question_type


@router.delete("/{question_type_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_question_type(
    question_type_id: int,
    current_username: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a question type"""
    db_question_type = db.query(QuestionType).filter(QuestionType.id == question_type_id).first()
    if not db_question_type:
        raise HTTPException(status_code=404, detail="Question type not found")
    
    # Check if there are questions using this type
    from app.models.question import Question
    question_count = db.query(Question).filter(Question.question_type == question_type_id).count()
    if question_count > 0:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot delete question type: {question_count} questions are using this type"
        )
    
    db.delete(db_question_type)
    db.commit()
    return None

