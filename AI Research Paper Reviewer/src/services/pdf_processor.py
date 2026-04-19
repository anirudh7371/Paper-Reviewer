"""PDF processing service for extracting and chunking academic papers."""

import re
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import pdfplumber
from langchain.text_splitter import RecursiveCharacterTextSplitter
from src.config import settings


class PDFProcessor:
    """Service for processing PDF documents."""

    def __init__(self):
        """Initialize PDF processor with text splitter."""
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
            length_function=len,
        )

    def extract_text(self, pdf_path: str) -> Tuple[str, Dict]:
        """
        Extract text from PDF file.

        Args:
            pdf_path: Path to PDF file

        Returns:
            Tuple of (full_text, metadata)
        """
        try:
            with pdfplumber.open(pdf_path) as pdf:
                # Extract text from all pages
                text_parts = []
                for page_num, page in enumerate(pdf.pages, start=1):
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(f"[Page {page_num}]\n{page_text}")

                full_text = "\n\n".join(text_parts)

                # Extract metadata from first page
                metadata = self._extract_metadata(pdf.pages[0] if pdf.pages else None)

                return full_text, metadata

        except Exception as e:
            raise ValueError(f"Failed to extract text from PDF: {str(e)}")

    def _extract_metadata(self, first_page) -> Dict:
        """
        Extract metadata from first page of paper.

        Args:
            first_page: First page of PDF

        Returns:
            Dictionary with title, authors, etc.
        """
        metadata = {"title": None, "authors": None}

        if not first_page:
            return metadata

        try:
            text = first_page.extract_text()
            lines = text.split("\n")[:20]  # Check first 20 lines

            # Simple heuristic: title is usually one of the first few lines
            # and is often in all caps or title case
            for i, line in enumerate(lines[:5]):
                line = line.strip()
                if len(line) > 10 and not line.endswith(":"):
                    metadata["title"] = line
                    break

            # Look for author patterns
            author_keywords = ["author", "by"]
            for line in lines:
                lower_line = line.lower()
                if any(keyword in lower_line for keyword in author_keywords):
                    # Extract potential author names
                    cleaned = re.sub(r"(author[s]?|by)[\s:]*", "", lower_line, flags=re.IGNORECASE)
                    if cleaned:
                        metadata["authors"] = [a.strip() for a in cleaned.split(",")]
                        break

        except Exception:
            pass  # Metadata extraction is best-effort

        return metadata

    def detect_sections(self, text: str) -> Dict[str, str]:
        """
        Detect common academic paper sections.

        Args:
            text: Full paper text

        Returns:
            Dictionary mapping section names to their content
        """
        sections = {}

        # Common section headers in academic papers
        section_patterns = [
            r"(?i)^(abstract|summary)[\s:]*$",
            r"(?i)^(introduction|background)[\s:]*$",
            r"(?i)^(related\s+work|literature\s+review)[\s:]*$",
            r"(?i)^(method[s]?|methodology|approach)[\s:]*$",
            r"(?i)^(result[s]?|finding[s]?)[\s:]*$",
            r"(?i)^(discussion|analysis)[\s:]*$",
            r"(?i)^(conclusion[s]?|summary)[\s:]*$",
            r"(?i)^(reference[s]?|bibliography)[\s:]*$",
        ]

        lines = text.split("\n")
        current_section = "introduction"
        current_content = []

        for line in lines:
            # Check if line matches any section header
            matched_section = None
            for pattern in section_patterns:
                if re.match(pattern, line.strip()):
                    # Save previous section
                    if current_content:
                        sections[current_section] = "\n".join(current_content).strip()

                    # Start new section
                    matched_section = re.sub(r"[\s:]+", "", line.strip().lower())
                    current_section = matched_section
                    current_content = []
                    break

            if not matched_section:
                current_content.append(line)

        # Save last section
        if current_content:
            sections[current_section] = "\n".join(current_content).strip()

        return sections

    def chunk_text(
        self, text: str, metadata: Optional[Dict] = None
    ) -> List[Dict[str, any]]:
        """
        Split text into chunks with metadata.

        Args:
            text: Text to chunk
            metadata: Optional metadata to attach to chunks

        Returns:
            List of chunk dictionaries with text and metadata
        """
        # Detect sections
        sections = self.detect_sections(text)

        chunks = []
        chunk_index = 0

        # If we have sections, process each separately
        if len(sections) > 1:
            for section_name, section_text in sections.items():
                if not section_text.strip():
                    continue

                section_chunks = self.text_splitter.split_text(section_text)

                for chunk_text in section_chunks:
                    chunk_data = {
                        "text": chunk_text,
                        "chunk_index": chunk_index,
                        "section": section_name,
                        "page_num": self._extract_page_num(chunk_text),
                    }

                    if metadata:
                        chunk_data.update(metadata)

                    chunks.append(chunk_data)
                    chunk_index += 1
        else:
            # No clear sections found, chunk the whole text
            text_chunks = self.text_splitter.split_text(text)

            for chunk_text in text_chunks:
                chunk_data = {
                    "text": chunk_text,
                    "chunk_index": chunk_index,
                    "section": "unknown",
                    "page_num": self._extract_page_num(chunk_text),
                }

                if metadata:
                    chunk_data.update(metadata)

                chunks.append(chunk_data)
                chunk_index += 1

        return chunks

    def _extract_page_num(self, chunk_text: str) -> Optional[int]:
        """Extract page number from chunk text if present."""
        match = re.search(r"\[Page (\d+)\]", chunk_text)
        if match:
            return int(match.group(1))
        return None

    def process_pdf(self, pdf_path: str) -> Tuple[List[Dict], Dict]:
        """
        Complete PDF processing pipeline.

        Args:
            pdf_path: Path to PDF file

        Returns:
            Tuple of (chunks, metadata)
        """
        # Extract text and metadata
        full_text, metadata = self.extract_text(pdf_path)

        # Chunk text with metadata
        chunks = self.chunk_text(full_text, metadata)

        return chunks, metadata
