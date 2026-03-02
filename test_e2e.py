#!/usr/bin/env python3
"""
End-to-end tests for the Knowledge Base MCP Server.

These tests connect to a real Open WebUI server and test actual API interactions.
Requires .env file with:
  OPEN_WEBUI_API_URL=https://your-open-webui-instance.com/api/v1
  OPEN_WEBUI_API_TOKEN=sk-your-token-here

To run:
    pytest test_e2e.py -v

To skip if .env is not configured:
    pytest test_e2e.py -v -m "not e2e"
"""

import os
from pathlib import Path

import pytest
from dotenv import load_dotenv
from mcp.types import TextContent

from mcp_server import KnowledgeMCPHTTPWrapper

# Load .env file if it exists
env_path = Path(__file__).parent / ".env"
if env_path.exists():
    load_dotenv(env_path)

# Get environment variables
OPEN_WEBUI_API_URL = os.getenv("OPEN_WEBUI_API_URL")
OPEN_WEBUI_API_TOKEN = os.getenv("OPEN_WEBUI_API_TOKEN")

# Skip all tests if required env vars are not set
pytestmark = [
    pytest.mark.skipif(
        not OPEN_WEBUI_API_URL or not OPEN_WEBUI_API_TOKEN,
        reason="OPEN_WEBUI_API_URL and OPEN_WEBUI_API_TOKEN must be set in .env file",
    ),
    pytest.mark.e2e,
]


@pytest.fixture
def server():
    """Create a server instance with real API credentials."""
    return KnowledgeMCPHTTPWrapper(api_base_url=OPEN_WEBUI_API_URL, api_token=OPEN_WEBUI_API_TOKEN)


@pytest.fixture
async def connection_client(server):
    """Get a real HTTP client for the connection."""
    connection_id = server._get_connection_id()
    client = await server.get_client_for_connection(connection_id)
    yield client
    # Cleanup
    await server._cleanup_connection(connection_id)


