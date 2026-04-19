# Contributing to Research Paper Reviewer

Thank you for your interest in contributing! This document provides guidelines for development.

## Development Setup

1. **Prerequisites**:
   - Python 3.11+
   - Poetry
   - Docker (optional, for containerized development)
   - Google API Key (free from [Google AI Studio](https://makersuite.google.com/app/apikey))

2. **Clone and Setup**:
   ```bash
   git clone <repository-url>
   cd research-paper-reviewer
   make install-dev
   make setup
   # Edit .env and add your GOOGLE_API_KEY
   ```

3. **Run Locally**:
   ```bash
   make run
   # API available at http://localhost:8000
   # Docs at http://localhost:8000/docs
   ```

## Development Workflow

### Code Style

- Use **Black** for code formatting (line length: 100)
- Use **flake8** for linting
- Use **mypy** for type checking

```bash
# Format code
make format

# Check formatting
make format-check

# Run linters
make lint
```

### Testing

- Write tests for all new features
- Maintain >80% code coverage
- Use pytest fixtures for common setup

```bash
# Run tests
make test

# Run with coverage report
make test-cov
```

### Making Changes

1. **Create a branch**:
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes**:
   - Write clear, concise code
   - Add/update tests
   - Update documentation if needed

3. **Run quality checks**:
   ```bash
   make format
   make lint
   make test
   ```

4. **Commit with clear message**:
   ```bash
   git commit -m "Add: Brief description of your change"
   ```

   Commit message prefixes:
   - `Add:` - New features
   - `Fix:` - Bug fixes
   - `Update:` - Updates to existing features
   - `Docs:` - Documentation changes
   - `Test:` - Test additions/updates
   - `Refactor:` - Code refactoring

5. **Push and create PR**:
   ```bash
   git push origin feature/your-feature-name
   ```

## Project Structure

```
research-paper-reviewer/
├── src/
│   ├── api/              # FastAPI application
│   │   └── main.py       # API endpoints
│   ├── services/         # Business logic
│   │   ├── pdf_processor.py
│   │   ├── embeddings.py
│   │   ├── vector_store.py
│   │   ├── storage.py
│   │   ├── llm_service.py
│   │   └── paper_manager.py
│   ├── models/           # Pydantic models
│   └── config.py         # Configuration
├── tests/                # Test suite
├── docker/               # Docker configurations
└── terraform/            # Infrastructure as Code
```

## Adding New Features

### Adding a New API Endpoint

1. Define request/response models in `src/models/__init__.py`
2. Add endpoint to `src/api/main.py`
3. Implement business logic in appropriate service
4. Add tests in `tests/`
5. Update API documentation in README

### Adding a New Service

1. Create service file in `src/services/`
2. Add to `src/services/__init__.py`
3. Integrate with `PaperManager` if needed
4. Write comprehensive tests
5. Document usage

## Testing Guidelines

- **Unit Tests**: Test individual functions/methods
- **Integration Tests**: Test service interactions
- **Use Fixtures**: Share common setup across tests
- **Mock External APIs**: Don't make real API calls in tests

Example test:
```python
def test_feature(service_fixture):
    """Test description."""
    result = service_fixture.method("test_input")
    assert result == expected_output
```

## Documentation

- Use clear docstrings for all functions/classes
- Update README.md for user-facing changes
- Add inline comments for complex logic
- Keep CONTRIBUTING.md updated

## Common Issues

### ChromaDB Persistence

If you see errors about ChromaDB, ensure the directory exists:
```bash
mkdir -p chroma_db
```

### Embedding Model Download

First run will download the sentence-transformers model (~80MB). Be patient.

### Google API Rate Limits

Free tier: 15 requests/min. Tests should mock API calls to avoid limits.

## Getting Help

- Check existing issues in the repository
- Review documentation
- Ask questions in discussions/issues

## Code Review Process

- All PRs require review before merging
- CI must pass (tests, linting)
- Address review comments promptly
- Keep PRs focused and reasonably sized

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
