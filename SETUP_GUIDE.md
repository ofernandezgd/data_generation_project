# Setup and Development Guide

This guide covers the setup and usage of the improved development tooling for the Synthetic Data Generation project.

## 🚀 Quick Start

### 1. Install Dependencies

```bash
# Install production dependencies
pip install -r config/requirements.txt

# Install development dependencies
pip install -r config/requirements-dev.txt
```

### 2. Configure Environment

```bash
# Copy example environment file
cp config/env.example .env

# Edit .env with your actual values
nano .env
```

Required environment variables:
- `GOOGLE_API_KEY`: Your Google Gemini API key (required)
- `LANGFUSE_PUBLIC_KEY`: Langfuse public key (optional)
- `LANGFUSE_SECRET_KEY`: Langfuse secret key (optional)
- `DATABASE_URL`: PostgreSQL connection URL (default provided)

### 3. Setup Pre-commit Hooks

```bash
# Install pre-commit hooks
pre-commit install

# Run hooks manually on all files
pre-commit run --all-files
```

## 🧪 Running Tests

### Run All Tests

```bash
pytest
```

### Run with Coverage

```bash
pytest --cov=src --cov-report=html --cov-report=term-missing
```

### Run Specific Test Categories

```bash
# Unit tests only
pytest -m unit

# Integration tests only
pytest -m integration

# Exclude slow tests
pytest -m "not slow"
```

### View Coverage Report

```bash
# Open HTML coverage report
open htmlcov/index.html
```

## 🎨 Code Quality

### Format Code

```bash
# Format with black
black src/ tests/

# Sort imports
isort src/ tests/
```

### Lint Code

```bash
# Lint with ruff
ruff check src/ tests/

# Auto-fix issues
ruff check --fix src/ tests/
```

### Type Checking

```bash
# Check types with mypy
mypy src/ --ignore-missing-imports
```

### Run All Checks

```bash
# Pre-commit runs all checks
pre-commit run --all-files
```

## 🔒 Security Scanning

### Scan for Vulnerabilities

```bash
# Scan dependencies
safety check --file config/requirements.txt

# Scan code for security issues
bandit -r src/ -ll
```

## 🐳 Docker Development

### Build Docker Image

```bash
docker build -t synthetic-data-gen .
```

### Run with Docker Compose

```bash
docker-compose up --build
```

### Access Application

Open http://localhost:8501 in your browser

## 📊 Logging Configuration

### Environment Variables

```bash
# Set log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
export LOG_LEVEL=INFO

# Set log format (simple or json)
export LOG_FORMAT=json

# Set log file path (optional)
export LOG_FILE=logs/app.log
```

### Log Formats

**Simple Format (Development)**:
```
[2024-01-15 10:30:45] INFO     - module.function - Message here
```

**JSON Format (Production)**:
```json
{
  "timestamp": "2024-01-15T10:30:45.123Z",
  "level": "INFO",
  "logger": "module_name",
  "message": "Message here",
  "module": "module",
  "function": "function_name",
  "line": 123
}
```

## 🏥 Health Checks

The application includes health check endpoints for monitoring:

### Health Status

Basic liveness check - returns 200 if app is running
```python
from core.health import get_health_check
health_check = get_health_check()
status = health_check.health()
```

### Readiness Status

Comprehensive readiness check - includes database, API keys, etc.
```python
status = health_check.ready()
```

The health status is visible in the Streamlit sidebar.

## 🔧 Development Workflow

### 1. Create a New Feature Branch

```bash
git checkout -b feature/your-feature-name
```

### 2. Make Changes

Write your code following the project structure:
- Add new modules in appropriate directories
- Add tests in `tests/` directory
- Update documentation as needed

### 3. Run Pre-commit Checks

Pre-commit hooks will run automatically on commit, or run manually:
```bash
pre-commit run --all-files
```

### 4. Run Tests

```bash
pytest
```

### 5. Commit Changes

```bash
git add .
git commit -m "feat: your feature description"
```

### 6. Push and Create PR

```bash
git push origin feature/your-feature-name
```

Then create a Pull Request on GitHub.

## 📦 CI/CD Pipeline

The project includes GitHub Actions workflows:

### CI Pipeline (`.github/workflows/ci.yml`)

Runs on every push and PR:
- Code formatting checks (black, isort)
- Linting (ruff)
- Type checking (mypy)
- Security scanning (bandit, safety)
- Unit tests with coverage
- Docker image build

### Docker Publish (`.github/workflows/docker-publish.yml`)

Runs on tags and releases:
- Builds and publishes Docker images to GitHub Container Registry

## 🛠️ Troubleshooting

### Pre-commit Hooks Failing

```bash
# Update hooks
pre-commit autoupdate

# Clear cache and re-run
pre-commit clean
pre-commit run --all-files
```

### Tests Failing

```bash
# Run with verbose output
pytest -vv

# Run specific test
pytest tests/test_module.py::TestClass::test_method -v
```

### Database Connection Issues

Check:
1. PostgreSQL is running: `pg_isready`
2. DATABASE_URL is correct in .env
3. Database exists: `psql -l`
4. Can connect: `psql $DATABASE_URL`

### Import Errors

Ensure src directory is in PYTHONPATH:
```bash
export PYTHONPATH="${PYTHONPATH}:$(pwd)/src"
```

## 📚 Additional Resources

- [Black Documentation](https://black.readthedocs.io/)
- [Ruff Documentation](https://beta.ruff.rs/docs/)
- [pytest Documentation](https://docs.pytest.org/)
- [pre-commit Documentation](https://pre-commit.com/)
- [GitHub Actions Documentation](https://docs.github.com/en/actions)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run all checks and tests
5. Submit a pull request

All contributions should:
- Pass all CI checks
- Include tests for new functionality
- Follow the existing code style
- Update documentation as needed

