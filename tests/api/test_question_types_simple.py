"""
Simple test for question types voice parameter functionality
"""
import pytest


def test_preface_synthesize_request_model():
    """Test that PrefaceSynthesizeRequest model works correctly"""
    from app.api.v1.endpoints.question_types import PrefaceSynthesizeRequest

    # Test without voice parameter
    request = PrefaceSynthesizeRequest()
    assert request.voice is None

    # Test with voice parameter
    request = PrefaceSynthesizeRequest(voice="xiaoyun")
    assert request.voice == "xiaoyun"


def test_available_voices_import():
    """Test that AVAILABLE_VOICES can be imported"""
    from app.api.v1.endpoints.tts import AVAILABLE_VOICES
    assert len(AVAILABLE_VOICES) > 0
    assert all("code" in voice and "name" in voice for voice in AVAILABLE_VOICES)