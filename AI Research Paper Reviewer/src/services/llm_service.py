"""LLM service using Google Gemini."""

import logging
from typing import List, Dict, Optional
import google.generativeai as genai
from tenacity import retry, stop_after_attempt, wait_exponential
from src.config import settings

logger = logging.getLogger(__name__)


class LLMService:
    """Service for interacting with Google Gemini LLM."""

    def __init__(self):
        """Initialize Gemini API."""
        genai.configure(api_key=settings.google_api_key)

        self.model_name = self._resolve_model_name(settings.llm_model)
        self.model = genai.GenerativeModel(self.model_name)
        self._model_switched = False

        # Generation config
        self.generation_config = {
            "temperature": settings.llm_temperature,
            "top_p": 0.95,
            "top_k": 40,
            "max_output_tokens": 8192,
        }

        logger.info(f"Gemini LLM initialized: {self.model_name}")

    def _normalize_model_name(self, name: str) -> str:
        """Normalize Gemini model name to API format."""
        return name if name.startswith("models/") else f"models/{name}"

    def _basename(self, name: str) -> str:
        """Return model basename without models/ prefix."""
        return name.split("models/")[-1]

    def _resolve_model_name(self, configured_model: str) -> str:
        """Resolve configured model to an available model that supports generateContent."""
        preferred = [
            configured_model,
            "gemini-2.0-flash-lite",
            "gemini-2.0-flash",
            "gemini-1.5-flash-latest",
            "gemini-1.5-flash-8b",
            "gemini-1.5-flash",
        ]

        try:
            available_models = []
            for model in genai.list_models():
                methods = getattr(model, "supported_generation_methods", []) or []
                if "generateContent" in methods:
                    available_models.append(model.name)

            if not available_models:
                fallback = self._normalize_model_name(configured_model)
                logger.warning(
                    "No generateContent models discovered via list_models. Falling back to %s",
                    fallback,
                )
                return fallback

            available_basenames = {self._basename(name): name for name in available_models}

            for candidate in preferred:
                base = self._basename(candidate)
                if base in available_basenames:
                    resolved = available_basenames[base]
                    if base != self._basename(configured_model):
                        logger.warning(
                            "Configured model '%s' unavailable. Using '%s' instead.",
                            configured_model,
                            resolved,
                        )
                    return resolved

            resolved = available_models[0]
            logger.warning(
                "No preferred Gemini model matched. Using first available model: %s",
                resolved,
            )
            return resolved

        except Exception as e:
            fallback = self._normalize_model_name(configured_model)
            logger.warning(
                "Failed to list Gemini models (%s). Falling back to %s",
                str(e),
                fallback,
            )
            return fallback

    def _is_model_not_found_error(self, error: Exception) -> bool:
        """Check whether an exception indicates model-not-found."""
        message = str(error).lower()
        return "not found" in message and "model" in message

    def _switch_to_fallback_model(self) -> bool:
        """Try switching to a different available model once during runtime."""
        if self._model_switched:
            return False

        fallback_name = self._resolve_model_name("gemini-2.0-flash-lite")
        if self._basename(fallback_name) == self._basename(self.model_name):
            self._model_switched = True
            return False

        logger.warning(
            "Switching Gemini model from %s to %s after model-not-found error",
            self.model_name,
            fallback_name,
        )
        self.model_name = fallback_name
        self.model = genai.GenerativeModel(self.model_name)
        self._model_switched = True
        return True

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
    )
    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """
        Generate text using Gemini.

        Args:
            prompt: User prompt
            system_prompt: Optional system instructions

        Returns:
            Generated text
        """
        try:
            # Combine system prompt with user prompt if provided
            full_prompt = prompt
            if system_prompt:
                full_prompt = f"{system_prompt}\n\n{prompt}"

            try:
                response = self.model.generate_content(
                    full_prompt, generation_config=self.generation_config
                )
            except Exception as model_error:
                if self._is_model_not_found_error(model_error) and self._switch_to_fallback_model():
                    response = self.model.generate_content(
                        full_prompt, generation_config=self.generation_config
                    )
                else:
                    raise

            return response.text

        except Exception as e:
            logger.error(f"Text generation failed: {str(e)}")
            raise

    def answer_question(
        self, question: str, context_chunks: List[Dict], max_context_length: int = 4000
    ) -> str:
        """
        Answer a question based on retrieved context.

        Args:
            question: User question
            context_chunks: List of relevant chunks with metadata
            max_context_length: Maximum context length in characters

        Returns:
            Answer text with citations
        """
        # Build context from chunks
        context_parts = []
        total_length = 0

        for i, chunk in enumerate(context_chunks):
            chunk_text = chunk.get("text", "")
            metadata = chunk.get("metadata", {})

            # Add citation info
            citation = f"[Source {i+1}: Paper {metadata.get('paper_id', 'unknown')}"
            if metadata.get("section"):
                citation += f", Section: {metadata['section']}"
            if metadata.get("page_num"):
                citation += f", Page: {metadata['page_num']}"
            citation += "]"

            context_part = f"{citation}\n{chunk_text}\n"

            # Check length
            if total_length + len(context_part) > max_context_length:
                break

            context_parts.append(context_part)
            total_length += len(context_part)

        context = "\n".join(context_parts)

        # Create prompt
        system_prompt = """You are an expert research assistant helping analyze academic papers.
Answer questions based ONLY on the provided context from research papers.
Always cite specific sources using the [Source N] references provided.
If the context doesn't contain enough information to answer the question, say so clearly.
Be precise, accurate, and academic in tone."""

        prompt = f"""Context from research papers:

{context}

Question: {question}

Please provide a comprehensive answer based on the context above, citing specific sources."""

        return self.generate(prompt, system_prompt)

    def summarize_text(
        self, text: str, summary_type: str = "full", title: Optional[str] = None
    ) -> str:
        """
        Generate summary of paper text.

        Args:
            text: Paper text to summarize
            summary_type: Type of summary ('full' or 'abstract')
            title: Optional paper title

        Returns:
            Summary text
        """
        if summary_type == "abstract":
            system_prompt = """You are an expert academic researcher creating concise paper summaries.
Generate a brief abstract-style summary (3-5 sentences) covering:
1. Main research question/problem
2. Key methodology
3. Primary findings
4. Main contribution"""

        else:  # full summary
            system_prompt = """You are an expert academic researcher creating comprehensive paper summaries.
Generate a detailed summary covering:
1. Introduction and motivation
2. Research questions/objectives
3. Methodology and approach
4. Key findings and results
5. Contributions and implications
6. Limitations (if mentioned)

Structure the summary with clear sections."""

        title_prefix = f"Paper Title: {title}\n\n" if title else ""
        prompt = f"""{title_prefix}Paper Content:

{text[:15000]}  

Please generate the summary."""

        return self.generate(prompt, system_prompt)

    def compare_papers(
        self, paper_contexts: List[Dict], aspect: str = "overall"
    ) -> str:
        """
        Compare multiple papers on a specific aspect.

        Args:
            paper_contexts: List of dicts with paper_id and relevant chunks
            aspect: Comparison aspect

        Returns:
            Comparison text
        """
        # Build context
        contexts = []
        for paper_ctx in paper_contexts:
            paper_id = paper_ctx["paper_id"]
            chunks = paper_ctx["chunks"]

            paper_text = f"\n=== Paper {paper_id} ===\n"
            for chunk in chunks[:5]:  # Limit chunks per paper
                paper_text += chunk.get("text", "") + "\n\n"

            contexts.append(paper_text)

        combined_context = "\n".join(contexts)

        aspect_prompts = {
            "methodology": "Compare the research methodologies and approaches used in these papers.",
            "findings": "Compare the key findings and results from these papers.",
            "limitations": "Compare the limitations and challenges discussed in these papers.",
            "overall": "Provide a comprehensive comparison of these papers, including their approaches, findings, and contributions.",
        }

        aspect_instruction = aspect_prompts.get(aspect, aspect_prompts["overall"])

        system_prompt = f"""You are an expert academic reviewer comparing multiple research papers.
{aspect_instruction}

For your comparison:
1. Identify similarities and common themes
2. Highlight key differences
3. Note unique contributions of each paper
4. Be specific and cite which paper(s) you're referring to"""

        prompt = f"""Papers to compare:

{combined_context[:12000]}

Please provide the comparison analysis."""

        return self.generate(prompt, system_prompt)

    def generate_review(self, paper_context: str, metadata: Optional[Dict] = None) -> Dict[str, str]:
        """
        Generate structured peer review of a paper.

        Args:
            paper_context: Full or substantial paper content
            metadata: Optional paper metadata (title, authors)

        Returns:
            Dictionary with review sections
        """
        title = metadata.get("title", "Unknown") if metadata else "Unknown"

        system_prompt = """You are an expert academic peer reviewer providing constructive feedback.
Generate a structured review with the following sections:

1. SUMMARY: Brief overview of the paper (2-3 sentences)
2. STRENGTHS: List key strengths and positive aspects
3. WEAKNESSES: List areas needing improvement
4. CONTRIBUTIONS: Identify novel contributions to the field
5. LIMITATIONS: Note methodological or scope limitations
6. RECOMMENDATIONS: Specific suggestions for improvement

Be constructive, specific, and academic in tone. Provide actionable feedback."""

        prompt = f"""Paper Title: {title}

Paper Content:

{paper_context[:15000]}

Please provide the structured peer review."""

        try:
            full_review = self.generate(prompt, system_prompt)

            # Attempt to parse sections
            sections = self._parse_review_sections(full_review)
            sections["full_review"] = full_review

            return sections

        except Exception as e:
            logger.error(f"Review generation failed: {str(e)}")
            return {
                "full_review": "Failed to generate review",
                "error": str(e),
            }

    def _parse_review_sections(self, review_text: str) -> Dict[str, str]:
        """Parse review text into sections."""
        sections = {
            "summary": "",
            "strengths": "",
            "weaknesses": "",
            "contributions": "",
            "limitations": "",
            "recommendations": "",
        }

        current_section = None
        lines = review_text.split("\n")

        for line in lines:
            line_lower = line.lower().strip()

            # Check for section headers
            if "summary" in line_lower and ":" in line:
                current_section = "summary"
                continue
            elif "strength" in line_lower and ":" in line:
                current_section = "strengths"
                continue
            elif "weakness" in line_lower and ":" in line:
                current_section = "weaknesses"
                continue
            elif "contribution" in line_lower and ":" in line:
                current_section = "contributions"
                continue
            elif "limitation" in line_lower and ":" in line:
                current_section = "limitations"
                continue
            elif "recommendation" in line_lower and ":" in line:
                current_section = "recommendations"
                continue

            # Add content to current section
            if current_section and line.strip():
                sections[current_section] += line + "\n"

        return sections
