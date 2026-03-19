import io
import pytest
from unittest.mock import patch

from models.schemas import DetectionResult

def test_health_check(client):
    """1. GET /health -> assert 200, assert body has 'status'"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert data["status"] == "ok"

@patch("routers.image.detect_image")
def test_detect_image_valid_jpg(mock_detect, client):
    """2. POST /detect/image with valid JPG -> assert 200, assert prediction in ['Real', 'AI-Generated']"""
    # Mocking the actual model inference loop so we don't need a real image format or GPU overhead
    mock_detect.return_value = {
        "prediction": "Real",
        "confidence": 0.99,
        "explanation": "Test explanation"
    }
    
    # Needs to be a valid file based on our validation
    fake_img = io.BytesIO(b"dummy image data")
    response = client.post("/detect/image", files={"file": ("test.jpg", fake_img, "image/jpeg")})
    
    assert response.status_code == 200
    data = response.json()
    assert data["prediction"] in ["Real", "AI-Generated"]
    assert data["file_type"] == "image"

def test_detect_image_invalid_extension(client):
    """3. POST /detect/image with a .txt file -> assert 400"""
    fake_text = io.BytesIO(b"Hello world")
    response = client.post("/detect/image", files={"file": ("test.txt", fake_text, "text/plain")})
    
    assert response.status_code == 400
    assert "Unsupported image extension" in response.json().get("detail", "")

def test_detect_image_oversized_file(client):
    """4. POST /detect/image with file over 10MB -> assert 400"""
    fake_large_img = io.BytesIO(b"0" * (11 * 1024 * 1024)) # 11 MB
    response = client.post("/detect/image", files={"file": ("large.jpg", fake_large_img, "image/jpeg")})
    
    assert response.status_code == 400
    assert "Image too large" in response.json().get("detail", "")

@patch("routers.text.detect_text")
def test_detect_text_valid(mock_detect, client):
    """5. POST /detect/text with valid long string -> assert 200, prediction in ['Human', 'AI-Generated']"""
    mock_detect.return_value = {
        "prediction": "Human",
        "confidence": 0.95,
        "explanation": "Test valid string explanation"
    }

    valid_text = "This is a sufficiently long test string that satisfies the minimum 50 characters requirement."
    response = client.post("/detect/text", json={"content": valid_text})
    
    assert response.status_code == 200
    data = response.json()
    assert data["prediction"] in ["Human", "AI-Generated"]
    assert data["file_type"] == "text"

def test_detect_text_empty(client):
    """6. POST /detect/text with empty string -> assert 400 (or 422 if MinLength trips)"""
    response = client.post("/detect/text", json={"content": ""})
    
    # We allow 422 because Pydantic will catch the `min_length=1` rule first
    # Or 400 if our ValueError validation caught it
    assert response.status_code in [400, 422]

def test_detect_text_too_short(client):
    """7. POST /detect/text with string under 50 chars -> assert 400"""
    short_text = "Too short."
    response = client.post("/detect/text", json={"content": short_text})
    
    assert response.status_code == 400
    assert "Text too short" in response.json().get("detail", "")

@patch("routers.video.detect_video")
def test_detect_video_valid_mp4(mock_detect, client):
    """8. POST /detect/video with valid mp4 -> assert 200"""
    mock_detect.return_value = {
        "prediction": "AI-Generated",
        "confidence": 0.88,
        "explanation": "Mock video explanation"
    }

    fake_video = io.BytesIO(b"dummy video data")
    response = client.post("/detect/video", files={"file": ("test.mp4", fake_video, "video/mp4")})
    
    assert response.status_code == 200
    data = response.json()
    assert data["prediction"] in ["Real", "AI-Generated"]
    assert data["file_type"] == "video"

def test_detect_video_invalid_extension(client):
    """9. POST /detect/video with .txt file -> assert 400"""
    fake_text = io.BytesIO(b"Not a video")
    response = client.post("/detect/video", files={"file": ("test.txt", fake_text, "text/plain")})
    
    assert response.status_code == 400
    assert "Unsupported video extension" in response.json().get("detail", "")

def test_recent_detections(client, mock_supabase):
    """10. GET /detections -> assert 200, assert returns a list"""
    # Mock some data structure 
    mock_supabase["recent"].return_value = [
        {"id": "1", "prediction": "Human", "confidence": 0.9, "file_type": "text"}
    ]
    
    response = client.get("/detections")
    
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert isinstance(data["data"], list)
