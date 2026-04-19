"""Paper manager service orchestrating all paper operations."""

import logging
import uuid
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
from src.services import (
    PDFProcessor,
    EmbeddingService,
    VectorStore,
    S3StorageService,
    LLMService,
)
from src.models import PaperMetadata, ProcessingStatus

logger = logging.getLogger(__name__)


class PaperManager:
    """Central service managing paper lifecycle."""

    def __init__(self):
        """Initialize all services."""
        self.pdf_processor = PDFProcessor()
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStore()
        self.storage_service = S3StorageService()
        self.llm_service = LLMService()

        # In-memory metadata store (replace with database in production)
        self.papers_metadata: Dict[str, PaperMetadata] = {}

        logger.info("PaperManager initialized")

    async def process_paper(self, file_path: str, filename: str) -> PaperMetadata:
        """
        Process uploaded paper through complete pipeline.

        Args:
            file_path: Path to uploaded PDF file
            filename: Original filename

        Returns:
            Paper metadata
        """
        paper_id = str(uuid.uuid4())
        logger.info(f"Processing paper {paper_id}: {filename}")

        # Create metadata entry
        metadata = PaperMetadata(
            paper_id=paper_id,
            filename=filename,
            upload_date=datetime.now(),
            status=ProcessingStatus.PROCESSING,
        )
        self.papers_metadata[paper_id] = metadata

        try:
            # Step 1: Extract and chunk PDF
            logger.info(f"Extracting text from {filename}")
            chunks, extracted_metadata = self.pdf_processor.process_pdf(file_path)

            # Update metadata with extracted info
            if extracted_metadata.get("title"):
                metadata.title = extracted_metadata["title"]
            if extracted_metadata.get("authors"):
                metadata.authors = extracted_metadata["authors"]

            metadata.chunk_count = len(chunks)

            logger.info(f"Extracted {len(chunks)} chunks")

            # Step 2: Generate embeddings
            logger.info("Generating embeddings")
            texts = [chunk["text"] for chunk in chunks]
            embeddings = self.embedding_service.generate_embeddings(texts)

            # Step 3: Store in vector database
            logger.info("Storing vectors in ChromaDB")
            self.vector_store.upsert_chunks(paper_id, chunks, embeddings)

            # Step 4: Upload to S3 (optional, should not fail core processing)
            try:
                s3_key = self.storage_service.upload_paper(file_path, paper_id)
                if s3_key:
                    metadata.s3_key = s3_key
            except Exception as s3_error:
                logger.warning(
                    "Skipping S3 upload for %s due to error: %s",
                    paper_id,
                    str(s3_error),
                )

            # Mark as completed
            metadata.status = ProcessingStatus.COMPLETED
            self.papers_metadata[paper_id] = metadata

            logger.info(f"Successfully processed paper {paper_id}")

            return metadata

        except Exception as e:
            logger.error(f"Failed to process paper {paper_id}: {str(e)}")
            metadata.status = ProcessingStatus.FAILED
            self.papers_metadata[paper_id] = metadata
            raise

    def get_paper_metadata(self, paper_id: str) -> Optional[PaperMetadata]:
        """Get paper metadata by ID."""
        return self.papers_metadata.get(paper_id)

    def list_papers(self) -> List[PaperMetadata]:
        """List all papers."""
        return list(self.papers_metadata.values())

    def search(
        self,
        query: str,
        top_k: int = 5,
        paper_ids: Optional[List[str]] = None,
    ) -> List[Dict]:
        """
        Search for relevant chunks.

        Args:
            query: Search query
            top_k: Number of results
            paper_ids: Filter by paper IDs

        Returns:
            List of search results
        """
        # Generate query embedding
        query_embedding = self.embedding_service.generate_embedding(query)

        # Search vector store
        results = self.vector_store.search(query_embedding, top_k, paper_ids)

        return results

    def answer_question(
        self,
        question: str,
        paper_ids: Optional[List[str]] = None,
        top_k: int = 5,
    ) -> tuple[str, List[Dict]]:
        """
        Answer question based on papers.

        Args:
            question: User question
            paper_ids: Filter by paper IDs
            top_k: Number of context chunks to retrieve

        Returns:
            Tuple of (answer, source_chunks)
        """
        # Retrieve relevant context
        context_chunks = self.search(question, top_k, paper_ids)

        # Generate answer
        answer = self.llm_service.answer_question(question, context_chunks)

        return answer, context_chunks

    def summarize_paper(
        self, paper_id: str, summary_type: str = "full"
    ) -> str:
        """
        Generate paper summary.

        Args:
            paper_id: Paper ID
            summary_type: 'full' or 'abstract'

        Returns:
            Summary text
        """
        # Retrieve all chunks for paper
        metadata = self.get_paper_metadata(paper_id)
        if not metadata:
            raise ValueError(f"Paper {paper_id} not found")

        # Get chunks from vector store (retrieve with a generic query)
        query_embedding = self.embedding_service.generate_embedding("summary overview")
        chunks = self.vector_store.search(
            query_embedding,
            top_k=50,  # Get many chunks for full context
            paper_ids=[paper_id],
        )

        # Combine chunk texts
        paper_text = "\n\n".join([chunk["text"] for chunk in chunks])

        # Generate summary
        summary = self.llm_service.summarize_text(
            paper_text, summary_type, metadata.title
        )

        return summary

    def compare_papers(
        self, paper_ids: List[str], aspect: str = "overall"
    ) -> tuple[str, List[Dict]]:
        """
        Compare multiple papers.

        Args:
            paper_ids: List of paper IDs to compare
            aspect: Comparison aspect

        Returns:
            Tuple of (comparison_text, source_chunks)
        """
        # Retrieve relevant chunks for each paper based on aspect
        query_map = {
            "methodology": "research methodology approach methods",
            "findings": "results findings outcomes conclusions",
            "limitations": "limitations challenges constraints problems",
            "overall": "main contribution approach findings",
        }

        query = query_map.get(aspect, query_map["overall"])

        # Get chunks for each paper
        paper_contexts = []
        all_chunks = []

        for paper_id in paper_ids:
            query_embedding = self.embedding_service.generate_embedding(query)
            chunks = self.vector_store.search(
                query_embedding, top_k=10, paper_ids=[paper_id]
            )

            paper_contexts.append({"paper_id": paper_id, "chunks": chunks})
            all_chunks.extend(chunks)

        # Generate comparison
        comparison = self.llm_service.compare_papers(paper_contexts, aspect)

        return comparison, all_chunks

    def generate_review(self, paper_id: str) -> Dict[str, str]:
        """
        Generate peer review for paper.

        Args:
            paper_id: Paper ID

        Returns:
            Dictionary with review sections
        """
        # Get paper metadata
        metadata = self.get_paper_metadata(paper_id)
        if not metadata:
            raise ValueError(f"Paper {paper_id} not found")

        # Retrieve substantial paper content
        query_embedding = self.embedding_service.generate_embedding(
            "paper overview summary main content"
        )
        chunks = self.vector_store.search(
            query_embedding, top_k=50, paper_ids=[paper_id]
        )

        # Combine chunks
        paper_context = "\n\n".join([chunk["text"] for chunk in chunks])

        # Generate review
        review_sections = self.llm_service.generate_review(
            paper_context,
            metadata={"title": metadata.title, "authors": metadata.authors},
        )

        return review_sections

    def delete_paper(self, paper_id: str) -> bool:
        """
        Delete paper and all associated data.

        Args:
            paper_id: Paper ID

        Returns:
            True if successful
        """
        try:
            # Delete from vector store
            self.vector_store.delete_paper(paper_id)

            # Delete from S3
            self.storage_service.delete_paper(paper_id)

            # Delete metadata
            if paper_id in self.papers_metadata:
                del self.papers_metadata[paper_id]

            logger.info(f"Deleted paper {paper_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to delete paper {paper_id}: {str(e)}")
            return False


# Global instance
_paper_manager: Optional[PaperManager] = None


def get_paper_manager() -> PaperManager:
    """Get or create global PaperManager instance."""
    global _paper_manager
    if _paper_manager is None:
        _paper_manager = PaperManager()
    return _paper_manager
