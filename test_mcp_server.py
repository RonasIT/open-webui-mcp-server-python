#!/usr/bin/env python3
"""Unit tests for the Knowledge Base MCP Server."""

import os
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from mcp.types import TextContent

from mcp_server import KnowledgeMCPHTTPWrapper


@pytest.fixture
def mock_api_url():
    """Return mock API URL."""
    return "https://test-api.example.com/api/v1"


@pytest.fixture
def mock_api_token():
    """Return mock API token."""
    return "sk-test-token-12345"


@pytest.fixture
def server(mock_api_url, mock_api_token):
    """Return server instance with mock credentials."""
    return KnowledgeMCPHTTPWrapper(api_base_url=mock_api_url, api_token=mock_api_token)


class TestTokenValidation:
    """Test token validation logic."""

    def test_validate_token_sk_prefix(self, server):
        """Test validation of tokens with sk- prefix."""
        assert server._validate_token("sk-valid-token") is True
        assert server._validate_token("sk-") is True

    def test_validate_token_jwt_format(self, server):
        """Test validation of JWT format tokens."""
        assert (
            server._validate_token(
                "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0"
            )
            is True
        )

    def test_validate_token_invalid(self, server):
        """Test validation rejects invalid tokens."""
        assert server._validate_token("invalid-token") is False
        assert server._validate_token("") is False
        assert server._validate_token(None) is False
        assert server._validate_token("short") is False

    def test_mask_token(self, server):
        """Test token masking for logging."""
        assert server._mask_token("sk-1234567890") == "sk-1...7890"
        assert server._mask_token("short") == "****"
        assert server._mask_token(None) == "None"
        assert server._mask_token("") == "None"


class TestConnectionManagement:
    """Test connection ID and token management."""

    def test_get_connection_id_stdio(self, server):
        """Test connection ID generation for stdio mode."""
        connection_id = server._get_connection_id()
        assert connection_id.startswith("conn_")

    def test_get_token_for_connection_with_env(self, server, mock_api_token):
        """Test token retrieval from environment variable."""
        os.environ["OPEN_WEBUI_API_TOKEN"] = mock_api_token
        connection_id = "test_conn"
        token = server._get_token_for_connection(connection_id)
        assert token == mock_api_token
        assert connection_id in server.connection_tokens

    def test_get_token_for_connection_with_default(self, server, mock_api_token):
        """Test token retrieval falls back to default token."""
        if "OPEN_WEBUI_API_TOKEN" in os.environ:
            del os.environ["OPEN_WEBUI_API_TOKEN"]
        connection_id = "test_conn"
        token = server._get_token_for_connection(connection_id)
        assert token == mock_api_token

    def test_get_token_for_connection_no_token(self):
        """Test token retrieval returns None when no token available."""
        if "OPEN_WEBUI_API_TOKEN" in os.environ:
            del os.environ["OPEN_WEBUI_API_TOKEN"]
        server = KnowledgeMCPHTTPWrapper(api_base_url="https://test.com/api/v1")
        connection_id = "test_conn"
        token = server._get_token_for_connection(connection_id)
        assert token is None

    @pytest.mark.asyncio
    async def test_get_client_for_connection_success(self, server, mock_api_token):
        """Test successful HTTP client creation for connection."""
        os.environ["OPEN_WEBUI_API_TOKEN"] = mock_api_token
        connection_id = "test_conn"
        client = await server.get_client_for_connection(connection_id)
        assert client is not None
        assert isinstance(client, httpx.AsyncClient)
        assert connection_id in server.connection_clients

    @pytest.mark.asyncio
    async def test_get_client_for_connection_no_token(self):
        """Test client creation fails when no token available."""
        if "OPEN_WEBUI_API_TOKEN" in os.environ:
            del os.environ["OPEN_WEBUI_API_TOKEN"]
        server = KnowledgeMCPHTTPWrapper(api_base_url="https://test.com/api/v1")
        connection_id = "test_conn"
        with pytest.raises(ValueError, match="No API token found"):
            await server.get_client_for_connection(connection_id)

    @pytest.mark.asyncio
    async def test_get_client_for_connection_reuses_existing(self, server, mock_api_token):
        """Test client reuse for same connection ID."""
        os.environ["OPEN_WEBUI_API_TOKEN"] = mock_api_token
        connection_id = "test_conn"
        client1 = await server.get_client_for_connection(connection_id)
        client2 = await server.get_client_for_connection(connection_id)
        assert client1 is client2

    @pytest.mark.asyncio
    async def test_cleanup_connection(self, server, mock_api_token):
        """Test connection cleanup removes clients and tokens."""
        os.environ["OPEN_WEBUI_API_TOKEN"] = mock_api_token
        connection_id = "test_conn"
        await server.get_client_for_connection(connection_id)
        assert connection_id in server.connection_clients
        await server._cleanup_connection(connection_id)
        assert connection_id not in server.connection_clients
        assert connection_id not in server.connection_tokens


