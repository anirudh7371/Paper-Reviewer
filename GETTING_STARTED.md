# Getting Started with Research Paper Reviewer

## Quick Start (1 minute)

```bash
# 1. Run quickstart script
chmod +x quickstart.sh
./quickstart.sh

# 2. Add your Google API key to .env
# Get free key from: https://makersuite.google.com/app/apikey

# 3. Start the server
make run

# 4. Open in browser
# http://localhost:8000/docs
```

## Prerequisites

- **Python 3.11+** - [Download](https://www.python.org/downloads/)
- **Poetry** - Install with: `curl -sSL https://install.python-poetry.org | python3 -`
- **Google API Key** (FREE) - Get from [Google AI Studio](https://makersuite.google.com/app/apikey)

## Installation Steps

### 1. Install Dependencies

```bash
# Option A: Using Make (recommended)
make install

# Option B: Using Poetry directly
poetry install
```

### 2. Setup Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env and add your Google API key
nano .env  # or your preferred editor
```

Required in `.env`:
```bash
GOOGLE_API_KEY=your_actual_api_key_here
```

### 3. Run the Application

```bash
# Option A: Using Make
make run

# Option B: Using Poetry
poetry run uvicorn src.api.main:app --reload

# Option C: Using Docker
docker-compose up
```

The API will be available at:
- **API Base**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## Using the API

### Upload a Paper

```bash
curl -X POST "http://localhost:8000/papers" \
  -F "file=@/path/to/your/paper.pdf"
```

Response:
```json
{
  "paper_id": "processing",
  "filename": "paper.pdf",
  "status": "pending",
  "message": "Paper upload received and queued for processing"
}
```

### Check Processing Status

```bash
curl "http://localhost:8000/papers"
```

### Search Papers

```bash
curl -X POST "http://localhost:8000/papers/search" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "machine learning methodology",
    "top_k": 5
  }'
```

### Ask Questions

```bash
curl -X POST "http://localhost:8000/papers/qa" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What are the main findings of this research?"
  }'
```

### Generate Summary

```bash
curl -X POST "http://localhost:8000/papers/{paper_id}/summary" \
  -H "Content-Type: application/json" \
  -d '{"summary_type": "abstract"}'
```

### Compare Papers

```bash
curl -X POST "http://localhost:8000/papers/compare" \
  -H "Content-Type: application/json" \
  -d '{
    "paper_ids": ["paper-id-1", "paper-id-2"],
    "aspect": "methodology"
  }'
```

### Generate Review

```bash
curl -X POST "http://localhost:8000/papers/{paper_id}/review"
```

## Interactive API Documentation

The easiest way to explore and test the API is through the built-in Swagger UI:

1. Start the server: `make run`
2. Open browser: http://localhost:8000/docs
3. Try out endpoints directly in the browser

## Development

### Run Tests

```bash
# All tests
make test

# With coverage report
make test-cov
```

### Code Quality

```bash
# Format code
make format

# Run linters
make lint

# All checks
make format && make lint && make test
```

### Docker Development

```bash
# Build image
make docker-build

# Run container
make docker-run

# Stop container
make docker-stop
```

## Troubleshooting

### Import Errors

If you see import errors:
```bash
poetry install
```

### ChromaDB Directory

If ChromaDB errors occur:
```bash
mkdir -p chroma_db
```

### Model Download

First run downloads the embedding model (~80MB). This is normal and happens once.

### Google API Rate Limits

Free tier allows 15 requests/minute. For production use, consider upgrading or implementing caching.

## What's Free?

- ✅ **Google Gemini 1.5 Flash**: 15 requests/min (FREE)
- ✅ **Embeddings**: Fully free (runs locally)
- ✅ **Vector Database**: Free (ChromaDB, self-hosted)
- ✅ **All features enabled**

No credit card required for development!

## Next Steps

1. **Read the Code**: Explore `src/` to understand the architecture
2. **Run Tests**: `make test` to see everything working
3. **Try the API**: Upload a sample PDF and experiment
4. **Customize**: Modify services to fit your needs
5. **Deploy**: See deployment guides in `terraform/` (when ready)

## Getting Help

- **Documentation**: Check [README.md](README.md)
- **Contributing**: See [CONTRIBUTING.md](CONTRIBUTING.md)
- **Issues**: Open an issue for bugs or questions

## API Cost Comparison

| Provider | LLM | Embeddings | Total/month (50 papers) |
|----------|-----|------------|------------------------|
| **Our Setup** | FREE | FREE | $0 |
| OpenAI | ~$10 | ~$2 | $12 |
| Anthropic | ~$15 | N/A | $15+ |

*Plus AWS infrastructure costs (~$30-50/month for deployment)*

---

**Ready to start?** Run `./quickstart.sh` and you'll be analyzing papers in minutes! 🚀
