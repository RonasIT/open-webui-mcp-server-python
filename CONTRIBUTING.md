# Contributing Guide

Thank you for your interest in contributing to the Open WebUI Knowledge MCP Server! This guide will help you get started.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Development Setup](#development-setup)
- [Development Workflow](#development-workflow)
- [Testing](#testing)
- [Code Style](#code-style)

## Prerequisites

- Python 3.8 or higher
- An Open WebUI instance with API access (for testing)
- Your Open WebUI API token (Settings → Account → API keys)
- Git

## Development Setup

### 1. Clone or fork the repo

```sh
git clone https://github.com/RonasIT/open-webui-mcp-server
cd open-webui-mcp-server
```

### 2. Create Virtual Environment

#### Linux/macOS

```sh
python -m venv venv && source venv/bin/activate
```

#### Windows

```sh
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies

```sh
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root:

```sh
OPEN_WEBUI_API_URL=https://your-open-webui-instance.com/api/v1
OPEN_WEBUI_API_TOKEN=sk-your-token-here
```

**Getting your API token:**

1. Log into Open WebUI
2. Go to **Settings → Account**
3. Scroll to **"API keys"** section
4. Click **"Show"** to reveal your API key (starts with `sk-`)

### 5. Setup Pre-commit Hooks

Pre-commit hooks automatically format and check your code before commits:

```sh
# Install pre-commit hooks
pre-commit install
```

Hooks run automatically on `git commit`. You can also run manually:

```sh
pre-commit run --all-files
```

## Development Workflow

### Project Structure

```text
open-webui-mcp-server/
├── mcp_server.py          # Main MCP server implementation
├── test_mcp_server.py     # Unit tests (mocked)
├── test_e2e.py            # End-to-end tests (real API)
├── requirements.txt       # Python dependencies
├── pyproject.toml         # Project configuration
└── .env                   # Environment variables (gitignored)
```

### Running the Server Locally

#### stdio Mode (Recommended for Development)

```sh
export OPEN_WEBUI_API_URL="https://your-open-webui-instance.com/api/v1"
export OPEN_WEBUI_API_TOKEN="sk-your-token-here"

python mcp_server.py
```

Or using `uvx`:

```sh
uvx --from . python mcp_server.py
```

#### HTTP Mode (For Testing HTTP Transport)

```sh
export OPEN_WEBUI_API_URL="https://your-open-webui-instance.com/api/v1"
export OPEN_WEBUI_API_TOKEN="sk-your-token-here"
export MCP_TRANSPORT="http"
export MCP_HTTP_PORT="8001"

python mcp_server.py
```

**Server endpoints:**

- **MCP**: `http://localhost:8001/mcp`
- **Health Check**: `http://localhost:8001/health`

### Making Changes

1. **Create a feature branch** following the [Conventional Branch](https://conventional-branch.github.io/) guidelines

2. **Make your changes** following the [Code Style](#code-style) guidelines

3. **Test your changes** following the [Testing](#testing) guidelines

4. **Format and check code** using pre-commit hooks

5. **Commit your changes** following the [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) format

6. **Push and create Pull Request** on GitHub with a clear description of your changes

## Testing

### Test Suite Overview

The project includes two test suites:

#### Unit Tests (`test_mcp_server.py`)

Unit tests with mocked HTTP requests. These tests:

- Test token validation and masking
- Test connection management
- Test all MCP server tools (list, search, get info)
- Test error handling (authentication, not found, etc.)
- **No external dependencies required** - all HTTP requests are mocked

**Run unit tests:**

```sh
pytest test_mcp_server.py -v
```

#### End-to-End Tests (`test_e2e.py`)

End-to-end tests that connect to a real Open WebUI server. These tests:

- Test actual API interactions
- Test full workflows
- Test connection isolation
- Test authentication scenarios
- **Requires `.env` file** with an active Open WebUI instance credentials

**Run e2e tests:**

```sh
pytest test_e2e.py -v
```

### Running All Tests

```sh
# Run all tests
pytest -v

# Run with coverage
pytest --cov=mcp_server --cov-report=html
```

### CI (GitHub Actions)

Tests run on every push and pull request to `main` or `development` branches. Add these repository secrets (Settings → Secrets and variables → Actions) to run e2e tests in CI; otherwise only unit tests run:

- `OPEN_WEBUI_API_URL` – Open WebUI API base URL (e.g. `https://your-instance.com/api/v1`)
- `OPEN_WEBUI_API_TOKEN` – API token from Open WebUI

## Code Style

### Python Code Style

- Follow [PEP 8](https://pep8.org/) style guide
- Use `black` for code formatting (configured in pre-commit hooks)
- Use `isort` for import sorting (configured in pre-commit hooks)
- Maximum line length: 100 characters
- Use type hints where appropriate

### Code Patterns

When adding new features:

1. **Follow existing patterns** in the codebase
2. **Add input validation** for all user inputs
3. **Handle errors gracefully** - use `_handle_http_error()` for HTTP errors
4. **Add logging** at appropriate levels (debug, info, warning, error)
5. **Write tests** for new functionality
6. **Update documentation** if adding new features

## Reporting Issues

When reporting bugs or requesting features:

1. **Check existing issues** to avoid duplicates
2. **Use the issue template** if available
3. **Include:**
   - Clear description of the issue
   - Steps to reproduce
   - Expected vs actual behavior
   - Environment details (Python version, OS, etc.)
   - Relevant logs or error messages

## License

By contributing, you agree that your contributions will be licensed under the same license as the project (MIT License).