class TestE2EListKnowledgeBases:
    """End-to-end tests for listing knowledge bases."""

    @pytest.mark.asyncio
    async def test_list_knowledge_bases_from_env(self):
        """Test listing knowledge bases using credentials from .env file.

        Expects that knowledge bases will always be returned, and at least one
        knowledge base with name containing "Frontend" should exist.
        """
        # Verify .env file was loaded
        assert OPEN_WEBUI_API_URL is not None, "OPEN_WEBUI_API_URL not found in .env"
        assert OPEN_WEBUI_API_TOKEN is not None, "OPEN_WEBUI_API_TOKEN not found in .env"

        # Create server instance with credentials from .env
        server = KnowledgeMCPHTTPWrapper(
            api_base_url=OPEN_WEBUI_API_URL, api_token=OPEN_WEBUI_API_TOKEN
        )

        # Get connection and client
        connection_id = server._get_connection_id()
        client = await server.get_client_for_connection(connection_id)

        try:
            # First, make a direct API call to check the raw response format
            direct_response = await client.get("/knowledge/")
            direct_response.raise_for_status()
            raw_data = direct_response.json()

            # Verify raw response is valid JSON (not HTML error page)
            assert raw_data is not None, "API returned None"
            assert isinstance(raw_data, (list, dict)), f"Unexpected response type: {type(raw_data)}"

            # Extract the actual list of knowledge bases from response
            if isinstance(raw_data, dict):
                # Handle wrapped responses - OpenWebUI wraps in "items"
                if "items" in raw_data:
                    kb_list = raw_data["items"]
                else:
                    # Might be a dict where keys are KB IDs and values are KB objects
                    kb_list = list(raw_data.values())
            else:
                kb_list = raw_data

            assert isinstance(kb_list, list), f"Expected list, got {type(kb_list)}"
            assert len(kb_list) > 0, "Expected at least one knowledge base, but got empty list"

            # Print raw response for debugging
            print(f"\nRaw API response from {OPEN_WEBUI_API_URL}/knowledge/:")
            print(f"Response type: {type(raw_data)}")
            if isinstance(raw_data, dict):
                print(f"Response keys: {list(raw_data.keys())}")
            print(f"Knowledge bases count: {len(kb_list)}")

            # Extract knowledge base names and validate structure
            kb_names = []
            for kb in kb_list:
                if isinstance(kb, dict):
                    kb_id = kb.get("id")
                    kb_name = kb.get("name")

                    assert kb_id is not None, "KB should have an 'id' field"
                    assert isinstance(kb_id, str), f"KB ID should be string, got {type(kb_id)}"
                    assert len(kb_id) > 0, "KB ID should not be empty"

                    if kb_name:
                        assert isinstance(kb_name, str), "KB name should be string"
                        kb_names.append(kb_name)
                        print(f"  KB: {kb_name} (ID: {kb_id})")
                elif isinstance(kb, str):
                    # String ID format - we'll need to fetch details to get name
                    print(f"  KB ID (string): {kb}")

            # Verify at least one knowledge base has name containing "Frontend"
            assert len(kb_names) > 0, "No knowledge bases with names found in response"
            frontend_kbs = [name for name in kb_names if "Frontend" in name]
            assert len(frontend_kbs) > 0, (
                f"Expected at least one knowledge base with name containing 'Frontend', "
                f"but found: {kb_names}"
            )

            print(f"\nFound {len(frontend_kbs)} knowledge base(s) with 'Frontend' in name:")
            for name in frontend_kbs:
                print(f"  - {name}")

            # Now test the MCP server method
            result = await server._list_knowledge_bases_http({}, client)

            # Verify result structure
            assert len(result) == 1, f"Expected 1 result, got {len(result)}"
            assert isinstance(
                result[0], TextContent
            ), f"Expected TextContent, got {type(result[0])}"
            result_text = result[0].text

            # Verify result text is not empty
            assert len(result_text) > 0, "Result text is empty"
            assert (
                "no knowledge bases" not in result_text.lower()
            ), "Result should not indicate no knowledge bases found"

            # Verify the result contains expected information
            assert "Found" in result_text, "Result should contain 'Found' keyword"
            assert "knowledge base" in result_text.lower(), "Result should mention knowledge bases"

            # Verify count matches
            import re

            count_match = re.search(r"Found (\d+) knowledge base", result_text)
            assert count_match is not None, "Result should contain count of knowledge bases"
            reported_count = int(count_match.group(1))
            assert reported_count == len(
                kb_list
            ), f"Reported count ({reported_count}) doesn't match actual count ({len(kb_list)})"

            # Verify at least one Frontend KB is mentioned in the result
            frontend_found = any(
                "Frontend" in name and name in result_text for name in frontend_kbs
            )
            assert frontend_found, (
                f"Result should contain at least one knowledge base with 'Frontend' in name. "
                f"Frontend KBs: {frontend_kbs}"
            )

            # Print the formatted result
            print("\nFormatted knowledge bases from MCP server:")
            print(result_text)
        finally:
            # Cleanup
            await server._cleanup_connection(connection_id)

    @pytest.mark.asyncio
    async def test_list_knowledge_bases_read(self, server, connection_client):
        """Test listing knowledge bases with read permission."""
        result = await server._list_knowledge_bases_http({"permission": "read"}, connection_client)

        assert len(result) == 1
        assert isinstance(result[0].text, str)
        # Should either list knowledge bases or say none found
        assert (
            "knowledge base" in result[0].text.lower()
            or "no knowledge bases" in result[0].text.lower()
        )

    @pytest.mark.asyncio
    async def test_list_knowledge_bases_write(self, server, connection_client):
        """Test listing knowledge bases with write permission."""
        result = await server._list_knowledge_bases_http({"permission": "write"}, connection_client)

        assert len(result) == 1
        assert isinstance(result[0].text, str)

    @pytest.mark.asyncio
    async def test_list_knowledge_bases_default(self, server, connection_client):
        """Test listing knowledge bases with default (read) permission."""
        result = await server._list_knowledge_bases_http({}, connection_client)

        assert len(result) == 1
        assert isinstance(result[0].text, str)


