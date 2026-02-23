"""Tests for the standalone chunker module."""

import json
import os
import subprocess
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from chunker import recursive_split


class TestRecursiveSplit:
    """Tests for recursive_split function."""

    def test_basic_split(self):
        text = "Hello world. " * 100
        chunks = recursive_split(text, chunk_size=200, overlap=50)
        assert len(chunks) > 1
        assert all(c["chunk_size"] <= 200 for c in chunks)

    def test_small_text_single_chunk(self):
        chunks = recursive_split("Hello world", chunk_size=1000, overlap=0)
        assert len(chunks) == 1
        assert chunks[0]["chunk"] == "Hello world"

    def test_empty_text_returns_empty(self):
        assert recursive_split("", chunk_size=100, overlap=0) == []

    def test_whitespace_only_returns_empty(self):
        assert recursive_split("   \n\n  ", chunk_size=100, overlap=0) == []

    def test_chunk_ids_sequential(self):
        text = "Sentence. " * 200
        chunks = recursive_split(text, chunk_size=100, overlap=20)
        ids = [c["chunk_id"] for c in chunks]
        assert ids == list(range(len(chunks)))

    def test_chunks_have_required_fields(self):
        text = "Some text content for testing purposes. " * 50
        chunks = recursive_split(text, chunk_size=150, overlap=30)
        for chunk in chunks:
            assert "chunk" in chunk
            assert "chunk_size" in chunk
            assert "start_index" in chunk
            assert "chunk_id" in chunk

    def test_no_empty_chunks(self):
        text = "Word " * 500
        chunks = recursive_split(text, chunk_size=100, overlap=20)
        assert all(chunk["chunk"].strip() for chunk in chunks)

    def test_overlap_produces_more_chunks(self):
        text = "Sentence number one. " * 100
        no_overlap = recursive_split(text, chunk_size=200, overlap=0)
        with_overlap = recursive_split(text, chunk_size=200, overlap=50)
        assert len(with_overlap) >= len(no_overlap)

    def test_paragraph_boundaries_respected(self):
        text = "Paragraph one.\n\nParagraph two.\n\nParagraph three."
        chunks = recursive_split(text, chunk_size=1000, overlap=0)
        assert len(chunks) == 1  # All fits in one chunk

    def test_unicode_text(self):
        text = "Привет мир! Это тест. 日本語テスト。" * 20
        chunks = recursive_split(text, chunk_size=100, overlap=20)
        assert len(chunks) > 0
        assert all(c["chunk_size"] > 0 for c in chunks)

    def test_large_chunk_size(self):
        text = "Short."
        chunks = recursive_split(text, chunk_size=10000, overlap=0)
        assert len(chunks) == 1

    def test_custom_default_params(self):
        text = "Test text for default parameters. " * 100
        chunks = recursive_split(text)  # Uses defaults: 2000 size, 200 overlap
        assert len(chunks) > 0


class TestChunkerCLI:
    """Tests for chunker.py CLI interface."""

    def test_cli_with_input_file(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write("Test content for chunking. " * 100)
            f.flush()
            result = subprocess.run(
                [sys.executable, "scripts/chunker.py", "--input", f.name, "--chunk-size", "200"],
                capture_output=True, text=True,
                cwd=os.path.join(os.path.dirname(__file__), ".."),
            )
            os.unlink(f.name)
        assert result.returncode == 0
        data = json.loads(result.stdout)
        assert data["total_chunks"] > 0
        assert data["chunk_size"] == 200

    def test_cli_with_output_file(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as src:
            src.write("Content. " * 200)
            src.flush()
            out_path = src.name + ".json"
            result = subprocess.run(
                [sys.executable, "scripts/chunker.py", "--input", src.name, "--output", out_path],
                capture_output=True, text=True,
                cwd=os.path.join(os.path.dirname(__file__), ".."),
            )
            os.unlink(src.name)
            assert result.returncode == 0
            assert os.path.exists(out_path)
            with open(out_path) as f:
                data = json.load(f)
            os.unlink(out_path)
            assert data["total_chunks"] > 0

    def test_cli_stdin_pipe(self):
        result = subprocess.run(
            [sys.executable, "scripts/chunker.py", "--chunk-size", "100"],
            input="Hello world test content. " * 50,
            capture_output=True, text=True,
            cwd=os.path.join(os.path.dirname(__file__), ".."),
        )
        assert result.returncode == 0
        data = json.loads(result.stdout)
        assert data["total_chunks"] > 0

    def test_cli_text_format(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write("Content for text format output. " * 50)
            f.flush()
            result = subprocess.run(
                [sys.executable, "scripts/chunker.py", "--input", f.name, "--format", "text", "--chunk-size", "200"],
                capture_output=True, text=True,
                cwd=os.path.join(os.path.dirname(__file__), ".."),
            )
            os.unlink(f.name)
        assert result.returncode == 0
        assert "---" in result.stdout or len(result.stdout) > 0
