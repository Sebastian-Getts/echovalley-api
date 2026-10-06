"""
Question service - Business logic layer for questions
"""
import json
import tempfile
import os
from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from tinytag import TinyTag

from app.repositories.question_repository import QuestionRepository
from app.core.exceptions import NotFoundException, BadRequestException
from app.services.tts_factory import get_tts_service
from app.services.storage_service import StorageService
from app.domain.question_rules import ID_TO_TYPE, resolve_question_type, validate_question_content


class QuestionService:
    """Question service"""

    def __init__(self, db: Session):
        self.repository = QuestionRepository(db)
        self.db = db
        self.tts_service = get_tts_service()
        self.storage_service = StorageService()

    def get_questions(
        self,
        skip: int = 0,
        limit: int = 10,
        mode: Optional[str] = None,
        question_type: Optional[str] = None,
        difficulty_min: Optional[float] = None,
        difficulty_max: Optional[float] = None
    ) -> Dict[str, Any]:
        """Get question list with filters"""
        items, total = self.repository.search(
            skip=skip,
            limit=limit,
            mode=mode,
            question_type=question_type,
            difficulty_min=difficulty_min,
            difficulty_max=difficulty_max
        )

        # Format response data
        formatted_items = []
        for question in items:
            # Convert usage_type to mode string
            mode_str = None
            if question.usage_type == 1:
                mode_str = "practice"
            elif question.usage_type == 2:
                mode_str = "exam"

            # Convert question_type to type string
            type_map = {
                1: "imitation",
                2: "listening",
                3: "answering",
                4: "retelling"
            }
            type_str = type_map.get(question.question_type, "unknown")

            # Convert difficulty from 1-5 to 0-1 scale (for backward compatibility)
            difficulty_float = (question.difficulty - 1) / 4.0 if question.difficulty else 0.0

            formatted_items.append({
                "id": question.id,
                "title": question.title,
                "mode": mode_str,
                "type": type_str,
                "difficulty": question.difficulty,  # Return original 1-5 value
                "difficulty_float": difficulty_float,  # Keep for backward compatibility
                "is_active": question.is_active,
                "usage_type": question.usage_type,
                "created_at": question.created_at.isoformat() if question.created_at else None
            })

        return {
            "total": total,
            "items": formatted_items
        }

    def get_question_by_id(self, question_id: int) -> Dict[str, Any]:
        """Get a single question by ID"""
        question = self.repository.get(question_id)
        if not question:
            raise NotFoundException("题目不存在")

        # Convert usage_type to mode string
        mode_str = None
        if question.usage_type == 1:
            mode_str = "practice"
        elif question.usage_type == 2:
            mode_str = "exam"
        elif question.usage_type == 0:
            mode_str = "unspecified"

        # Convert question_type to type string
        type_map = {
            1: "imitation",
            2: "listening",
            3: "answering",
            4: "retelling"
        }
        type_str = type_map.get(question.question_type, "unknown")

        # Return original difficulty (1-5) and a float version (0-1) for backward compatibility
        difficulty_float = (question.difficulty - 1) / 4.0 if question.difficulty else 0.0

        return {
            "id": question.id,
            "title": question.title,
            "mode": mode_str,
            "type": type_str,
            "difficulty": question.difficulty,  # Original 1-5 integer
            "difficulty_float": difficulty_float,  # 0-1 float for backward compatibility
            "content_json": question.content_json,  # Include content_json for viewing/editing
            "is_active": question.is_active,
            "usage_type": question.usage_type,
            "created_at": question.created_at.isoformat() if question.created_at else None,
            "updated_at": question.updated_at.isoformat() if question.updated_at else None
        }

    def create_question(self, question_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new question"""
        # Convert mode string to usage_type
        mode_map = {"practice": 1, "exam": 2}
        usage_type = mode_map.get(question_data.get("mode"), 0)

        # Convert type string to question_type
        question_type = resolve_question_type(question_data.get("type", ""))

        # Get difficulty (1-5 integer) directly from request
        # Support both 0-1 float (for backward compatibility) and 1-5 integer
        difficulty_value = question_data.get("difficulty", 3)
        if isinstance(difficulty_value, float) and 0 <= difficulty_value <= 1:
            # Legacy format: 0-1 float, convert to 1-5 integer
            difficulty = int(difficulty_value * 4) + 1
        elif isinstance(difficulty_value, (int, float)) and 1 <= difficulty_value <= 5:
            # New format: 1-5 integer
            difficulty = int(difficulty_value)
        else:
            # Default to 3 if invalid
            difficulty = 3

        # Build content_json based on question type
        content_json = question_data.get("content_json")
        if content_json is None:
            # If not provided, create default structure based on type
            if question_type == 1:  # imitation
                content_json = {
                    "content": "",
                    "audio_url": ""
                }
            elif question_type == 2:  # listening
                content_json = [
                    {
                        "text": {
                            "content": "",
                            "audio_url": ""
                        },
                        "questions": [
                            {"content": "", "audio_url": ""},
                            {"content": "", "audio_url": ""}
                        ]
                    },
                    {
                        "text": {
                            "content": "",
                            "audio_url": ""
                        },
                        "questions": [
                            {"content": "", "audio_url": ""},
                            {"content": "", "audio_url": ""}
                        ]
                    },
                    {
                        "text": {
                            "content": "",
                            "audio_url": ""
                        },
                        "questions": [
                            {"content": "", "audio_url": ""},
                            {"content": "", "audio_url": ""}
                        ]
                    }
                ]

        validate_question_content(question_type, content_json)

        mapped_data = {
            "title": question_data["title"],
            "question_type": question_type,
            "usage_type": usage_type,
            "difficulty": difficulty,
            "content_json": content_json,
            "is_active": True
        }

        question = self.repository.create(mapped_data)

        # Format response
        mode_str = "practice" if usage_type == 1 else "exam"
        type_str = {1: "imitation", 2: "listening", 3: "answering", 4: "retelling"}.get(question_type, "imitation")
        difficulty_float = (difficulty - 1) / 4.0

        return {
            "id": question.id,
            "title": question.title,
            "mode": mode_str,
            "type": type_str,
            "difficulty": question.difficulty,  # Return original 1-5 value
            "difficulty_float": difficulty_float,  # Keep for backward compatibility
            "is_active": question.is_active,
            "usage_type": question.usage_type,
            "created_at": question.created_at.isoformat() if question.created_at else None
        }

    def _extract_texts_from_content_json(self, content_json: Any, question_type: int) -> List[str]:
        """Extract all text content from content_json for TTS generation"""
        texts = []
        
        if question_type == 1:  # imitation
            if isinstance(content_json, dict) and "content" in content_json:
                text = content_json["content"]
                if text and text.strip():
                    texts.append(text.strip())
        
        elif question_type == 2:  # listening
            if isinstance(content_json, list):
                for dialogue in content_json:
                    if isinstance(dialogue, dict):
                        # Extract dialogue text
                        if "text" in dialogue and isinstance(dialogue["text"], dict):
                            text = dialogue["text"].get("content", "")
                            if text and text.strip():
                                texts.append(text.strip())
                        # Extract question texts
                        if "questions" in dialogue and isinstance(dialogue["questions"], list):
                            for q in dialogue["questions"]:
                                if isinstance(q, dict):
                                    q_text = q.get("content", "")
                                    if q_text and q_text.strip():
                                        texts.append(q_text.strip())
        
        elif question_type == 3:  # answering
            if isinstance(content_json, dict):
                # Extract passage text
                if "text" in content_json and isinstance(content_json["text"], dict):
                    text = content_json["text"].get("content", "")
                    if text and text.strip():
                        texts.append(text.strip())
                # Extract question texts
                if "questions" in content_json and isinstance(content_json["questions"], list):
                    for q in content_json["questions"]:
                        if isinstance(q, dict):
                            q_text = q.get("content", "")
                            if q_text and q_text.strip():
                                texts.append(q_text.strip())
        
        elif question_type == 4:  # retelling
            if isinstance(content_json, dict):
                # Extract theme and example (usually not for TTS, but include if needed)
                if "text" in content_json and isinstance(content_json["text"], dict):
                    theme = content_json["text"].get("theme", "")
                    example = content_json["text"].get("example", "")
                    # Usually questions are in Chinese, so we might not need TTS for theme/example
                # Extract question texts
                if "questions" in content_json and isinstance(content_json["questions"], list):
                    for q in content_json["questions"]:
                        if isinstance(q, dict):
                            q_text = q.get("content", "")
                            if q_text and q_text.strip():
                                texts.append(q_text.strip())
        
        return texts

    def _generate_audio_for_text(self, text: str, question_id: int, index: int, raise_on_failure: bool = False) -> Tuple[str, Optional[float]]:
        """Generate audio for a single text and upload to MinIO.
        Returns (audio_url, duration_seconds).
        When raise_on_failure=True (e.g. single-segment API), re-raise with real error; otherwise return ('', None)."""
        try:
            # Generate audio using TTS
            audio_data = self.tts_service.synthesize(text)

            # 🔥 计算音频时长（使用临时文件）
            duration = None
            file_extension = self.tts_service.format or "mp3"
            try:
                with tempfile.NamedTemporaryFile(delete=False, suffix=f'.{file_extension}') as tmp_file:
                    tmp_file.write(audio_data)
                    tmp_file_path = tmp_file.name

                try:
                    audio_tag = TinyTag.get(tmp_file_path)
                    duration = audio_tag.duration
                    print(f"[TTS] Audio duration for question {question_id}, segment {index}: {duration:.2f}s")
                finally:
                    os.unlink(tmp_file_path)  # 删除临时文件
            except Exception as e:
                print(f"[TTS] Warning: Failed to calculate audio duration: {str(e)}")

            # Generate object name
            object_name = f"questions/{question_id}/audio_{index}.{file_extension}"

            # Upload to MinIO
            audio_url = self.storage_service.upload_file(
                audio_data,
                object_name,
                content_type=f"audio/{file_extension}" if file_extension != "pcm" else "audio/pcm"
            )

            return audio_url, duration
        except Exception as e:
            if raise_on_failure:
                raise
            # Log error but don't fail the update (e.g. during batch save)
            print(f"Failed to generate audio for text: {str(e)}")
            return "", None

    def generate_audio_for_question(self, question_id: int, text: str, index: int) -> Dict[str, Any]:
        """Generate audio for a single text segment (for admin debug). Returns dict with audio_url and duration."""
        question = self.repository.get(question_id)
        if not question:
            raise NotFoundException("题目不存在")
        if not text or not text.strip():
            raise BadRequestException("文本不能为空")
        try:
            audio_url, duration = self._generate_audio_for_text(text.strip(), question_id, index, raise_on_failure=True)
        except Exception as e:
            raise BadRequestException(f"语音生成失败: {str(e)}")
        if not audio_url:
            raise BadRequestException("语音生成失败")
        return {"audio_url": audio_url, "duration": round(duration, 2) if duration else None}

    def _update_audio_urls_in_content_json(
        self,
        content_json: Any,
        question_type: int,
        question_id: int,
        audio_data: Dict[int, Dict[str, Any]]
    ) -> Any:
        """Update audio_url and duration fields in content_json with generated data.
        audio_data format: {index: {"audio_url": "...", "duration": 15.5}}"""
        if not audio_data:
            return content_json

        import copy
        updated_json = copy.deepcopy(content_json)
        url_index = 0

        if question_type == 1:  # imitation
            if isinstance(updated_json, dict) and "content" in updated_json:
                if url_index in audio_data:
                    updated_json["audio_url"] = audio_data[url_index]["audio_url"]
                    # 🔥 保存音频时长
                    if audio_data[url_index].get("duration") is not None:
                        updated_json["duration"] = round(audio_data[url_index]["duration"], 2)
                    url_index += 1

        elif question_type == 2:  # listening
            if isinstance(updated_json, list):
                for dialogue in updated_json:
                    if isinstance(dialogue, dict):
                        # Update dialogue text audio_url and duration
                        if "text" in dialogue and isinstance(dialogue["text"], dict):
                            if url_index in audio_data:
                                dialogue["text"]["audio_url"] = audio_data[url_index]["audio_url"]
                                # 🔥 保存音频时长
                                if audio_data[url_index].get("duration") is not None:
                                    dialogue["text"]["duration"] = round(audio_data[url_index]["duration"], 2)
                                url_index += 1
                        # Update question audio_urls and durations
                        if "questions" in dialogue and isinstance(dialogue["questions"], list):
                            for q in dialogue["questions"]:
                                if isinstance(q, dict):
                                    if url_index in audio_data:
                                        q["audio_url"] = audio_data[url_index]["audio_url"]
                                        # 🔥 保存音频时长
                                        if audio_data[url_index].get("duration") is not None:
                                            q["duration"] = round(audio_data[url_index]["duration"], 2)
                                        url_index += 1

        elif question_type == 3:  # answering
            if isinstance(updated_json, dict):
                # Update passage text audio_url and duration
                if "text" in updated_json and isinstance(updated_json["text"], dict):
                    if url_index in audio_data:
                        updated_json["text"]["audio_url"] = audio_data[url_index]["audio_url"]
                        # 🔥 保存音频时长
                        if audio_data[url_index].get("duration") is not None:
                            updated_json["text"]["duration"] = round(audio_data[url_index]["duration"], 2)
                        url_index += 1
                # Update question audio_urls and durations
                if "questions" in updated_json and isinstance(updated_json["questions"], list):
                    for q in updated_json["questions"]:
                        if isinstance(q, dict):
                            if url_index in audio_data:
                                q["audio_url"] = audio_data[url_index]["audio_url"]
                                # 🔥 保存音频时长
                                if audio_data[url_index].get("duration") is not None:
                                    q["duration"] = round(audio_data[url_index]["duration"], 2)
                                url_index += 1

        elif question_type == 4:  # retelling
            if isinstance(updated_json, dict):
                # Update question audio_urls and durations
                if "questions" in updated_json and isinstance(updated_json["questions"], list):
                    for q in updated_json["questions"]:
                        if isinstance(q, dict):
                            if url_index in audio_data:
                                q["audio_url"] = audio_data[url_index]["audio_url"]
                                # 🔥 保存音频时长
                                if audio_data[url_index].get("duration") is not None:
                                    q["duration"] = round(audio_data[url_index]["duration"], 2)
                                url_index += 1

        return updated_json

    def _has_text_changed(self, old_content_json: Any, new_content_json: Any, question_type: int) -> bool:
        """Check if text content has changed"""
        old_texts = self._extract_texts_from_content_json(old_content_json, question_type)
        new_texts = self._extract_texts_from_content_json(new_content_json, question_type)
        
        if len(old_texts) != len(new_texts):
            return True
        
        for old_text, new_text in zip(old_texts, new_texts):
            if old_text != new_text:
                return True
        
        return False

    def update_question(self, question_id: int, question_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update question"""
        question = self.repository.get(question_id)
        if not question:
            raise NotFoundException("题目不存在")

        # Get original content_json for comparison
        original_content_json = question.content_json
        original_question_type = question.question_type

        mapped_data = {}
        new_content_json = None

        if "title" in question_data:
            mapped_data["title"] = question_data["title"]

        if "mode" in question_data:
            mode_map = {"practice": 1, "exam": 2}
            mapped_data["usage_type"] = mode_map.get(question_data["mode"], 0)

        if "type" in question_data:
            requested_question_type = resolve_question_type(question_data["type"])
            if requested_question_type != original_question_type:
                current_type = ID_TO_TYPE.get(original_question_type, str(original_question_type))
                raise BadRequestException(
                    f"已创建题目的题型不可修改（当前题型：{current_type}）"
                )

        if "difficulty" in question_data:
            difficulty_value = question_data["difficulty"]
            # Support both 0-1 float (for backward compatibility) and 1-5 integer
            if isinstance(difficulty_value, float) and 0 <= difficulty_value <= 1:
                # Legacy format: 0-1 float, convert to 1-5 integer
                mapped_data["difficulty"] = int(difficulty_value * 4) + 1
            elif isinstance(difficulty_value, (int, float)) and 1 <= difficulty_value <= 5:
                # New format: 1-5 integer
                mapped_data["difficulty"] = int(difficulty_value)
            # If invalid, skip updating difficulty

        # Check if content_json is being updated
        if "content_json" in question_data:
            new_content_json = question_data["content_json"]
            validate_question_content(original_question_type, new_content_json)
            mapped_data["content_json"] = new_content_json
            
            # Check if text content has changed
            question_type_for_check = mapped_data.get("question_type", original_question_type)
            if self._has_text_changed(original_content_json, new_content_json, question_type_for_check):
                # Generate audio for changed texts
                try:
                    texts = self._extract_texts_from_content_json(new_content_json, question_type_for_check)
                    audio_data = {}  # 🔥 改为存储 audio_url 和 duration

                    for index, text in enumerate(texts):
                        if text and text.strip():
                            audio_url, duration = self._generate_audio_for_text(text, question_id, index)
                            if audio_url:
                                audio_data[index] = {
                                    "audio_url": audio_url,
                                    "duration": round(duration, 2) if duration else None
                                }

                    # Update content_json with audio URLs and durations
                    if audio_data:
                        updated_content_json = self._update_audio_urls_in_content_json(
                            new_content_json,
                            question_type_for_check,
                            question_id,
                            audio_data  # 🔥 传递 audio_data 而不是 audio_urls
                        )
                        mapped_data["content_json"] = updated_content_json
                except Exception as e:
                    # Log error but continue with update
                    print(f"Failed to generate audio during question update: {str(e)}")

        updated_question = self.repository.update(question_id, mapped_data)
        if not updated_question:
            raise NotFoundException("题目不存在")

        # Format response
        # Convert usage_type back to mode string
        mode_str = None
        if updated_question.usage_type == 1:
            mode_str = "practice"
        elif updated_question.usage_type == 2:
            mode_str = "exam"
        # If usage_type is 0, mode_str remains None (which is fine for response)
        type_str = {1: "imitation", 2: "listening", 3: "answering", 4: "retelling"}.get(updated_question.question_type, "imitation")
        difficulty_float = (updated_question.difficulty - 1) / 4.0

        return {
            "id": updated_question.id,
            "title": updated_question.title,
            "mode": mode_str,
            "type": type_str,
            "difficulty": updated_question.difficulty,  # Return original 1-5 value
            "difficulty_float": difficulty_float,  # Keep for backward compatibility
            "is_active": updated_question.is_active,
            "usage_type": updated_question.usage_type,
            "created_at": updated_question.created_at.isoformat() if updated_question.created_at else None
        }

    def delete_question(self, question_id: int) -> None:
        """Delete a question"""
        if not self.repository.delete(question_id):
            raise NotFoundException("题目不存在")