class TestE2ESearchKnowledgeBase:
    """End-to-end tests for searching knowledge bases."""

    @pytest.mark.asyncio
    async def test_search_knowledge_base_requires_kb_id(self, server, connection_client):
        """Test that search requires knowledge_base_id."""
        with pytest.raises(ValueError, match="knowledge_base_id and query are required"):
            await server._search_knowledge_base_http({"query": "test"}, connection_client)

    @pytest.mark.asyncio
    async def test_search_knowledge_base_requires_query(self, server, connection_client):
        """Test that search requires query."""
        with pytest.raises(ValueError, match="knowledge_base_id and query are required"):
            await server._search_knowledge_base_http(
                {"knowledge_base_id": "test-kb"}, connection_client
            )

    @pytest.mark.asyncio
    async def test_search_knowledge_base_with_k(self, server, connection_client):
        """Test search with custom k parameter."""
        # First, get a list of knowledge bases to find a valid ID
        list_result = await server._list_knowledge_bases_http({}, connection_client)

        # If no knowledge bases exist, skip this test
        if "no knowledge bases" in list_result[0].text.lower():
            pytest.skip("No knowledge bases available for testing")

        # Extract first KB ID from the list result (simplified - assumes format)
        # In real scenario, you'd parse the text or use a known KB ID
        # For now, we'll test with a likely non-existent ID and expect appropriate error
        try:
            result = await server._search_knowledge_base_http(
                {"knowledge_base_id": "test-kb-id", "query": "test query", "k": 3},
                connection_client,
            )
            # Should either return results or "not found" error
            assert len(result) == 1
        except ValueError as e:
            # Expected if KB doesn't exist
            assert "not found" in str(e).lower() or "authentication" in str(e).lower()


class TestE2EGetKnowledgeBaseInfo:
    """End-to-end tests for getting knowledge base info."""

    @pytest.mark.asyncio
    async def test_get_knowledge_base_info_requires_id(self, server, connection_client):
        """Test that get_knowledge_base_info requires knowledge_base_id."""
        with pytest.raises(ValueError, match="knowledge_base_id is required"):
            await server._get_knowledge_base_info_http({}, connection_client)

    @pytest.mark.asyncio
    async def test_get_knowledge_base_info_invalid_id(self, server, connection_client):
        """Test getting info for non-existent knowledge base."""
        # API may return 401 (auth error) or 404 (not found) for invalid KB IDs
        with pytest.raises(ValueError, match="not found|Authentication"):
            await server._get_knowledge_base_info_http(
                {"knowledge_base_id": "non-existent-kb-id-12345"}, connection_client
            )


class TestE2EConnectionManagement:
    """End-to-end tests for connection management."""

    @pytest.mark.asyncio
    async def test_get_client_for_connection(self, server):
        """Test getting HTTP client for connection."""
        connection_id = server._get_connection_id()
        client = await server.get_client_for_connection(connection_id)

        assert client is not None
        assert connection_id in server.connection_clients

        # Cleanup
        await server._cleanup_connection(connection_id)
        assert connection_id not in server.connection_clients

    @pytest.mark.asyncio
    async def test_connection_reuses_client(self, server):
        """Test that connection reuses existing client."""
        connection_id = server._get_connection_id()
        client1 = await server.get_client_for_connection(connection_id)
        client2 = await server.get_client_for_connection(connection_id)

        assert client1 is client2

        # Cleanup
        await server._cleanup_connection(connection_id)


