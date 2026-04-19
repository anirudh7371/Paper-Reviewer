"""Tests for vector store service."""

import pytest
from src.services.vector_store import VectorStore


@pytest.fixture
def vector_store():
    """Create vector store instance."""
    # Use in-memory for testing
    return VectorStore()


def test_vector_store_initialization(vector_store):
    """Test vector store initializes correctly."""
    assert vector_store is not None
    assert vector_store.client is not None
    assert vector_store.collection is not None


def test_upsert_and_search(vector_store):
    """Test upserting chunks and searching."""
    # Prepare test data
    paper_id = "test-paper-1"
    chunks = [
        {"text": "This is the first chunk.", "chunk_index": 0, "section": "introduction"},
        {"text": "This is the second chunk.", "chunk_index": 1, "section": "methods"},
    ]
    
    # Create dummy embeddings (384 dimensions for all-MiniLM-L6-v2)
    embeddings = [[0.1] * 384, [0.2] * 384]
    
    # Upsert
    vector_store.upsert_chunks(paper_id, chunks, embeddings)
    
    # Search
    query_embedding = [0.15] * 384
    results = vector_store.search(query_embedding, top_k=2)
    
    assert len(results) > 0
    assert "text" in results[0]
    assert "metadata" in results[0]


def test_get_paper_chunk_count(vector_store):
    """Test getting chunk count for paper."""
    paper_id = "test-paper-count"
    chunks = [
        {"text": "Chunk 1", "chunk_index": 0, "section": "intro"},
        {"text": "Chunk 2", "chunk_index": 1, "section": "intro"},
        {"text": "Chunk 3", "chunk_index": 2, "section": "methods"},
    ]
    embeddings = [[0.1] * 384] * 3
    
    vector_store.upsert_chunks(paper_id, chunks, embeddings)
    
    count = vector_store.get_paper_chunk_count(paper_id)
    assert count == 3


def test_delete_paper(vector_store):
    """Test deleting paper."""
    paper_id = "test-paper-delete"
    chunks = [{"text": "Test chunk", "chunk_index": 0, "section": "test"}]
    embeddings = [[0.1] * 384]
    
    # Insert
    vector_store.upsert_chunks(paper_id, chunks, embeddings)
    assert vector_store.get_paper_chunk_count(paper_id) == 1
    
    # Delete
    vector_store.delete_paper(paper_id)
    assert vector_store.get_paper_chunk_count(paper_id) == 0


def test_search_with_paper_filter(vector_store):
    """Test searching with paper ID filter."""
    # Add chunks for two different papers
    paper1_chunks = [{"text": "Paper 1 content", "chunk_index": 0, "section": "intro"}]
    paper2_chunks = [{"text": "Paper 2 content", "chunk_index": 0, "section": "intro"}]
    
    vector_store.upsert_chunks("paper-1", paper1_chunks, [[0.1] * 384])
    vector_store.upsert_chunks("paper-2", paper2_chunks, [[0.2] * 384])
    
    # Search only in paper-1
    results = vector_store.search([0.15] * 384, top_k=5, paper_ids=["paper-1"])
    
    assert len(results) > 0
    assert all(r["metadata"]["paper_id"] == "paper-1" for r in results)
