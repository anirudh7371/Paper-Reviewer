# Research Paper Reviewer using RAG and AWS

A production-ready system for automated academic paper analysis using Retrieval-Augmented Generation (RAG) with Google Gemini AI, deployed on AWS infrastructure.

## Features

- **PDF Upload & Processing**: Extract and parse academic papers with structure preservation
- **Semantic Search**: Find relevant sections across papers using vector embeddings
- **Question Answering**: Get answers grounded in paper content with citations
- **Summary Generation**: Auto-generate concise paper summaries
- **Multi-Paper Analysis**: Compare and synthesize insights across multiple papers
- **Review Generation**: Generate structured, constructive peer reviews

## Architecture

- **LLM**: Google Gemini 1.5 Flash (free tier)
- **Embeddings**: HuggingFace sentence-transformers (all-MiniLM-L6-v2)
- **Vector Store**: ChromaDB (open-source)
- **API Framework**: FastAPI
- **PDF Parsing**: pdfplumber (MIT license)
- **Cloud**: AWS (S3, ECS Fargate, ALB)
- **Containerization**: Docker
- **CI/CD**: GitHub Actions

## Prerequisites

- Python 3.11+
- Poetry (dependency management)
- Docker and Docker Compose
- AWS Account (for deployment)
- Google API Key (free from Google AI Studio)

## Local Setup

1. **Clone and install dependencies**:
   ```bash
   poetry install
   ```

2. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env and add your GOOGLE_API_KEY
   ```

3. **Run locally**:
   ```bash
   poetry run uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
   ```

4. **Access API documentation**:
   Open http://localhost:8000/docs for interactive Swagger UI

## Docker Usage

```bash
# Build image
docker build -t paper-reviewer .

# Run container
docker run -p 8000:8000 --env-file .env paper-reviewer

# Or use docker-compose
docker-compose up
```

## API Endpoints

### Papers
- `POST /papers` - Upload a new paper (PDF)
- `GET /papers` - List all papers
- `GET /papers/{paper_id}` - Get paper details and status

### Analysis
- `POST /papers/search` - Semantic search across papers
- `POST /papers/qa` - Ask questions about papers
- `POST /papers/{paper_id}/summary` - Generate paper summary
- `POST /papers/compare` - Compare multiple papers
- `POST /papers/{paper_id}/review` - Generate peer review

### Health
- `GET /health` - Health check endpoint

## Development

```bash
# Run tests
poetry run pytest

# Run tests with coverage
poetry run pytest --cov=src --cov-report=html

# Format code
poetry run black src/ tests/

# Lint
poetry run flake8 src/ tests/

# Type check
poetry run mypy src/
```

## Deployment to AWS

See [terraform/README.md](terraform/README.md) for infrastructure setup.

```bash
cd terraform
terraform init
terraform plan
terraform apply
```

## Cost Estimation

For 10-50 papers/month:
- Google Gemini API: **Free** (15 requests/min limit)
- Embeddings: **Free** (runs locally)
- ChromaDB: **Free** (self-hosted)
- AWS ECS Fargate: ~$15-30/month (1 task, 0.5 vCPU, 1GB RAM)
- AWS S3: ~$1-2/month (storage + requests)
- AWS ALB: ~$16/month (basic)

**Total: ~$32-48/month** (excluding data transfer)

## License

MIT License - See LICENSE file for details

## Contributing

See CONTRIBUTING.md for development guidelines.