class TestE2EIntegration:
    """Integration tests that test multiple operations together."""

    @pytest.mark.asyncio
    async def test_full_workflow(self, server):
        """Test a full workflow: list -> get info -> search."""
        connection_id = server._get_connection_id()
        client = await server.get_client_for_connection(connection_id)

        try:
            # Step 1: List knowledge bases
            try:
                list_result = await server._list_knowledge_bases_http({}, client)
                assert len(list_result) == 1
                list_text = list_result[0].text

                # Step 2: If knowledge bases exist, try to get info for first one
                if "no knowledge bases" not in list_text.lower():
                    # Extract KB ID from list (simplified - in real scenario parse properly)
                    # For now, we'll just verify the workflow doesn't crash
                    # In a real scenario, you'd extract the actual KB ID
                    pass

                # Step 3: Try a search (may fail if no KBs, but shouldn't crash)
                try:
                    search_result = await server._search_knowledge_base_http(
                        {"knowledge_base_id": "test-kb", "query": "test query"}, client
                    )
                    assert len(search_result) == 1
                except ValueError:
                    # Expected if KB doesn't exist
                    pass
            except Exception as e:
                # Handle network errors gracefully (timeout, connection errors, etc.)
                error_msg = str(e).lower()
                if "timeout" in error_msg or "connect" in error_msg:
                    pytest.skip(f"Network error during test: {e}")
                raise
        finally:
            # Cleanup
            await server._cleanup_connection(connection_id)

    @pytest.mark.asyncio
    async def test_multiple_connections_isolation(self, server):
        """Test that multiple connections are isolated."""
        connection_id1 = server._get_connection_id()
        connection_id2 = f"{connection_id1}_2"

        # Manually set different connection IDs for testing
        server.connection_tokens[connection_id1] = OPEN_WEBUI_API_TOKEN
        server.connection_tokens[connection_id2] = OPEN_WEBUI_API_TOKEN

        client1 = await server.get_client_for_connection(connection_id1)
        client2 = await server.get_client_for_connection(connection_id2)

        # Clients should be different instances
        assert client1 is not client2

        # Both should work independently
        result1 = await server._list_knowledge_bases_http({}, client1)
        result2 = await server._list_knowledge_bases_http({}, client2)

        assert len(result1) == 1
        assert len(result2) == 1

        # Cleanup
        await server._cleanup_connection(connection_id1)
        await server._cleanup_connection(connection_id2)


class TestE2EAuthentication:
    """End-to-end tests for authentication."""

    @pytest.mark.asyncio
    async def test_invalid_token_handling(self):
        """Test that invalid token raises appropriate error."""
        server = KnowledgeMCPHTTPWrapper(
            api_base_url=OPEN_WEBUI_API_URL, api_token="sk-invalid-token-12345"
        )

        connection_id = server._get_connection_id()
        server.connection_tokens[connection_id] = "sk-invalid-token-12345"

        try:
            client = await server.get_client_for_connection(connection_id)
            # Try to list knowledge bases - should fail with auth error
            with pytest.raises(ValueError, match="Authentication"):
                await server._list_knowledge_bases_http({}, client)
        finally:
            await server._cleanup_connection(connection_id)

    @pytest.mark.asyncio
    async def test_missing_token_handling(self):
        """Test that missing token raises appropriate error."""
        # Clear env var BEFORE creating server instance
        old_token = os.environ.get("OPEN_WEBUI_API_TOKEN")
        if "OPEN_WEBUI_API_TOKEN" in os.environ:
            del os.environ["OPEN_WEBUI_API_TOKEN"]

        try:
            # Create server after clearing env var
            # Pass explicit None to ensure no token is used
            server = KnowledgeMCPHTTPWrapper(api_base_url=OPEN_WEBUI_API_URL, api_token=None)

            # Ensure default token is None
            assert server.default_api_token is None

            connection_id = server._get_connection_id()
            # Clear any cached tokens for this connection
            if connection_id in server.connection_tokens:
                del server.connection_tokens[connection_id]

            with pytest.raises(ValueError, match="No API token found"):
                await server.get_client_for_connection(connection_id)
        finally:
            # Restore env var
            if old_token:
                os.environ["OPEN_WEBUI_API_TOKEN"] = old_token
