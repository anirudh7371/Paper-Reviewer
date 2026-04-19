"""FastAPI application for Research Paper Reviewer API."""

import logging
import shutil
from pathlib import Path
from typing import List
from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn

from src.config import settings
from src.models import (
    PaperUploadResponse,
    PaperMetadata,
    SearchRequest,
    SearchResponse,
    SearchResult,
    QARequest,
    QAResponse,
    SummaryRequest,
    SummaryResponse,
    ComparisonRequest,
    ComparisonResponse,
    ReviewResponse,
    ProcessingStatus,
)
from src.services.paper_manager import get_paper_manager

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Research Paper Reviewer API",
    description="RAG-based research paper analysis using Google Gemini",
    version="0.1.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create temp directory for uploads
UPLOAD_DIR = Path("./uploaded_papers")
UPLOAD_DIR.mkdir(exist_ok=True)


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    logger.info("Starting Research Paper Reviewer API")
    # Initialize paper manager (creates all services)
    get_paper_manager()
    logger.info("All services initialized")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "Research Paper Reviewer API",
        "version": "0.1.0",
        "status": "operational",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "environment": settings.app_env}


@app.post("/papers", response_model=PaperUploadResponse)
async def upload_paper(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    """
    Upload a research paper PDF for processing.

    Args:
        file: PDF file to upload

    Returns:
        Upload response with paper ID and status
    """
    # Validate file
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    if file.size and file.size > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size: {settings.max_upload_size_mb}MB",
        )

    try:
        # Save uploaded file temporarily
        file_path = UPLOAD_DIR / file.filename
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        logger.info(f"Received upload: {file.filename}")

        # Get paper manager
        paper_manager = get_paper_manager()

        # Process in background
        async def process_paper_task():
            try:
                await paper_manager.process_paper(str(file_path), file.filename)
                # Clean up temp file after processing
                file_path.unlink(missing_ok=True)
            except Exception as e:
                logger.error(f"Background processing failed: {str(e)}")
                file_path.unlink(missing_ok=True)

        background_tasks.add_task(process_paper_task)

        # Return immediate response
        return PaperUploadResponse(
            paper_id="processing",
            filename=file.filename,
            status=ProcessingStatus.PENDING,
            message="Paper upload received and queued for processing",
        )

    except Exception as e:
        logger.error(f"Upload failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@app.get("/papers", response_model=List[PaperMetadata])
async def list_papers():
    """
    List all uploaded papers.

    Returns:
        List of paper metadata
    """
    try:
        paper_manager = get_paper_manager()
        papers = paper_manager.list_papers()
        return papers

    except Exception as e:
        logger.error(f"Failed to list papers: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/papers/{paper_id}", response_model=PaperMetadata)
async def get_paper(paper_id: str):
    """
    Get paper metadata and processing status.

    Args:
        paper_id: Paper identifier

    Returns:
        Paper metadata
    """
    try:
        paper_manager = get_paper_manager()
        metadata = paper_manager.get_paper_metadata(paper_id)

        if not metadata:
            raise HTTPException(status_code=404, detail="Paper not found")

        return metadata

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get paper: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/papers/search", response_model=SearchResponse)
async def search_papers(request: SearchRequest):
    """
    Semantic search across papers.

    Args:
        request: Search request with query and filters

    Returns:
        Search results
    """
    try:
        paper_manager = get_paper_manager()
        results = paper_manager.search(
            request.query, request.top_k, request.paper_ids
        )

        # Format results
        search_results = [
            SearchResult(
                paper_id=r["metadata"]["paper_id"],
                chunk_text=r["text"],
                section=r["metadata"].get("section"),
                page_num=r["metadata"].get("page_num"),
                relevance_score=r["score"],
            )
            for r in results
        ]

        return SearchResponse(
            query=request.query,
            results=search_results,
            total_results=len(search_results),
        )

    except Exception as e:
        logger.error(f"Search failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/papers/qa", response_model=QAResponse)
async def ask_question(request: QARequest):
    """
    Ask a question about papers.

    Args:
        request: Q&A request with question and optional paper filter

    Returns:
        Answer with source citations
    """
    try:
        paper_manager = get_paper_manager()
        answer, sources = paper_manager.answer_question(
            request.question, request.paper_ids
        )

        # Format sources
        source_results = [
            SearchResult(
                paper_id=s["metadata"]["paper_id"],
                chunk_text=s["text"],
                section=s["metadata"].get("section"),
                page_num=s["metadata"].get("page_num"),
                relevance_score=s["score"],
            )
            for s in sources
        ]

        return QAResponse(
            question=request.question, answer=answer, sources=source_results
        )

    except Exception as e:
        logger.error(f"Q&A failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/papers/{paper_id}/summary", response_model=SummaryResponse)
async def summarize_paper(paper_id: str, request: SummaryRequest = None):
    """
    Generate paper summary.

    Args:
        paper_id: Paper identifier
        request: Summary request with type preference

    Returns:
        Paper summary
    """
    try:
        # Default to full summary if no request body
        summary_type = "full"
        if request:
            summary_type = request.summary_type

        paper_manager = get_paper_manager()
        summary = paper_manager.summarize_paper(paper_id, summary_type)

        return SummaryResponse(
            paper_id=paper_id, summary_type=summary_type, summary=summary
        )

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Summarization failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/papers/compare", response_model=ComparisonResponse)
async def compare_papers(request: ComparisonRequest):
    """
    Compare multiple papers.

    Args:
        request: Comparison request with paper IDs and aspect

    Returns:
        Comparison analysis
    """
    try:
        if len(request.paper_ids) < 2:
            raise HTTPException(
                status_code=400, detail="At least 2 papers required for comparison"
            )

        paper_manager = get_paper_manager()
        comparison, sources = paper_manager.compare_papers(
            request.paper_ids, request.aspect
        )

        # Format sources
        source_results = [
            SearchResult(
                paper_id=s["metadata"]["paper_id"],
                chunk_text=s["text"],
                section=s["metadata"].get("section"),
                page_num=s["metadata"].get("page_num"),
                relevance_score=s["score"],
            )
            for s in sources[:10]  # Limit sources in response
        ]

        return ComparisonResponse(
            paper_ids=request.paper_ids,
            aspect=request.aspect,
            comparison=comparison,
            sources=source_results,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Comparison failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/papers/{paper_id}/review", response_model=ReviewResponse)
async def generate_review(paper_id: str):
    """
    Generate peer review for paper.

    Args:
        paper_id: Paper identifier

    Returns:
        Structured peer review
    """
    try:
        paper_manager = get_paper_manager()
        review_sections = paper_manager.generate_review(paper_id)

        return ReviewResponse(
            paper_id=paper_id,
            review=review_sections.get("full_review", ""),
            sections=review_sections,
        )

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Review generation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/papers/{paper_id}")
async def delete_paper(paper_id: str):
    """
    Delete a paper and all associated data.

    Args:
        paper_id: Paper identifier

    Returns:
        Success message
    """
    try:
        paper_manager = get_paper_manager()
        success = paper_manager.delete_paper(paper_id)

        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete paper")

        return {"message": f"Paper {paper_id} deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run(
        "src.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.app_env == "development",
    )
