"""Vector store service using ChromaDB."""

from typing import List, Dict, Optional
import logging
import chromadb
from chromadb.config import Settings as ChromaSettings
from src.config import settings

logger = logging.getLogger(__name__)
logging.getLogger("chromadb.telemetry.product.posthog").setLevel(logging.CRITICAL)


class VectorStore:
    """Service for storing and retrieving vectors using ChromaDB."""

    def __init__(self):
        """Initialize ChromaDB client and collection."""
        logger.info("Initializing ChromaDB")

        # Initialize persistent client
        self.client = chromadb.PersistentClient(
            path=settings.chroma_persist_directory,
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True,
            ),
        )

        # Create or get collection
        self.collection = self.client.get_or_create_collection(
            name="research_papers",
            metadata={"description": "Research paper chunks with embeddings"},
        )

        logger.info(f"ChromaDB collection initialized with {self.collection.count()} documents")

    def upsert_chunks(
        self,
        paper_id: str,
        chunks: List[Dict],
        embeddings: List[List[float]],
    ) -> None:
        """
        Insert or update paper chunks in vector store.

        Args:
            paper_id: Unique paper identifier
            chunks: List of chunk dictionaries with metadata
            embeddings: List of embedding vectors
        """
        try:
            # Prepare data for ChromaDB
            ids = [f"{paper_id}_{i}" for i in range(len(chunks))]
            documents = [chunk["text"] for chunk in chunks]

            # Prepare metadata
            metadatas = []
            for chunk in chunks:
                metadata = {
                    "paper_id": paper_id,
                    "chunk_index": chunk.get("chunk_index", 0),
                    "section": chunk.get("section", "unknown"),
                }

                # Add optional fields
                if chunk.get("page_num"):
                    metadata["page_num"] = chunk["page_num"]

                metadatas.append(metadata)

            # Upsert to collection
            self.collection.upsert(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas,
            )

            logger.info(f"Upserted {len(chunks)} chunks for paper {paper_id}")

        except Exception as e:
            logger.error(f"Failed to upsert chunks: {str(e)}")
            raise

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        paper_ids: Optional[List[str]] = None,
    ) -> List[Dict]:
        """
        Search for similar chunks.

        Args:
            query_embedding: Query vector
            top_k: Number of results to return
            paper_ids: Optional filter by paper IDs

        Returns:
            List of search results with metadata
        """
        try:
            # Prepare where filter if paper_ids provided
            where_filter = None
            if paper_ids:
                if len(paper_ids) == 1:
                    where_filter = {"paper_id": paper_ids[0]}
                else:
                    where_filter = {"paper_id": {"$in": paper_ids}}

            # Query collection
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where_filter,
                include=["documents", "metadatas", "distances"],
            )

            # Format results
            formatted_results = []
            if results and results["ids"] and results["ids"][0]:
                for i in range(len(results["ids"][0])):
                    result = {
                        "id": results["ids"][0][i],
                        "text": results["documents"][0][i],
                        "metadata": results["metadatas"][0][i],
                        "distance": results["distances"][0][i],
                        # Convert distance to similarity score (1 - normalized distance)
                        "score": 1.0 - (results["distances"][0][i] / 2.0),
                    }
                    formatted_results.append(result)

            logger.info(f"Found {len(formatted_results)} results")
            return formatted_results

        except Exception as e:
            logger.error(f"Search failed: {str(e)}")
            raise

    def delete_paper(self, paper_id: str) -> None:
        """
        Delete all chunks for a paper.

        Args:
            paper_id: Paper identifier
        """
        try:
            # Get all IDs for this paper
            results = self.collection.get(
                where={"paper_id": paper_id},
                include=["metadatas"],
            )

            if results and results["ids"]:
                self.collection.delete(ids=results["ids"])
                logger.info(f"Deleted {len(results['ids'])} chunks for paper {paper_id}")
            else:
                logger.info(f"No chunks found for paper {paper_id}")

        except Exception as e:
            logger.error(f"Failed to delete paper: {str(e)}")
            raise

    def get_paper_chunk_count(self, paper_id: str) -> int:
        """Get number of chunks for a paper."""
        try:
            results = self.collection.get(
                where={"paper_id": paper_id},
                include=[],
            )
            return len(results["ids"]) if results and results["ids"] else 0
        except Exception as e:
            logger.error(f"Failed to get chunk count: {str(e)}")
            return 0

    def list_papers(self) -> List[str]:
        """Get list of all paper IDs in the store."""
        try:
            results = self.collection.get(include=["metadatas"])

            if results and results["metadatas"]:
                paper_ids = set(meta["paper_id"] for meta in results["metadatas"])
                return list(paper_ids)

            return []
        except Exception as e:
            logger.error(f"Failed to list papers: {str(e)}")
            return []
