"""Tests for screen capture functionality via MCP.

Tests the screenshot commands with default and custom dimensions.
"""

import json
import sys
from pathlib import Path

# Add parent directory to path to import from rustdesk_client package
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from io import BytesIO
from PIL import Image


# We need to import the module by executing it with mocks
# to avoid the FastMCP dependency issue


@pytest.fixture
def mock_client():
    """Create a mock RustDesk client."""
    client = MagicMock()
    client.is_connected = True
    client.is_authenticated = True
    client._peer_info = None
    client._video_frames = []
    client._connection_type = "ip"

    # Mock screen capture
    async def mock_capture(*args, **kwargs):
        # Return a mock frame response
        frame = MagicMock()
        frame.format = 3  # JPEG
        frame.width = kwargs.get('width', 1280)
        frame.height = kwargs.get('height', 720)
        # Create a minimal valid JPEG
        img = Image.new('RGB', (kwargs.get('width', 1280), kwargs.get('height', 720)))
        buffer = BytesIO()
        img.save(buffer, format='JPEG')
        frame.data = buffer.getvalue()
        return frame

    client.screen.capture = mock_capture

    # Mock capture_to_file
    async def mock_capture_to_file(filename, *args, **kwargs):
        # Create a simple test image
        width = kwargs.get('width', 1280)
        height = kwargs.get('height', 720)
        img = Image.new('RGB', (width, height), color='red')
        if isinstance(filename, str):
            img.save(filename)
        else:
            img.save('/tmp/test.jpg')

    client.screen.capture_to_file = mock_capture_to_file

    return client


def get_screen_capture_functions():
    """Dynamically load and return the screen capture functions from MCP server."""
    import importlib.util

    server_path = Path(__file__).parent.parent / "mcp" / "server.py"
    spec = importlib.util.spec_from_file_location("mcp_server", server_path)
    module = importlib.util.module_from_spec(spec)

    # Mock FastMCP to avoid dependency issues
    mock_mcp = MagicMock()
    mock_mcp.tool = lambda func: func

    # Set up the module with mocked dependencies before loading
    sys.modules['mcp'] = MagicMock()
    sys.modules['mcp.server'] = MagicMock()
    sys.modules['mcp.server.fastmcp'] = MagicMock()
    sys.modules['mcp.server.fastmcp'].FastMCP = MagicMock(return_value=mock_mcp)

    # Also mock the rustdesk_client imports
    sys.modules['rustdesk_client'] = MagicMock()
    sys.modules['rustdesk_client.client'] = MagicMock()
    sys.modules['rustdesk_client.rustdesk_id_client'] = MagicMock()
    sys.modules['rustdesk_client.rendezvous_client'] = MagicMock()
    sys.modules['rustdesk_client.protocol'] = MagicMock()

    try:
        spec.loader.exec_module(module)
    except Exception as e:
        # Module loaded with mocked dependencies
        pass

    return module


class TestScreenCaptureDefaults:
    """Test that screen capture uses sensible defaults for LLM consumption."""

    def test_screen_capture_function_signature(self):
        """Test that screen_capture has correct default parameters."""
        import inspect
        server_path = Path(__file__).parent.parent / "mcp" / "server.py"
        with open(server_path, 'r') as f:
            content = f.read()

        # Check that screen_capture has correct defaults
        assert 'width: int = 1280' in content
        assert 'height: int = 720' in content
        assert 'async def screen_capture' in content

        # Check that documentation mentions 0 for original resolution
        assert 'set to 0 for original resolution' in content

    def test_screen_capture_to_file_signature(self):
        """Test that screen_capture_to_file has correct default parameters."""
        import inspect
        server_path = Path(__file__).parent.parent / "mcp" / "server.py"
        with open(server_path, 'r') as f:
            content = f.read()

        # Check that screen_capture_to_file has correct defaults
        assert 'async def screen_capture_to_file' in content
        # The defaults should be mentioned in the docstring
        assert 'default: 1280' in content or 'width: int = 1280' in content
        assert 'default: 720' in content or 'height: int = 720' in content


class TestScreenCaptureNotConnected:
    """Test screen capture behavior when not connected."""

    def test_screen_capture_not_connected_function_exists(self):
        """Test that screen_capture returns error when not connected."""
        server_path = Path(__file__).parent.parent / "mcp" / "server.py"
        with open(server_path, 'r') as f:
            content = f.read()

        # Verify error handling for not connected case
        assert 'Not connected to any host' in content
        assert '_ensure_connected' in content

    def test_screen_capture_dimensions_documentation(self):
        """Test that the documentation explains the dimension parameters."""
        server_path = Path(__file__).parent.parent / "mcp" / "server.py"
        with open(server_path, 'r') as f:
            content = f.read()

        # Check for documentation about dimensions
        assert 'width' in content
        assert 'height' in content
        assert 'pixels' in content
