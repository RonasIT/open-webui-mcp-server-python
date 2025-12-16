# Local development

## Prerequisites

- Python 3.8 or higher
- An Open WebUI instance with API access (for testing)
- Your Open WebUI API token (Settings → Account → API keys)

## Setup

### 1. Create and activate virtual environment

```sh
python -m venv venv && source venv/bin/activate
```

On Windows:

```sh
python -m venv venv
venv\Scripts\activate
```

### 2. Install dependencies

```sh
pip install -r requirements.txt
```

Or install in development mode:

```sh
pip install -e .
```

### 3. Configure environment variables

Create a `.env` file in the project root for local development:

```sh
OPEN_WEBUI_API_URL=https://your-open-webui-instance.com/api/v1
OPEN_WEBUI_API_TOKEN=sk-your-token-here
```

**Getting your API token:**

1. Log into Open WebUI
2. Go to **Settings → Account**
3. Scroll to **"API keys"** section
4. Click **"Show"** to reveal your API key (starts with `sk-`)

### 4. Setup pre-commit hooks (Recommended)

Pre-commit hooks automatically format and check your code before commits:

```sh
# Install pre-commit hooks
pre-commit install
```

This will run automatically on `git commit`. You can also run manually:

```sh
# Run on all files
pre-commit run --all-files

# Run on staged files only
pre-commit run
```

**What the hooks do:**

- **black**: Formats Python code
- **isort**: Sorts and organizes imports
- **flake8**: Checks code style and potential errors
- **trailing-whitespace**: Removes trailing whitespace
- **end-of-file-fixer**: Ensures files end with newline
- **yaml/json/toml checkers**: Validates config files

## Running the Server Locally

### stdio Mode (Recommended for Development)

Run the server in stdio mode for local testing:

```sh
export OPEN_WEBUI_API_URL="https://your-open-webui-instance.com/api/v1"
export OPEN_WEBUI_API_TOKEN="sk-your-token-here"

python mcp_server.py
```

Or using `uvx`:

```sh
uvx --from . python mcp_server.py
```

### HTTP Mode (For Testing HTTP Transport)

Run the server in HTTP mode:

```sh
export OPEN_WEBUI_API_URL="https://your-open-webui-instance.com/api/v1"
export OPEN_WEBUI_API_TOKEN="sk-your-token-here"
export MCP_TRANSPORT="http"
export MCP_HTTP_PORT="8001"

python mcp_server.py
```

The server will be available at:

- **MCP Endpoint**: `http://localhost:8001/mcp`
- **Health Check**: `http://localhost:8001/health`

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

### Making Changes

1. **Create a feature branch:**

   ```sh
   git checkout -b feature/your-feature-name
   ```

1. **Make your changes** to the code

1. **Do manual testing:**
    1. Start the server in one terminal
    2. Use an MCP client (like Cursor) to connect
    3. Test the tools interactively

1. **Format and check code** (pre-commit hooks will run automatically on commit):

   ```sh
   # Or run manually before committing
   pre-commit run --all-files
   ```

1. **Run tests** to ensure everything works:

   ```sh
   # Run unit tests
   pytest test_mcp_server.py -v

   # Run e2e tests (if you have .env configured)
   pytest test_e2e.py -v
   ```

1. **Commit your changes:**

   ```sh
   git add .
   git commit -m "Description of your changes"
   ```

## Run tests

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

**Run with coverage:**

```sh
pytest test_mcp_server.py --cov=mcp_server --cov-report=html
```

#### End-to-End Tests (`test_e2e.py`)

End-to-end tests that connect to a real Open WebUI server. These tests:

- Test actual API interactions
- Test full workflows
- Test connection isolation
- Test authentication scenarios
- **Requires `.env` file** with Open WebUI credentials

**Setup for e2e tests:**

Create a `.env` file in the project root:

```sh
OPEN_WEBUI_API_URL=https://your-open-webui-instance.com/api/v1
OPEN_WEBUI_API_TOKEN=sk-your-token-here
```

**Run e2e tests:**

```sh
pytest test_e2e.py -v
```

### Run All Tests

Run both unit and e2e tests:

```sh
pytest -v
```