class TestListKnowledgeBases:
    """Test list_knowledge_bases tool."""

    @pytest.mark.asyncio
    async def test_list_knowledge_bases_success(self, server):
        """Test successful listing of knowledge bases."""
        mock_response = [
            {
                "id": "kb-1",
                "name": "Test KB 1",
                "description": "First test knowledge base",
                "files": [{"id": "file-1"}],
                "created_at": "2024-01-01T00:00:00Z",
            },
            {
                "id": "kb-2",
                "name": "Test KB 2",
                "description": "Second test knowledge base",
                "files": [],
                "created_at": "2024-01-02T00:00:00Z",
            },
        ]

        mock_response_obj = MagicMock()
        mock_response_obj.status_code = 200
        mock_response_obj.json = MagicMock(return_value=mock_response)
        mock_response_obj.raise_for_status = MagicMock()
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response_obj)

        result = await server._list_knowledge_bases_http({}, mock_client)
        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "Found 2 knowledge base(s)" in result[0].text
        assert "Test KB 1" in result[0].text
        assert "Test KB 2" in result[0].text

    @pytest.mark.asyncio
    async def test_list_knowledge_bases_empty(self, server):
        """Test listing when no knowledge bases exist."""
        mock_response_obj = MagicMock()
        mock_response_obj.status_code = 200
        mock_response_obj.json = MagicMock(return_value=[])
        mock_response_obj.raise_for_status = MagicMock()
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response_obj)

        result = await server._list_knowledge_bases_http({}, mock_client)
        assert len(result) == 1
        assert "No knowledge bases found" in result[0].text

    @pytest.mark.asyncio
    async def test_list_knowledge_bases_with_permission(self, server):
        """Test listing knowledge bases with write permission."""
        mock_response_obj = MagicMock()
        mock_response_obj.status_code = 200
        mock_response_obj.json = MagicMock(return_value=[])
        mock_response_obj.raise_for_status = MagicMock()
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response_obj)

        await server._list_knowledge_bases_http({"permission": "write"}, mock_client)
        mock_client.get.assert_called_once_with("/knowledge/list")

    @pytest.mark.asyncio
    async def test_list_knowledge_bases_auth_error(self, server):
        """Test authentication error handling when listing knowledge bases."""
        mock_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.text = "Unauthorized"
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_client.get.return_value.raise_for_status.side_effect = httpx.HTTPStatusError(
            "Unauthorized", request=MagicMock(), response=mock_response
        )

        with pytest.raises(ValueError, match="Authentication failed"):
            await server._list_knowledge_bases_http({}, mock_client)


