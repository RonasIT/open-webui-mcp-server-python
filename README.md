# Open WebUI Knowledge Base MCP Server

An MCP (Model Context Protocol) server that exposes [Open WebUI](https://github.com/open-webui/open-webui) Knowledge Bases as tools and resources, enabling AI assistants like Cursor and Claude Desktop to search and access knowledge bases.

## Features

- 🔍 **Semantic Search** - Search knowledge bases using semantic search
- 📚 **Knowledge Base Management** - List and get information about knowledge bases
- 👥 **Multi-User Support** - Each connection uses its own API token for isolation
- 🌐 **Dual Transport Modes** - Supports both stdio (local) and HTTP (remote) transports
- 🔒 **Secure** - Per-connection authentication and isolation

## Quick Start

### Prerequisites

- Python 3.8+ or Docker
- Open WebUI instance with API access
- Your Open WebUI API token (Settings → Account → API keys)

### Installation

**Using uvx (Recommended):**

```bash
pip install uv  # or: brew install uv
```

**Or manual:**

```bash
pip install -r requirements.txt
```

## Transport Modes

| Feature | stdio Mode | HTTP Mode |
|---------|------------|-----------|
| **Deployment** | Per-client process | Single server |
| **Remote Access** | No | Yes |
| **Best For** | Local development | Production, teams |

### stdio Mode (Local Development)

**Run:**

```bash
export OPEN_WEBUI_API_URL="https://your-open-webui-instance.com/api/v1"
export OPEN_WEBUI_API_TOKEN="sk-your-token-here"

uvx --from . python mcp_server.py
```

### HTTP Mode (Production)

**Using Docker Compose:**

```bash
# Create .env file
echo "OPEN_WEBUI_API_URL=https://your-open-webui-instance.com/api/v1" > .env

# Start server
docker-compose up -d

# View logs
docker-compose logs -f
```

**Or direct Python:**

```bash
export OPEN_WEBUI_API_URL="https://your-open-webui-instance.com/api/v1"
export MCP_TRANSPORT="http"
export MCP_HTTP_PORT="8001"

uvx --from . python mcp_server.py
```

Server endpoints:

- **MCP**: `http://localhost:8001/mcp`
- **Health**: `http://localhost:8001/health`

## Configuring Cursor to use your MCP server

### Cursor: stdio Mode

Edit `~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "open-webui-knowledge": {
      "command": "uvx",
      "args": [
        "--from",
        "/path/to/open-web-ui-mcp-server",
        "python",
        "/path/to/open-web-ui-mcp-server/mcp_server.py"
      ],
      "env": {
        "OPEN_WEBUI_API_URL": "https://your-open-webui-instance.com/api/v1",
        "OPEN_WEBUI_API_TOKEN": "sk-your-personal-token-here"
      }
    }
  }
}
```

### Cursor: HTTP Mode

```json
{
  "mcpServers": {
    "open-webui-knowledge": {
      "url": "http://localhost:8001/mcp",
      "headers": {
        "Authorization": "Bearer sk-your-personal-token-here"
      }
    }
  }
}
```

Turn-on server after configuration.

## Available Tools

### `list_knowledge_bases`

List all knowledge bases you have access to.

**Parameters:**

- `permission` (optional): `"read"` or `"write"` (default: `"read"`)

### `search_knowledge_base`

Search a knowledge base using semantic search.

**Parameters:**

- `knowledge_base_id` (required): The ID of the knowledge base
- `query` (required): Your search query
- `k` (optional): Number of results (default: 5)

### `get_knowledge_base_info`

Get detailed information about a specific knowledge base.

**Parameters:**

- `knowledge_base_id` (required): The ID of the knowledge base

## Multi-User Support

Each connection uses its own API token for isolation:

- **stdio mode**: Each process reads `OPEN_WEBUI_API_TOKEN` from its environment
- **HTTP mode**: Each request includes `Authorization: Bearer <token>` header

## Getting Your API Token

1. Log into Open WebUI
2. Go to **Settings → Account**
3. Scroll to **"API keys"** section
4. Click **"Show"** to reveal your API key (starts with `sk-`)

## Docker Deployment

```bash
# Create .env file
cat > .env << EOF
OPEN_WEBUI_API_URL=https://your-open-webui-instance.com/api/v1
EOF

# Start server
docker-compose up -d

# View logs
docker-compose logs -f
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OPEN_WEBUI_API_URL` | Open WebUI API base URL | Required |
| `OPEN_WEBUI_API_TOKEN` | Default API token (optional) | None |
| `MCP_TRANSPORT` | Transport mode: `stdio` or `http` | `stdio` |
| `MCP_HTTP_HOST` | HTTP server host | `0.0.0.0` |
| `MCP_HTTP_PORT` | HTTP server port | `8001` |
| `MCP_CORS_ORIGINS` | Comma-separated list of allowed CORS origins (empty = no CORS) | Empty (no CORS) |
| `MCP_RATE_LIMIT_PER_IP` | Rate limit per IP address (e.g., "1000/minute") | `1000/minute` |
| `MCP_RATE_LIMIT_PER_TOKEN` | Rate limit per token (e.g., "1000/minute") | `1000/minute` |
| `MCP_RATE_LIMIT_HEALTH` | Rate limit for health endpoint (e.g., "10/minute") | `10/minute` |

## Security

This server implements several security measures:

- **Input Validation**: All user inputs are validated and sanitized
- **CORS Protection**: CORS is disabled by default; configure via `MCP_CORS_ORIGINS`
- **Rate Limiting**: Per-IP and per-token rate limiting to prevent DoS attacks
- **Request Size Limits**: Maximum request body size of 10MB
- **Error Message Sanitization**: Backend error details are not exposed to clients
- **Token Validation**: Enhanced token format validation
- **Connection Limits**: HTTP client connection pooling with limits

## License

This project is licensed under the **MIT License**.

---

<div align="center">

**Built with ❤️ by [Ronas IT](https://ronasit.com)**

_Professional mobile development services • Open source contributors_

[Website](https://ronasit.com) • [GitHub](https://github.com/RonasIT) • [Email](mailto:hello@ronasit.com)

</div>
