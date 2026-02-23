"""Tests for Cloud Function (Python version)."""

import os
import sys
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "cloud-function"))


class TestGcsToN8n:
    """Tests for the gcs-to-n8n Cloud Function."""

    def _make_cloud_event(self, name="document.pdf", bucket="for_vectorization"):
        event = MagicMock()
        event.data = {
            "name": name,
            "bucket": bucket,
            "contentType": "application/pdf",
            "size": 12345,
            "timeCreated": "2024-01-15T10:00:00Z",
        }
        return event

    @patch("main.requests.post")
    def test_forwards_pdf_to_n8n(self, mock_post):
        from main import gcs_to_n8n

        mock_post.return_value = MagicMock(status_code=200)
        mock_post.return_value.raise_for_status = MagicMock()

        event = self._make_cloud_event("report.pdf")
        gcs_to_n8n(event)

        mock_post.assert_called_once()
        call_kwargs = mock_post.call_args[1]
        assert call_kwargs["json"]["name"] == "report.pdf"
        assert call_kwargs["json"]["bucket"] == "for_vectorization"

    @patch("main.requests.post")
    def test_skips_vectors_json(self, mock_post):
        from main import gcs_to_n8n

        event = self._make_cloud_event("report.vectors.json")
        gcs_to_n8n(event)

        mock_post.assert_not_called()

    @patch("main.requests.post")
    def test_forwards_with_metadata(self, mock_post):
        from main import gcs_to_n8n

        mock_post.return_value = MagicMock(status_code=200)
        mock_post.return_value.raise_for_status = MagicMock()

        event = self._make_cloud_event("test.pdf")
        gcs_to_n8n(event)

        call_kwargs = mock_post.call_args[1]
        payload = call_kwargs["json"]
        assert "contentType" in payload
        assert "size" in payload
        assert payload["size"] == 12345

    @patch("main.requests.post")
    def test_raises_on_http_error(self, mock_post):
        from main import gcs_to_n8n

        mock_post.return_value.raise_for_status.side_effect = Exception("500 Internal")

        with pytest.raises(Exception):
            gcs_to_n8n(self._make_cloud_event())
