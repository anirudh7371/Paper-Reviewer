"""Tests for embedding service."""

import pytest
from src.services.embeddings import EmbeddingService


@pytest.fixture
def embedding_service():
    """Create embedding service instance."""
    return EmbeddingService()


def test_embedding_service_initialization(embedding_service):
    """Test embedding service initializes correctly."""
    assert embedding_service is not None
    assert embedding_service.model is not None
    assert embedding_service.dimension > 0


def test_generate_single_embedding(embedding_service):
    """Test generating single embedding."""
    text = "This is a test sentence for embedding."
    
    embedding = embedding_service.generate_embedding(text)
    
    assert isinstance(embedding, list)
    assert len(embedding) == embedding_service.dimension
    assert all(isinstance(x, float) for x in embedding)


def test_generate_multiple_embeddings(embedding_service):
    """Test generating multiple embeddings."""
    texts = [
        "First test sentence.",
        "Second test sentence.",
        "Third test sentence.",
    ]
    
    embeddings = embedding_service.generate_embeddings(texts)
    
    assert len(embeddings) == len(texts)
    assert all(len(emb) == embedding_service.dimension for emb in embeddings)


def test_get_dimension(embedding_service):
    """Test getting embedding dimension."""
    dimension = embedding_service.get_dimension()
    
    assert isinstance(dimension, int)
    assert dimension > 0
