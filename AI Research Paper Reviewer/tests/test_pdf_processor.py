"""Tests for PDF processor service."""

import pytest
from pathlib import Path
from src.services.pdf_processor import PDFProcessor


@pytest.fixture
def pdf_processor():
    """Create PDF processor instance."""
    return PDFProcessor()


def test_pdf_processor_initialization(pdf_processor):
    """Test PDF processor initializes correctly."""
    assert pdf_processor is not None
    assert pdf_processor.text_splitter is not None


def test_detect_sections(pdf_processor):
    """Test section detection."""
    sample_text = """
    Abstract
    This is the abstract section of the paper.
    
    Introduction
    This is the introduction with background information.
    
    Methods
    This describes the methodology used.
    
    Results
    These are the findings.
    
    Conclusion
    Final thoughts and summary.
    """
    
    sections = pdf_processor.detect_sections(sample_text)
    
    assert "abstract" in sections
    assert "introduction" in sections
    assert "methods" in sections or "methodology" in sections
    assert "results" in sections or "findings" in sections
    assert "conclusion" in sections


def test_chunk_text(pdf_processor):
    """Test text chunking."""
    sample_text = "This is a test paragraph. " * 200  # Create long text
    
    chunks = pdf_processor.chunk_text(sample_text)
    
    assert len(chunks) > 0
    assert all("text" in chunk for chunk in chunks)
    assert all("chunk_index" in chunk for chunk in chunks)
    assert all(isinstance(chunk["chunk_index"], int) for chunk in chunks)


def test_chunk_with_metadata(pdf_processor):
    """Test chunking preserves metadata."""
    sample_text = "Sample text for testing."
    metadata = {"title": "Test Paper", "authors": ["Author 1"]}
    
    chunks = pdf_processor.chunk_text(sample_text, metadata)
    
    assert len(chunks) > 0
    assert chunks[0]["title"] == "Test Paper"
    assert chunks[0]["authors"] == ["Author 1"]


def test_extract_page_num(pdf_processor):
    """Test page number extraction."""
    chunk_text = "[Page 5]\nThis is content from page 5."
    page_num = pdf_processor._extract_page_num(chunk_text)
    
    assert page_num == 5


def test_extract_page_num_none(pdf_processor):
    """Test page number extraction when no page marker."""
    chunk_text = "This is content without page marker."
    page_num = pdf_processor._extract_page_num(chunk_text)
    
    assert page_num is None