class TestSearchKnowledgeBase:
    """Test search_knowledge_base tool."""

    @pytest.mark.asyncio
    async def test_search_knowledge_base_success(self, server):
        """Test successful knowledge base search."""
        mock_response = {
            "documents": [["Document 1 content", "Document 2 content"]],
            "metadatas": [
                [
                    {"name": "file1.txt", "file_id": "file-1"},
                    {"name": "file2.txt", "file_id": "file-2"},
                ]
            ],
            "distances": [[0.1, 0.2]],
        }

        mock_response_obj = MagicMock()
        mock_response_obj.status_code = 200
        mock_response_obj.json = MagicMock(return_value=mock_response)
        mock_response_obj.raise_for_status = MagicMock()
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_response_obj)

        result = await server._search_knowledge_base_http(
            {"knowledge_base_id": "kb-1", "query": "test query", "k": 5}, mock_client
        )

        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "Found 2 results" in result[0].text
        assert "Document 1 content" in result[0].text
        assert "Document 2 content" in result[0].text
        assert "file1.txt" in result[0].text

        mock_client.npost.assert_called_once()
        call_args = mock_client.post.call_args
        assert call_args[0][0] == "/retrieval/query/collection"
        assert call_args[1]["json"]["collection_names"] == ["kb-1"]
        assert call_args[1]["json"]["query"] == "test query"
        assert call_args[1]["json"]["k"] == 5

    @pytest.mark.asyncio
    async def test_search_knowledge_base_no_results(self, server):
        """Test search when no results are found."""
        mock_response = {"documents": [[]], "metadatas": [[]], "distances": [[]]}

        mock_response_obj = MagicMock()
        mock_response_obj.status_code = 200
        mock_response_obj.json = MagicMock(return_value=mock_response)
        mock_response_obj.raise_for_status = MagicMock()
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_response_obj)

        result = await server._search_knowledge_base_http(
            {"knowledge_base_id": "kb-1", "query": "test query"}, mock_client
        )

        assert len(result) == 1
        assert "No results found" in result[0].text

    @pytest.mark.asyncio
    async def test_search_knowledge_base_missing_params(self, server):
        """Test search validation requires knowledge_base_id and query."""
        mock_client = AsyncMock()

        with pytest.raises(ValueError, match="knowledge_base_id and query are required"):
            await server._search_knowledge_base_http({}, mock_client)

        with pytest.raises(ValueError, match="knowledge_base_id and query are required"):
            await server._search_knowledge_base_http({"knowledge_base_id": "kb-1"}, mock_client)

    @pytest.mark.asyncio
    async def test_search_knowledge_base_auth_error(self, server):
        """Test authentication error handling when searching."""
        mock_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.text = "Unauthorized"
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client.post.return_value.raise_for_status.side_effect = httpx.HTTPStatusError(
            "Unauthorized", request=MagicMock(), response=mock_response
        )

        with pytest.raises(ValueError, match="Authentication failed"):
            await server._search_knowledge_base_http(
                {"knowledge_base_id": "kb-1", "query": "test query"}, mock_client
            )

    @pytest.mark.asyncio
    async def test_search_knowledge_base_not_found(self, server):
        """Test error handling when knowledge base is not found."""
        mock_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.text = "Not Found"
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client.post.return_value.raise_for_status.side_effect = httpx.HTTPStatusError(
            "Not Found", request=MagicMock(), response=mock_response
        )

        with pytest.raises(ValueError, match="Knowledge base not found"):
            await server._search_knowledge_base_http(
                {"knowledge_base_id": "kb-nonexistent", "query": "test query"}, mock_client
            )


class TestGetKnowledgeBaseInfo:
    """Test get_knowledge_base_info tool."""

    @pytest.mark.asyncio
    async def test_get_knowledge_base_info_success(self, server):
        """Test successful retrieval of knowledge base info."""
        mock_kb_response = {
            "id": "kb-1",
            "name": "Test KB",
            "description": "Test description",
            "created_at": "2024-01-01T00:00:00Z",
        }

        mock_files_response = {
            "items": [{"id": "file-1", "name": "test.txt"}],
            "total": 1,
        }

        mock_kb_response_obj = MagicMock()
        mock_kb_response_obj.status_code = 200
        mock_kb_response_obj.json = MagicMock(return_value=mock_kb_response)
        mock_kb_response_obj.raise_for_status = MagicMock()

        mock_files_response_obj = MagicMock()
        mock_files_response_obj.status_code = 200
        mock_files_response_obj.json = MagicMock(return_value=mock_files_response)
        mock_files_response_obj.raise_for_status = MagicMock()

        mock_client = AsyncMock()
        # First call returns KB info, second call returns files
        mock_client.get = AsyncMock(side_effect=[mock_kb_response_obj, mock_files_response_obj])

        result = await server._get_knowledge_base_info_http(
            {"knowledge_base_id": "kb-1"}, mock_client
        )

        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "kb-1" in result[0].text
        assert "Test KB" in result[0].text

        # Verify both calls were made
        assert mock_client.get.call_count == 2
        mock_client.get.assert_any_call("/knowledge/kb-1")
        mock_client.get.assert_any_call("/knowledge/kb-1/files?page=1")

    @pytest.mark.asyncio
    async def test_get_knowledge_base_info_missing_id(self, server):
        """Test validation requires knowledge_base_id."""
        mock_client = AsyncMock()

        with pytest.raises(ValueError, match="knowledge_base_id is required"):
            await server._get_knowledge_base_info_http({}, mock_client)

    @pytest.mark.asyncio
    async def test_get_knowledge_base_info_not_found(self, server):
        """Test error handling when knowledge base is not found."""
        mock_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.text = "Not Found"
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_client.get.return_value.raise_for_status.side_effect = httpx.HTTPStatusError(
            "Not Found", request=MagicMock(), response=mock_response
        )

        with pytest.raises(ValueError, match="Knowledge base not found"):
            await server._get_knowledge_base_info_http(
                {"knowledge_base_id": "kb-nonexistent"}, mock_client
            )
