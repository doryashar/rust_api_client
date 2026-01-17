"""Main RustDesk client for connecting to and controlling remote hosts.

This module provides the main client class for establishing connections
to RustDesk hosts and performing remote control operations.
"""

import asyncio
import json
import logging
from typing import Optional

import websockets

from rustdesk_client.mouse import MouseController
from rustdesk_client.keyboard import KeyboardController
from rustdesk_client.screen import ScreenCapture
from rustdesk_client.file import FileController
from rustdesk_client.protocol import MouseEvent, KeyEvent, FrameRequest

# Configure logging
logger = logging.getLogger(__name__)

# Default RustDesk ports
DEFAULT_HBBS_PORT = 21116  # Rendezvous server
DEFAULT_HBBR_PORT = 21117  # Relay server
DEFAULT_API_PORT = 21114   # API server

# Message types (based on RustDesk protobuf definitions)
MSG_TYPE_AUTH = 1
MSG_TYPE_AUTH_RESPONSE = 2
MSG_TYPE_MOUSE = 20
MSG_TYPE_KEY = 21
MSG_TYPE_FRAME_REQUEST = 30
MSG_TYPE_FRAME_RESPONSE = 31


class RustDeskClient:
    """Main client for connecting to and controlling a RustDesk host.

    This class handles the connection to a RustDesk server and provides
    access to mouse, keyboard, screen capture, and file operations.

    Example:
        >>> async with RustDeskClient.connect(host="192.168.1.100", password="pass123") as client:
        ...     # Take a screenshot
        ...     img = await client.screen.capture_as_image()
        ...     img.save("screenshot.png")
        ...
        ...     # Move mouse
        ...     await client.mouse.move_to(500, 300)
        ...
        ...     # Click
        ...     await client.mouse.left_click()
        ...
        ...     # Type text
        ...     await client.keyboard.type("Hello, World!")
        ...
        ...     # Send a key sequence
        ...     await client.keyboard.hotkey_string("Ctrl+Shift+M")
        ...
        ...     # List files
        ...     entries = await client.file.list_files("/home/user/Documents")
        ...     for entry in entries:
        ...         print(f"{entry.name} ({'DIR' if entry.is_directory else 'FILE'})")
        ...
        ...     # Send a file
        ...     await client.file.send_file("./local.txt", "/home/user/remote.txt")
    """

    def __init__(
        self,
        host: str,
        password: str,
        port: int = DEFAULT_API_PORT,
        timeout: float = 10.0,
    ):
        """Initialize a RustDesk client.

        Args:
            host: Host IP address or hostname
            password: Connection password
            port: Port number (default: 21114 for API)
            timeout: Connection timeout in seconds
        """
        self.host = host
        self.password = password
        self.port = port
        self.timeout = timeout
        self._websocket: Optional[websockets.WebSocketClientProtocol] = None
        self._connected = False
        self._authenticated = False
        self._message_id = 0
        self._pending_responses: dict[int, asyncio.Future] = {}

        # Create controllers (they will be initialized after connection)
        self._mouse: Optional[MouseController] = None
        self._keyboard: Optional[KeyboardController] = None
        self._screen: Optional[ScreenCapture] = None
        self._file: Optional[FileController] = None

    @classmethod
    async def connect(
        cls,
        host: str,
        password: str,
        port: int = DEFAULT_API_PORT,
        timeout: float = 10.0,
    ) -> "RustDeskClient":
        """Create and connect a RustDesk client.

        Args:
            host: Host IP address or hostname
            password: Connection password
            port: Port number (default: 21114 for API)
            timeout: Connection timeout in seconds

        Returns:
            Connected RustDeskClient instance

        Example:
            >>> client = await RustDeskClient.connect(
            ...     host="192.168.1.100",
            ...     password="mypassword"
            ... )
        """
        client = cls(host, password, port, timeout)
        await client._connect()
        return client

    @classmethod
    async def connect_from_address_book(
        cls,
        entry_name: str,
        address_book: Optional["AddressBook"] = None,
        timeout: float = 10.0,
    ) -> "RustDeskClient":
        """Create and connect a RustDesk client using an address book entry.

        Args:
            entry_name: Name of the address book entry
            address_book: AddressBook instance (if None, creates a new one)
            timeout: Connection timeout in seconds

        Returns:
            Connected RustDeskClient instance

        Raises:
            KeyError: If entry not found in address book
            ValueError: If entry is not an IP-based connection

        Example:
            >>> from rustdesk_client import AddressBook
            >>> book = AddressBook()
            >>> client = await RustDeskClient.connect_from_address_book("Office PC")
        """
        from rustdesk_client.address_book import AddressBook

        if address_book is None:
            address_book = AddressBook()

        entry = address_book.get_entry(entry_name)
        if entry is None:
            raise KeyError(f"Address book entry '{entry_name}' not found")

        if entry.connection_type != 'ip':
            raise ValueError(
                f"Entry '{entry_name}' is not an IP-based connection. "
                f"Use RustDeskIDClient.connect_from_address_book() instead."
            )

        if entry.password is None:
            raise ValueError(f"Entry '{entry_name}' has no password configured")

        logger.info(f"Connecting to '{entry_name}' ({entry.address}:{entry.port})")
        return await cls.connect(
            host=entry.address,
            password=entry.password,
            port=entry.port,
            timeout=timeout
        )

    async def _connect(self) -> None:
        """Establish connection to the RustDesk host."""
        uri = f"ws://{self.host}:{self.port}/api"
        logger.info(f"Connecting to {uri}")

        try:
            self._websocket = await asyncio.wait_for(
                websockets.connect(uri),
                timeout=self.timeout,
            )
            self._connected = True
            logger.info("WebSocket connection established")

            # Start the message handler task
            asyncio.create_task(self._message_handler())

            # Authenticate
            await self._authenticate()

            # Initialize controllers
            self._init_controllers()

        except asyncio.TimeoutError:
            raise ConnectionError(f"Connection timeout to {self.host}:{self.port}")
        except Exception as e:
            raise ConnectionError(f"Failed to connect: {e}")

    async def _authenticate(self) -> None:
        """Authenticate with the RustDesk host."""
        logger.info("Authenticating...")

        auth_message = {
            "type": MSG_TYPE_AUTH,
            "id": self._next_id(),
            "password": self.password,
        }

        await self._send_message(auth_message)

        # Wait for auth response
        response = await self._wait_for_response(auth_message["id"])

        if response.get("success"):
            self._authenticated = True
            logger.info("Authentication successful")
        else:
            raise PermissionError(f"Authentication failed: {response.get('message')}")

    def _init_controllers(self) -> None:
        """Initialize the mouse, keyboard, screen, and file controllers."""
        self._mouse = MouseController(self._send_mouse_event)
        self._keyboard = KeyboardController(self._send_key_event)
        self._screen = ScreenCapture(self._request_frame)
        self._file = FileController(self._send_message, self._wait_for_response)

    async def _send_mouse_event(self, event: MouseEvent) -> None:
        """Send a mouse event to the host.

        Args:
            event: MouseEvent to send
        """
        message = {
            "type": MSG_TYPE_MOUSE,
            "id": self._next_id(),
            "mask": event.mask,
            "x": event.x,
            "y": event.y,
            "event_type": event.event_type,
            "alt": event.alt,
            "control": event.control,
            "shift": event.shift,
            "command": event.command,
            "wheel": event.wheel,
        }
        await self._send_message(message)

    async def _send_key_event(self, event: KeyEvent) -> None:
        """Send a keyboard event to the host.

        Args:
            event: KeyEvent to send
        """
        message = {
            "type": MSG_TYPE_KEY,
            "id": self._next_id(),
            "mode": event.mode.value,
            "chr": event.chr,
            "code": event.code,
            "down": event.down,
            "press": event.press,
        }

        if event.control_key is not None:
            message["control_key"] = event.control_key.value

        await self._send_message(message)

    async def _request_frame(self, request: FrameRequest):
        """Request a screen frame from the host.

        Args:
            request: FrameRequest

        Returns:
            FrameResponse
        """
        message = {
            "type": MSG_TYPE_FRAME_REQUEST,
            "id": self._next_id(),
            "display_idx": request.display_idx,
            "width": request.width,
            "height": request.height,
            "quality": request.quality,
        }
        await self._send_message(message)

        response = await self._wait_for_response(message["id"])

        from rustdesk_client.protocol import FrameResponse
        return FrameResponse(
            data=bytes.fromhex(response.get("data", "")),
            width=response.get("width", 0),
            height=response.get("height", 0),
            format=response.get("format", 1),
        )

    async def _send_message(self, message: dict) -> None:
        """Send a message to the WebSocket.

        Args:
            message: Message dictionary to send
        """
        if not self._websocket or not self._connected:
            raise ConnectionError("Not connected to RustDesk host")

        await self._websocket.send(json.dumps(message))

    async def _message_handler(self) -> None:
        """Handle incoming messages from the WebSocket."""
        try:
            async for message in self._websocket:
                try:
                    data = json.loads(message)
                    msg_id = data.get("id")

                    if msg_id in self._pending_responses:
                        future = self._pending_responses.pop(msg_id)
                        future.set_result(data)

                except json.JSONDecodeError:
                    logger.warning(f"Invalid JSON received: {message}")
                except Exception as e:
                    logger.error(f"Error handling message: {e}")

        except websockets.exceptions.ConnectionClosed:
            logger.info("Connection closed")
            self._connected = False
        except Exception as e:
            logger.error(f"Message handler error: {e}")
            self._connected = False

    async def _wait_for_response(self, msg_id: int, timeout: float = 5.0) -> dict:
        """Wait for a response message with the given ID.

        Args:
            msg_id: Message ID to wait for
            timeout: Timeout in seconds

        Returns:
            Response message dictionary
        """
        future: asyncio.Future[dict] = asyncio.Future()
        self._pending_responses[msg_id] = future

        try:
            return await asyncio.wait_for(future, timeout=timeout)
        except asyncio.TimeoutError:
            self._pending_responses.pop(msg_id, None)
            raise TimeoutError(f"No response for message {msg_id}")

    def _next_id(self) -> int:
        """Get the next message ID.

        Returns:
            New unique message ID
        """
        self._message_id += 1
        return self._message_id

    @property
    def mouse(self) -> MouseController:
        """Get the mouse controller.

        Returns:
            MouseController instance

        Raises:
            ConnectionError: If not connected
        """
        if not self._mouse:
            raise ConnectionError("Not connected to RustDesk host")
        return self._mouse

    @property
    def keyboard(self) -> KeyboardController:
        """Get the keyboard controller.

        Returns:
            KeyboardController instance

        Raises:
            ConnectionError: If not connected
        """
        if not self._keyboard:
            raise ConnectionError("Not connected to RustDesk host")
        return self._keyboard

    @property
    def screen(self) -> ScreenCapture:
        """Get the screen capture controller.

        Returns:
            ScreenCapture instance

        Raises:
            ConnectionError: If not connected
        """
        if not self._screen:
            raise ConnectionError("Not connected to RustDesk host")
        return self._screen

    @property
    def file(self) -> FileController:
        """Get the file operations controller.

        Returns:
            FileController instance

        Raises:
            ConnectionError: If not connected
        """
        if not self._file:
            raise ConnectionError("Not connected to RustDesk host")
        return self._file

    @property
    def is_connected(self) -> bool:
        """Check if the client is connected.

        Returns:
            True if connected, False otherwise
        """
        return self._connected and self._websocket is not None

    @property
    def is_authenticated(self) -> bool:
        """Check if the client is authenticated.

        Returns:
            True if authenticated, False otherwise
        """
        return self._authenticated

    async def close(self) -> None:
        """Close the connection to the RustDesk host."""
        if self._websocket:
            await self._websocket.close()
            self._websocket = None
        self._connected = False
        self._authenticated = False
        logger.info("Connection closed")

    async def __aenter__(self):
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
