"""Unit tests for main RustDesk client module."""

import asyncio
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch, call
import websockets

from rustdesk_client.client import RustDeskClient
from rustdesk_client.protocol import MouseEvent, KeyEvent, FrameRequest, KeyboardMode, ControlKey


class MockWebSocket:
    """Mock WebSocket for testing."""

    def __init__(self):
        self.sent_messages = []
        self.received_messages = []
        self.closed = False

    async def send(self, message):
        """Mock send method."""
        self.sent_messages.append(message)

    async def recv(self):
        """Mock receive method."""
        if self.received_messages:
            return self.received_messages.pop(0)
        await asyncio.sleep(0.1)
        return "{}"

    async def close(self):
        """Mock close method."""
        self.closed = True

    def __aiter__(self):
        """Mock async iterator."""
        return self

    async def __anext__(self):
        """Mock async next."""
        if self.received_messages:
            return self.received_messages.pop(0)
        raise StopAsyncIteration


class TestRustDeskClient:
    """Tests for RustDeskClient class."""

    @pytest.fixture
    def mock_websocket(self):
        """Create a mock websocket."""
        ws = MockWebSocket()
        # Add auth success response
        auth_response = json.dumps({"id": 1, "success": True})
        ws.received_messages.append(auth_response)
        return ws

    @pytest.mark.asyncio
    async def test_init(self):
        """Test client initialization."""
        client = RustDeskClient(
            host="192.168.1.100",
            password="test123",
            port=21114,
            timeout=10.0
        )

        assert client.host == "192.168.1.100"
        assert client.password == "test123"
        assert client.port == 21114
        assert client.timeout == 10.0
        assert client._websocket is None
        assert client._connected is False
        assert client._authenticated is False

    @pytest.mark.asyncio
    async def test_connect(self, mock_websocket):
        """Test connecting to RustDesk host."""
        with patch('websockets.connect', new_callable=AsyncMock) as mock_connect:
            mock_connect.return_value = mock_websocket

            client = await RustDeskClient.connect(
                host="192.168.1.100",
                password="test123"
            )

            assert client.is_connected is True
            assert client.is_authenticated is True
            mock_connect.assert_called_once()

            await client.close()

    @pytest.mark.asyncio
    async def test_connect_timeout(self):
        """Test connection timeout."""
        async def timeout_connect(*args, **kwargs):
            await asyncio.sleep(1)

        with patch('websockets.connect', side_effect=timeout_connect):
            with pytest.raises(ConnectionError, match="Connection timeout"):
                await RustDeskClient.connect(
                    host="192.168.1.100",
                    password="test123",
                    timeout=0.1
                )

    @pytest.mark.asyncio
    async def test_authentication_success(self, mock_websocket):
        """Test successful authentication."""
        with patch('websockets.connect', new_callable=AsyncMock) as mock_connect:
            mock_connect.return_value = mock_websocket

            client = await RustDeskClient.connect(
                host="192.168.1.100",
                password="correct_password"
            )

            assert client.is_authenticated is True
            await client.close()

    @pytest.mark.asyncio
    async def test_authentication_failure(self):
        """Test failed authentication."""
        ws = MockWebSocket()
        # Add auth failure response
        auth_response = json.dumps({"id": 1, "success": False, "message": "Wrong password"})
        ws.received_messages.append(auth_response)

        with patch('websockets.connect', new_callable=AsyncMock) as mock_connect:
            mock_connect.return_value = ws

            with pytest.raises((PermissionError, ConnectionError)):
                await RustDeskClient.connect(
                    host="192.168.1.100",
                    password="wrong_password"
                )

    @pytest.mark.asyncio
    async def test_mouse_controller_property(self, mock_websocket):
        """Test accessing mouse controller."""
        with patch('websockets.connect', new_callable=AsyncMock) as mock_connect:
            mock_connect.return_value = mock_websocket

            client = await RustDeskClient.connect(
                host="192.168.1.100",
                password="test123"
            )

            mouse = client.mouse
            assert mouse is not None
            await client.close()

    @pytest.mark.asyncio
    async def test_keyboard_controller_property(self, mock_websocket):
        """Test accessing keyboard controller."""
        with patch('websockets.connect', new_callable=AsyncMock) as mock_connect:
            mock_connect.return_value = mock_websocket

            client = await RustDeskClient.connect(
                host="192.168.1.100",
                password="test123"
            )

            keyboard = client.keyboard
            assert keyboard is not None
            await client.close()

    @pytest.mark.asyncio
    async def test_screen_controller_property(self, mock_websocket):
        """Test accessing screen controller."""
        with patch('websockets.connect', new_callable=AsyncMock) as mock_connect:
            mock_connect.return_value = mock_websocket

            client = await RustDeskClient.connect(
                host="192.168.1.100",
                password="test123"
            )

            screen = client.screen
            assert screen is not None
            await client.close()

    @pytest.mark.asyncio
    async def test_file_controller_property(self, mock_websocket):
        """Test accessing file controller."""
        with patch('websockets.connect', new_callable=AsyncMock) as mock_connect:
            mock_connect.return_value = mock_websocket

            client = await RustDeskClient.connect(
                host="192.168.1.100",
                password="test123"
            )

            file = client.file
            assert file is not None
            await client.close()

    @pytest.mark.asyncio
    async def test_controller_property_not_connected(self):
        """Test accessing controllers when not connected."""
        client = RustDeskClient(host="192.168.1.100", password="test123")

        with pytest.raises(ConnectionError, match="Not connected"):
            _ = client.mouse

        with pytest.raises(ConnectionError, match="Not connected"):
            _ = client.keyboard

        with pytest.raises(ConnectionError, match="Not connected"):
            _ = client.screen

        with pytest.raises(ConnectionError, match="Not connected"):
            _ = client.file

    @pytest.mark.asyncio
    async def test_send_mouse_event(self, mock_websocket):
        """Test sending mouse event."""
        with patch('websockets.connect', new_callable=AsyncMock) as mock_connect:
            mock_connect.return_value = mock_websocket

            client = await RustDeskClient.connect(
                host="192.168.1.100",
                password="test123"
            )

            event = MouseEvent(x=100, y=200, mask=1, event_type=0)
            await client._send_mouse_event(event)

            # Verify message was sent
            assert len(mock_websocket.sent_messages) > 1  # Auth + mouse event

            await client.close()

    @pytest.mark.asyncio
    async def test_send_key_event(self, mock_websocket):
        """Test sending keyboard event."""
        with patch('websockets.connect', new_callable=AsyncMock) as mock_connect:
            mock_connect.return_value = mock_websocket

            client = await RustDeskClient.connect(
                host="192.168.1.100",
                password="test123"
            )

            event = KeyEvent(mode=KeyboardMode.LEGACY, chr=65, code=65, down=True)
            await client._send_key_event(event)

            # Verify message was sent
            assert len(mock_websocket.sent_messages) > 1

            await client.close()

    @pytest.mark.asyncio
    async def test_request_frame(self, mock_websocket):
        """Test requesting screen frame."""
        with patch('websockets.connect', new_callable=AsyncMock) as mock_connect:
            mock_connect.return_value = mock_websocket

            client = await RustDeskClient.connect(
                host="192.168.1.100",
                password="test123"
            )

            # Mock the _wait_for_response to return frame data
            async def mock_wait(msg_id, timeout=5.0):
                return {
                    "data": "48656c6c6f",  # "Hello" in hex
                    "width": 1920,
                    "height": 1080,
                    "format": 1
                }

            client._wait_for_response = mock_wait

            request = FrameRequest(display_idx=0, width=1920, height=1080)
            response = await client._request_frame(request)

            assert response.width == 1920
            assert response.height == 1080
            assert response.format == 1

            await client.close()

    @pytest.mark.asyncio
    async def test_next_id(self):
        """Test message ID generation."""
        client = RustDeskClient(host="192.168.1.100", password="test123")

        id1 = client._next_id()
        id2 = client._next_id()
        id3 = client._next_id()

        assert id1 == 1
        assert id2 == 2
        assert id3 == 3

    @pytest.mark.asyncio
    async def test_is_connected_property(self, mock_websocket):
        """Test is_connected property."""
        with patch('websockets.connect', new_callable=AsyncMock) as mock_connect:
            mock_connect.return_value = mock_websocket

            client = RustDeskClient(host="192.168.1.100", password="test123")
            assert client.is_connected is False

            await client._connect()
            assert client.is_connected is True

            await client.close()
            assert client.is_connected is False

    @pytest.mark.asyncio
    async def test_is_authenticated_property(self, mock_websocket):
        """Test is_authenticated property."""
        with patch('websockets.connect', new_callable=AsyncMock) as mock_connect:
            mock_connect.return_value = mock_websocket

            client = RustDeskClient(host="192.168.1.100", password="test123")
            assert client.is_authenticated is False

            await client._connect()
            assert client.is_authenticated is True

            await client.close()

    @pytest.mark.asyncio
    async def test_close(self, mock_websocket):
        """Test closing connection."""
        with patch('websockets.connect', new_callable=AsyncMock) as mock_connect:
            mock_connect.return_value = mock_websocket

            client = await RustDeskClient.connect(
                host="192.168.1.100",
                password="test123"
            )

            assert client.is_connected is True

            await client.close()

            assert client.is_connected is False
            assert client._websocket is None
            assert mock_websocket.closed is True

    @pytest.mark.asyncio
    async def test_context_manager(self, mock_websocket):
        """Test using client as async context manager."""
        with patch('websockets.connect', new_callable=AsyncMock) as mock_connect:
            mock_connect.return_value = mock_websocket

            client = await RustDeskClient.connect(
                host="192.168.1.100",
                password="test123"
            )

            async with client:
                assert client.is_connected is True

            # Should be closed after context
            assert mock_websocket.closed is True

    @pytest.mark.asyncio
    async def test_send_message_not_connected(self):
        """Test sending message when not connected."""
        client = RustDeskClient(host="192.168.1.100", password="test123")

        with pytest.raises(ConnectionError, match="Not connected"):
            await client._send_message({"test": "message"})

    @pytest.mark.asyncio
    async def test_wait_for_response_timeout(self, mock_websocket):
        """Test waiting for response with timeout."""
        with patch('websockets.connect', new_callable=AsyncMock) as mock_connect:
            mock_connect.return_value = mock_websocket

            client = await RustDeskClient.connect(
                host="192.168.1.100",
                password="test123"
            )

            # Wait for non-existent message ID
            with pytest.raises(TimeoutError, match="No response"):
                await client._wait_for_response(9999, timeout=0.1)

            await client.close()

    @pytest.mark.asyncio
    async def test_connect_from_address_book(self):
        """Test connecting from address book entry."""
        from rustdesk_client.address_book import AddressBook, AddressBookEntry
        import tempfile
        from pathlib import Path

        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            temp_path = Path(f.name)

        try:
            book = AddressBook(address_book_file=temp_path)
            entry = AddressBookEntry(
                name="Test PC",
                connection_type="ip",
                address="192.168.1.100",
                port=21114,
                password="test123"
            )
            book.add_entry(entry)

            mock_ws = MockWebSocket()
            auth_response = json.dumps({"id": 1, "success": True})
            mock_ws.received_messages.append(auth_response)

            with patch('websockets.connect', new_callable=AsyncMock) as mock_connect:
                mock_connect.return_value = mock_ws

                client = await RustDeskClient.connect_from_address_book(
                    "Test PC",
                    address_book=book
                )

                assert client.host == "192.168.1.100"
                assert client.port == 21114
                assert client.is_connected is True

                await client.close()
        finally:
            if temp_path.exists():
                temp_path.unlink()

    @pytest.mark.asyncio
    async def test_connect_from_address_book_not_found(self):
        """Test connecting from address book with nonexistent entry."""
        from rustdesk_client.address_book import AddressBook
        import tempfile
        from pathlib import Path

        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            temp_path = Path(f.name)

        try:
            book = AddressBook(address_book_file=temp_path)

            with pytest.raises(KeyError, match="not found"):
                await RustDeskClient.connect_from_address_book(
                    "Nonexistent",
                    address_book=book
                )
        finally:
            if temp_path.exists():
                temp_path.unlink()

    @pytest.mark.asyncio
    async def test_connect_from_address_book_wrong_type(self):
        """Test connecting from address book with ID-based entry."""
        from rustdesk_client.address_book import AddressBook, AddressBookEntry
        import tempfile
        from pathlib import Path

        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            temp_path = Path(f.name)

        try:
            book = AddressBook(address_book_file=temp_path)
            entry = AddressBookEntry(
                name="Test PC",
                connection_type="id",  # ID type, not IP
                address="123456789",
                password="test123"
            )
            book.add_entry(entry)

            with pytest.raises(ValueError, match="not an IP-based connection"):
                await RustDeskClient.connect_from_address_book(
                    "Test PC",
                    address_book=book
                )
        finally:
            if temp_path.exists():
                temp_path.unlink()

    @pytest.mark.asyncio
    async def test_connect_from_address_book_no_password(self):
        """Test connecting from address book entry without password."""
        from rustdesk_client.address_book import AddressBook, AddressBookEntry
        import tempfile
        from pathlib import Path

        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            temp_path = Path(f.name)

        try:
            book = AddressBook(address_book_file=temp_path)
            entry = AddressBookEntry(
                name="Test PC",
                connection_type="ip",
                address="192.168.1.100",
                password=None  # No password
            )
            book.add_entry(entry)

            with pytest.raises(ValueError, match="has no password configured"):
                await RustDeskClient.connect_from_address_book(
                    "Test PC",
                    address_book=book
                )
        finally:
            if temp_path.exists():
                temp_path.unlink()
