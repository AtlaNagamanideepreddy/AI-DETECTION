import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

import main

@pytest.fixture
def client():
    """Provides a TestClient instance for the FastAPI application."""
    # We patch the startup Supabase connect check out so that we do not try to reach Supabase
    with patch("main.get_supabase_client"):
        with TestClient(main.app) as c:
            yield c

@pytest.fixture(autouse=True)
def mock_supabase():
    """Mocks the Supabase calls globally for all tests."""
    with patch("routers.image.save_detection", new_callable=MagicMock) as mock_img_save, \
         patch("routers.text.save_detection", new_callable=MagicMock) as mock_txt_save, \
         patch("routers.video.save_detection", new_callable=MagicMock) as mock_vid_save, \
         patch("main.get_recent_detections", new_callable=MagicMock) as mock_recent:
         
        # Make the mock recent detections return an empty list by default
        mock_recent.return_value = []
        yield {
            "image_save": mock_img_save,
            "text_save": mock_txt_save,
            "video_save": mock_vid_save,
            "recent": mock_recent
        }
