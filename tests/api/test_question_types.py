"""
Question Types endpoint tests
"""
import json
import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def sample_preface_data():
    """Sample preface data for testing"""
    return json.dumps([
        {
            "title_description": "Welcome to the test section",
            "audio_url": ""
        },
        {
            "title_content": "This is the second item",
            "audio_url": ""
        }
    ])


@pytest.fixture
def create_question_type(client, sample_preface_data):
    """Create a test question type"""
    response = client.post(
        "/api/v1/question-types/",
        json={
            "type_code": "test_preface",
            "type_name": "Test Preface Question Type",
            "score": 10,
            "section_counts": 1,
            "preface_text": sample_preface_data
        }
    )
    assert response.status_code == 201
    return response.json()


class TestPrefaceSynthesize:
    """Test suite for preface synthesis endpoints"""

    def test_synthesize_preface_without_voice(self, client, create_question_type):
        """Test preface synthesis without specifying voice (uses default)"""
        question_id = create_question_type["id"]

        response = client.post(
            f"/api/v1/question-types/{question_id}/preface-items/0/synthesize"
        )

        # Should succeed as it uses default voice
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert "audio_url" in data["data"]

    def test_synthesize_preface_with_valid_voice(self, client, create_question_type):
        """Test preface synthesis with a valid voice code"""
        question_id = create_question_type["id"]

        response = client.post(
            f"/api/v1/question-types/{question_id}/preface-items/0/synthesize",
            json={"voice": "xiaoyun"}
        )

        # Should succeed with the specified voice
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert "audio_url" in data["data"]

    def test_synthesize_preface_with_invalid_voice(self, client, create_question_type):
        """Test preface synthesis with an invalid voice code"""
        question_id = create_question_type["id"]

        response = client.post(
            f"/api/v1/question-types/{question_id}/preface-items/0/synthesize",
            json={"voice": "invalid_voice_code"}
        )

        # Should return 400 with error message
        assert response.status_code == 400
        data = response.json()
        assert data["code"] == 400
        assert "Invalid voice code" in data["detail"]

    def test_synthesize_preface_case_insensitive(self, client, create_question_type):
        """Test voice validation is case-insensitive"""
        question_id = create_question_type["id"]

        # Test with uppercase voice code
        response = client.post(
            f"/api/v1/question-types/{question_id}/preface-items/0/synthesize",
            json={"voice": "XIAOYUN"}  # uppercase
        )

        # Should succeed (case-insensitive validation)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert "audio_url" in data["data"]

    def test_synthesize_preface_nonexistent_question_type(self, client):
        """Test synthesis with non-existent question type"""
        response = client.post(
            "/api/v1/question-types/999/preface-items/0/synthesize"
        )

        # Should return 404
        assert response.status_code == 404

    def test_synthesize_preface_invalid_item_index(self, client, create_question_type):
        """Test synthesis with invalid item index"""
        question_id = create_question_type["id"]

        # Try to access item index 1 (should be valid), index 2 (should be invalid)
        response = client.post(
            f"/api/v1/question-types/{question_id}/preface-items/2/synthesize"
        )

        # Should return 400 for invalid item index
        assert response.status_code == 400
        data = response.json()
        assert data["code"] == 400
        assert "Invalid item index" in data["detail"]

    def test_synthesize_preface_empty_content(self, client):
        """Test synthesis with preface item that has no content"""
        # Create a question type with empty preface content
        response = client.post(
            "/api/v1/question-types/",
            json={
                "type_code": "empty_preface",
                "type_name": "Empty Preface Question Type",
                "score": 10,
                "section_counts": 1,
                "preface_text": json.dumps([{"title_description": "", "audio_url": ""}])
            }
        )
        assert response.status_code == 201

        question_id = response.json()["id"]

        response = client.post(
            f"/api/v1/question-types/{question_id}/preface-items/0/synthesize"
        )

        # Should return 400 for empty content
        assert response.status_code == 400
        data = response.json()
        assert data["code"] == 400
        assert "no content" in data["detail"]