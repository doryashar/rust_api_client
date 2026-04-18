"""RustDesk ID-based client for connecting to peers using RustDesk ID and password.

This module provides a full-featured RustDesk client that:
1. Resolves peer IDs through the rendezvous server
2. Establishes connection via direct connection or relay
3. Authenticates with password
4. Sends mouse and keyboard events
5. Receives screen capture frames

Based on the official RustDesk protocol.
"""

import asyncio
import logging
import socket
import struct
from typing import Optional, Callable
from dataclasses import dataclass

from rustdesk_client import message_pb2
from rustdesk_client.rendezvous_client import RendezvousClient, PeerAddress
from rustdesk_client.mouse import MouseController
from rustdesk_client.keyboard import KeyboardController
from rustdesk_client.protocol import MouseEvent, KeyEvent

# Configure logging
logger = logging.getLogger(__name__)

# Default rendezvous server (public RustDesk servers)
DEFAULT_RENDEZVOUS_SERVER = "rs-ny.rustdesk.com"


@dataclass
class ConnectionInfo:
    """Information about the established connection."""

    peer_id: str
    peer_address: PeerAddress
    authenticated: bool = False
    platform: str = ""
    version: str = ""


class RustDeskIDClient:
    """RustDesk client that connects using peer ID and password.

    This client implements the full RustDesk protocol including:
    - Rendezvous server communication for peer resolution
    - Direct peer-to-peer connection or relay
    - Password authentication
    - Mouse and keyboard control
    - Screen capture

    Example:
        >>> async with RustDeskIDClient.connect(
        ...     peer_id="1900048422",
        ...     password="retwej",
        ...     rendezvous_server="rustdesk-hbbs.cap.relaydomain.com"
        ... ) as client:
        ...     # Move mouse
        ...     await client.mouse.move_to(500, 300)
        ...
        ...     # Click
        ...     await client.mouse.left_click()
        ...
        ...     # Type text
        ...     await client.keyboard.type("Hello!")
        ...
        ...     # Take screenshot
        ...     frame = await client.capture_screen()
    """

    def __init__(
        self,
        peer_id: str,
        password: str,
        rendezvous_server: str = DEFAULT_RENDEZVOUS_SERVER,
        rendezvous_port: int = 21116,
        licence_key: str = "",
    ):
        """Initialize RustDesk ID client.

        Args:
            peer_id: Target peer ID (e.g., "1900048422")
            password: Connection password
            rendezvous_server: Rendezvous server hostname (default: public RustDesk server)
            rendezvous_port: Rendezvous server port (default: 21116)
            licence_key: Server's public key for authentication (empty string for public servers)
        """
        self.peer_id = peer_id
        self.password = password
        self.rendezvous_server = rendezvous_server
        self.rendezvous_port = rendezvous_port
        self.licence_key = licence_key

        self._reader: Optional[asyncio.StreamReader] = None
        self._writer: Optional[asyncio.StreamWriter] = None
        self._connection_info: Optional[ConnectionInfo] = None
        self._message_handler_task: Optional[asyncio.Task] = None
        self._keepalive_task: Optional[asyncio.Task] = None
        self._keepalive_interval: float = 10.0  # Send heartbeat every 10 seconds

        # Authentication synchronization
        self._auth_event = asyncio.Event()
        self._hash_received = False
        self._hash_salt: Optional[str] = None
        self._hash_challenge: Optional[str] = None

        # Controllers
        self._mouse: Optional[MouseController] = None
        self._keyboard: Optional[KeyboardController] = None

        # Video frame storage
        self._video_frames: list = []
        self._frame_event = asyncio.Event()
        self._peer_info: Optional[message_pb2.PeerInfo] = None
        self._login_error: Optional[str] = None

    @classmethod
    async def connect(
        cls,
        peer_id: str,
        password: str,
        rendezvous_server: str = DEFAULT_RENDEZVOUS_SERVER,
        rendezvous_port: int = 21116,
        licence_key: str = "",
    ) -> "RustDeskIDClient":
        """Create and connect a RustDesk client using peer ID.

        Args:
            peer_id: Target peer ID (e.g., "1900048422")
            password: Connection password
            rendezvous_server: Rendezvous server hostname
            rendezvous_port: Rendezvous server port (default: 21116)
            licence_key: Server's public key for authentication (empty string for public servers)

        Returns:
            Connected RustDeskIDClient instance

        Example:
            >>> client = await RustDeskIDClient.connect(
            ...     peer_id="1900048422",
            ...     password="my_password",
            ...     rendezvous_server="rustdesk-hbbs.cap.relaydomain.com",
            ...     licence_key="your_server_public_key"
            ... )
        """
        client = cls(peer_id, password, rendezvous_server, rendezvous_port, licence_key)
        await client._connect()
        return client

    @classmethod
    async def connect_from_address_book(
        cls,
        entry_name: str,
        address_book: Optional["AddressBook"] = None,
        rendezvous_server: Optional[str] = None,
        rendezvous_port: int = 21116,
        licence_key: str = "",
    ) -> "RustDeskIDClient":
        """Create and connect a RustDesk client using an address book entry.

        Args:
            entry_name: Name of the address book entry
            address_book: AddressBook instance (if None, creates a new one)
            rendezvous_server: Rendezvous server (if None, uses default or entry's notes)
            rendezvous_port: Rendezvous server port (default: 21116)
            licence_key: Server's public key for authentication

        Returns:
            Connected RustDeskIDClient instance

        Raises:
            KeyError: If entry not found in address book
            ValueError: If entry is not an ID-based connection

        Example:
            >>> from rustdesk_client import AddressBook
            >>> book = AddressBook()
            >>> client = await RustDeskIDClient.connect_from_address_book(
            ...     "Home PC",
            ...     rendezvous_server="my-server.com"
            ... )
        """
        from rustdesk_client.address_book import AddressBook

        if address_book is None:
            address_book = AddressBook()

        entry = address_book.get_entry(entry_name)
        if entry is None:
            raise KeyError(f"Address book entry '{entry_name}' not found")

        if entry.connection_type != "id":
            raise ValueError(
                f"Entry '{entry_name}' is not an ID-based connection. "
                f"Use RustDeskClient.connect_from_address_book() instead."
            )

        if entry.password is None:
            raise ValueError(f"Entry '{entry_name}' has no password configured")

        # Use provided rendezvous_server or fall back to default
        server = rendezvous_server or DEFAULT_RENDEZVOUS_SERVER

        logger.info(f"Connecting to '{entry_name}' (ID: {entry.address})")
        return await cls.connect(
            peer_id=entry.address,
            password=entry.password,
            rendezvous_server=server,
            rendezvous_port=rendezvous_port,
            licence_key=licence_key,
        )

    async def _connect(self) -> None:
        """Establish connection to the peer."""
        logger.info(
            f"Connecting to peer {self.peer_id} via rendezvous server {self.rendezvous_server}"
        )

        # Step 1: Resolve peer address via rendezvous server
        # The official RustDesk client does NOT register before PunchHoleRequest.
        # Registration (RegisterPk) is only for the HOST side (machine being connected TO).
        # As a CLIENT, we just send PunchHoleRequest directly.

        # We need to keep the rendezvous client alive for relay connection
        # So we don't use context manager here
        rendezvous = RendezvousClient(
            self.rendezvous_server,
            self.rendezvous_port,
            use_tcp=True,  # Official client uses TCP for punch hole
            licence_key=self.licence_key,  # Pass license key for authentication
            auto_register=False,  # DON'T register - we're a client, not a host
        )

        try:
            await rendezvous.connect()
            logger.info(f"Requesting peer address via hole punching...")

            # Get peer address via hole punching
            peer_address = await rendezvous.punch_hole(self.peer_id)
        except Exception as tcp_error:
            # If TCP fails, try UDP
            await rendezvous.close()
            logger.warning(f"TCP rendezvous failed: {tcp_error}, trying UDP...")

            rendezvous = RendezvousClient(
                self.rendezvous_server,
                self.rendezvous_port,
                use_tcp=False,  # Fallback to UDP
                licence_key=self.licence_key,  # Pass license key for authentication
                auto_register=False,  # DON'T register - we're a client, not a host
            )
            await rendezvous.connect()
            logger.info(f"Requesting peer address via hole punching...")

            # Get peer address via hole punching
            peer_address = await rendezvous.punch_hole(self.peer_id)

        logger.info(f"Resolved peer address: {peer_address.host}:{peer_address.port}")
        if peer_address.is_local:
            logger.info(f"Peer is on local network (is_local=True)")

        # Step 2: Connect to peer (direct or via relay)
        # Try direct connection first if is_local, then fall back to relay
        if peer_address.is_local:
            logger.info(f"Trying direct connection first (is_local=True)...")
            try:
                await self._connect_direct(peer_address)
                logger.info("Direct connection succeeded")
                await rendezvous.close()
            except Exception as direct_error:
                logger.warning(f"Direct connection failed: {direct_error}")
                if peer_address.relay_server:
                    logger.info(
                        f"Falling back to relay server: {peer_address.relay_server}"
                    )
                    await self._connect_via_relay(peer_address, rendezvous)
                    await rendezvous.close()
                else:
                    await rendezvous.close()
                    raise ConnectionError(
                        f"Direct connection failed and no relay available: {direct_error}"
                    )
        elif peer_address.relay_server:
            # Relay connection required (peer is behind NAT or use_relay is set)
            logger.info(f"Using relay server: {peer_address.relay_server}")
            await self._connect_via_relay(peer_address, rendezvous)
            # Close the rendezvous connection after relay connection is established
            await rendezvous.close()
        else:
            # Direct connection
            logger.info(
                f"Attempting direct connection to {peer_address.host}:{peer_address.port}"
            )
            await self._connect_direct(peer_address)
            # Close the rendezvous connection after direct connection is established
            await rendezvous.close()

        self._connection_info = ConnectionInfo(
            peer_id=self.peer_id, peer_address=peer_address
        )

        # Step 3: Start message handler
        self._message_handler_task = asyncio.create_task(self._message_handler())

        # Step 4: Authenticate
        await self._authenticate()

        # Step 5: Initialize controllers
        self._init_controllers()

        # Step 6: Start keepalive to prevent connection timeout
        self._keepalive_task = asyncio.create_task(self._keepalive_loop())

        logger.info(f"Successfully connected to peer {self.peer_id}")

    async def _connect_direct(self, peer_address: PeerAddress) -> None:
        """Establish direct TCP connection to peer.

        Args:
            peer_address: Peer address information
        """
        try:
            self._reader, self._writer = await asyncio.open_connection(
                peer_address.host, peer_address.port
            )
            logger.info("Direct connection established")
        except Exception as e:
            raise ConnectionError(f"Failed to connect to peer: {e}")

    async def _connect_via_relay(
        self, peer_address: PeerAddress, rendezvous: "RendezvousClient"
    ) -> None:
        """Establish connection to peer via relay server.
        Following RustDesk's create_relay() logic:
        1. Create NEW TCP connection to relay server (not rendezvous)
        2. Send RequestRelay to relay server
        3. Use the connection for peer communication

        # When PunchHoleResponse contains a relay_server, connect directly to it.
        # The UUID is generated locally and sent in RequestRelay to the relay server.

        Args:
            peer_address: Peer address information (contains relay_server)
            rendezvous: Rendezvous client (already closed)
        """
        if not peer_address.relay_server:
            raise ConnectionError("No relay server provided")

        from rustdesk_client import rendezvous_pb2
        import uuid as uuid_module

        relay_server = peer_address.relay_server
        relay_host = relay_server.split(":")[0] if ":" in relay_server else relay_server
        relay_port = 21117  # RELAY_PORT from RustDesk

        logger.info(f"Setting up relay connection via {relay_host}:{relay_port}")

        # Step 1: Send RequestRelay to rendezvous server
        # This tells the rendezvous server to notify the peer about the relay connection
        connection_uuid = str(uuid_module.uuid4())
        logger.debug(f"Relay connection UUID: {connection_uuid}")

        request = rendezvous_pb2.RequestRelay()
        request.id = self.peer_id
        request.uuid = connection_uuid
        request.relay_server = relay_server
        request.licence_key = self.licence_key
        request.conn_type = 0  # DEFAULT_CONN
        request.token = ""  # Empty token for most setups
        request.secure = False  # No encryption for public servers

        msg = rendezvous_pb2.RendezvousMessage()
        msg.request_relay.CopyFrom(request)

        await rendezvous._send_message(msg.SerializeToString())
        logger.debug("RequestRelay sent to rendezvous server")

        # Step 2: Wait for RelayResponse from rendezvous server
        # Loop to skip any KeyExchange messages
        # Note: Some servers may close the connection after RequestRelay without sending RelayResponse
        relay_response_received = False
        for attempt in range(3):
            try:
                response_data = await rendezvous._recv_message(timeout=10.0)
                response_msg = rendezvous_pb2.RendezvousMessage()
                response_msg.ParseFromString(response_data)

                logger.debug(
                    f"Relay response attempt {attempt + 1}: {[f.name for f, _ in response_msg.ListFields()]}"
                )

                # Skip KeyExchange messages
                if response_msg.HasField("key_exchange"):
                    logger.debug("Skipping KeyExchange message")
                    continue

                if response_msg.HasField("relay_response"):
                    relay_response = response_msg.relay_response

                    # Check for refusal
                    if relay_response.refuse_reason:
                        raise ConnectionError(
                            f"Relay refused: {relay_response.refuse_reason}"
                        )

                    logger.info("RelayResponse received from rendezvous server")
                    relay_response_received = True
                    break
            except asyncio.TimeoutError:
                logger.warning(
                    f"Timeout waiting for RelayResponse (attempt {attempt + 1})"
                )
                continue
            except (
                asyncio.IncompleteReadError,
                ConnectionResetError,
                BrokenPipeError,
            ) as e:
                # Server closed connection - this is acceptable, proceed to relay server
                logger.info(
                    f"Rendezvous server closed connection after RequestRelay: {e}"
                )
                logger.info("Proceeding to connect to relay server directly")
                break

        if not relay_response_received:
            logger.warning(
                "No RelayResponse received, proceeding to connect to relay server anyway"
            )

        # Step 3: Connect directly to the relay server
        logger.info(f"Connecting to relay server {relay_host}:{relay_port}")
        try:
            self._reader, self._writer = await asyncio.open_connection(
                relay_host, relay_port
            )
            logger.info("Connected to relay server")
        except Exception as e:
            raise ConnectionError(f"Failed to connect to relay server: {e}")

        # Step 4: Send RequestRelay to relay server
        # This tells the relay server which peer we want to connect to
        relay_request = rendezvous_pb2.RequestRelay()
        relay_request.id = self.peer_id
        relay_request.uuid = connection_uuid
        relay_request.licence_key = self.licence_key
        relay_request.conn_type = 0  # DEFAULT_CONN
        relay_request.token = ""
        relay_request.secure = False

        relay_msg = rendezvous_pb2.RendezvousMessage()
        relay_msg.request_relay.CopyFrom(relay_request)

        # Send with RustDesk framing
        msg_bytes = relay_msg.SerializeToString()
        length_bytes = self._encode_rustdesk_length(len(msg_bytes))
        self._writer.write(length_bytes + msg_bytes)
        await self._writer.drain()

        logger.info("RequestRelay sent to relay server, connection established")

    async def _authenticate(self) -> None:
        """Authenticate with the peer using password.

        The correct RustDesk authentication flow is:
        1. Server sends Hash message with salt and challenge (strings)
        2. Client computes: SHA256(SHA256(password + salt) + challenge)
        3. Client sends LoginRequest with the hashed password
        4. Server validates and sends LoginResponse
        """
        import hashlib

        logger.info("Authenticating with peer...")

        # Wait for Hash message from server (with timeout)
        try:
            await asyncio.wait_for(self._auth_event.wait(), timeout=10.0)
        except asyncio.TimeoutError:
            raise PermissionError(
                "Authentication timeout - no Hash message received from server"
            )

        if (
            not self._hash_received
            or self._hash_salt is None
            or self._hash_challenge is None
        ):
            raise PermissionError("Authentication failed - no Hash message received")

        # RustDesk authentication uses double-SHA256:
        # Step 1: SHA256(password + salt)
        # If password is already a hash (32 bytes hex), use it directly
        if len(self.password) == 64 and all(
            c in "0123456789abcdef" for c in self.password.lower()
        ):
            # Password is already a SHA256 hash (from config file)
            password_hash = bytes.fromhex(self.password)
            logger.info(f"Using pre-hashed password from config")
        else:
            # Raw password - hash with salt
            hasher1 = hashlib.sha256()
            hasher1.update(self.password.encode("utf-8"))
            hasher1.update(self._hash_salt.encode("utf-8"))
            password_hash = hasher1.digest()

        # Step 2: SHA256(password_hash + challenge)
        hasher2 = hashlib.sha256()
        hasher2.update(password_hash)
        hasher2.update(self._hash_challenge.encode("utf-8"))
        final_hash = hasher2.digest()

        logger.info(f"Sending LoginRequest with password hash: {final_hash.hex()}")

        # Send LoginRequest with the hashed password
        login_request = message_pb2.LoginRequest()
        login_request.username = self.peer_id  # Must match peer's ID or be IP:port
        login_request.password = final_hash
        login_request.my_id = "python-client"
        login_request.my_name = "Python RustDesk Client"
        login_request.version = "1.3.0"  # Match recent RustDesk version
        login_request.video_ack_required = True
        login_request.my_platform = "Linux"
        login_request.session_id = 1

        msg = message_pb2.Message()
        msg.login_request.CopyFrom(login_request)

        # Debug: log the LoginRequest details
        logger.debug(
            f"LoginRequest fields: username='{login_request.username}', "
            f"my_id='{login_request.my_id}', my_name='{login_request.my_name}', "
            f"version='{login_request.version}', video_ack_required={login_request.video_ack_required}"
        )
        logger.debug(f"LoginRequest password bytes: {login_request.password.hex()}")

        # Debug: log the raw message bytes
        raw_msg = msg.SerializeToString()
        logger.debug(f"LoginRequest message size: {len(raw_msg)} bytes")
        logger.debug(f"LoginRequest raw bytes: {raw_msg.hex()}")

        await self._send_message(msg)
        logger.info("LoginRequest sent, waiting for LoginResponse...")

        # Wait for login response (handled by message_handler)
        # Reset the event to wait for LoginResponse
        self._auth_event.clear()
        self._login_error = None
        try:
            await asyncio.wait_for(self._auth_event.wait(), timeout=10.0)
        except asyncio.TimeoutError:
            raise PermissionError(
                "Authentication timeout - no LoginResponse received from server"
            )

        # Check for login error
        if self._login_error:
            raise PermissionError(f"Authentication failed: {self._login_error}")

        if self._connection_info and self._connection_info.authenticated:
            logger.info("Authentication successful")
        else:
            raise PermissionError("Authentication failed - no peer info received")

    def _init_controllers(self) -> None:
        """Initialize mouse and keyboard controllers."""
        self._mouse = MouseController(self._send_mouse_event)
        self._keyboard = KeyboardController(self._send_key_event)

    def _encode_rustdesk_length(self, length: int) -> bytes:
        """Encode length using RustDesk's custom framing format.

        RustDesk uses a variable-length header where:
        - Low 2 bits indicate header size (0-3 = 1-4 bytes)
        - Length is left-shifted by 2 and OR'd with header type

        Args:
            length: Message length to encode

        Returns:
            Encoded length bytes
        """
        if length <= 0x3F:
            return bytes([(length << 2) & 0xFF])
        elif length <= 0x3FFF:
            val = (length << 2) | 0x01
            return bytes([val & 0xFF, (val >> 8) & 0xFF])
        elif length <= 0x3FFFFF:
            val = (length << 2) | 0x02
            return bytes([val & 0xFF, (val >> 8) & 0xFF, (val >> 16) & 0xFF])
        elif length <= 0x3FFFFFFF:
            val = (length << 2) | 0x03
            return bytes(
                [val & 0xFF, (val >> 8) & 0xFF, (val >> 16) & 0xFF, (val >> 24) & 0xFF]
            )
        else:
            raise ValueError(f"Message too large: {length}")

    async def _read_rustdesk_length(self) -> int:
        """Read length using RustDesk's custom framing format.

        Returns:
            Decoded message length
        """
        first_byte = (await self._reader.readexactly(1))[0]
        header_len = (first_byte & 0x03) + 1

        header_val = first_byte
        if header_len > 1:
            rest = await self._reader.readexactly(header_len - 1)
            for i, b in enumerate(rest):
                header_val |= b << (8 * (i + 1))

        length = header_val >> 2
        return length

    async def _send_message(self, message: message_pb2.Message) -> None:
        """Send a protobuf message to the peer.

        RustDesk uses custom length-prefix framing (same as rendezvous server).

        Args:
            message: Protobuf Message object
        """
        if not self._writer:
            raise ConnectionError("Not connected to peer")

        # Serialize message
        message_data = message.SerializeToString()

        # Prepend RustDesk custom length prefix
        length_bytes = self._encode_rustdesk_length(len(message_data))
        self._writer.write(length_bytes + message_data)
        await self._writer.drain()
        logger.debug(
            f"Sent message: {len(length_bytes)} byte prefix + {len(message_data)} bytes"
        )

    async def _recv_message(self) -> message_pb2.Message:
        """Receive a protobuf message from the peer.

        Returns:
            Protobuf Message object
        """
        if not self._reader:
            raise ConnectionError("Not connected to peer")

        # Read RustDesk custom length prefix
        length = await self._read_rustdesk_length()
        logger.debug(f"Reading message of {length} bytes")

        # Read message data
        message_data = await self._reader.readexactly(length)

        # Parse message
        msg = message_pb2.Message()
        msg.ParseFromString(message_data)
        return msg

    async def _message_handler(self) -> None:
        """Handle incoming messages from the peer."""
        try:
            while True:
                msg = await self._recv_message()

                # DIAGNOSTIC: Log all incoming message types
                logger.debug(
                    f"Received message fields: {[f.name for f, _ in msg.ListFields()]}"
                )

                # Handle different message types
                if msg.HasField("login_response"):
                    await self._handle_login_response(msg.login_response)
                elif msg.HasField("video_frame"):
                    await self._handle_video_frame(msg.video_frame)
                elif msg.HasField("cursor_position"):
                    await self._handle_cursor_position(msg.cursor_position)
                elif msg.HasField("hash"):
                    # Store the salt and challenge from the Hash message
                    # Hash message has salt and challenge as STRING fields (proto3)
                    # The authentication flow is:
                    # 1. Server sends Hash message with salt and challenge
                    # 2. Client sends LoginRequest with SHA256(SHA256(password+salt)+challenge)
                    # 3. Server validates and sends LoginResponse
                    self._hash_salt = msg.hash.salt
                    self._hash_challenge = msg.hash.challenge
                    self._hash_received = True
                    logger.info(
                        f"Hash message received - salt: '{self._hash_salt}', challenge: '{self._hash_challenge}'"
                    )
                    # Signal that Hash message is received
                    self._auth_event.set()
                elif msg.HasField("signed_id"):
                    # SignedId is part of the secure connection handshake
                    # We need to respond with a PublicKey message to continue
                    # For non-secure mode, we send an empty PublicKey
                    logger.info(
                        "Received SignedId message - sending PublicKey response"
                    )
                    await self._handle_signed_id(msg.signed_id)
                else:
                    logger.debug(f"Received unhandled message type")

        except asyncio.CancelledError:
            logger.info("Message handler cancelled")
        except Exception as e:
            logger.error(f"Message handler error: {e}")

    async def _handle_login_response(self, response: message_pb2.LoginResponse) -> None:
        """Handle login response from peer.

        Args:
            response: LoginResponse message
        """
        if response.HasField("error"):
            error_msg = response.error
            logger.error(f"Login error: {error_msg}")
            # Store the error and signal the auth event so _authenticate can handle it
            self._login_error = error_msg
            self._auth_event.set()
            return

        if response.HasField("peer_info"):
            peer_info = response.peer_info
            self._peer_info = peer_info
            self._login_error = None
            logger.info(f"Connected to: {peer_info.hostname} ({peer_info.platform})")

            # Log display information
            if peer_info.displays:
                for i, display in enumerate(peer_info.displays):
                    logger.info(
                        f"  Display {i}: {display.width}x{display.height} at ({display.x}, {display.y})"
                    )

            if self._connection_info:
                self._connection_info.authenticated = True
                self._connection_info.platform = peer_info.platform
                self._connection_info.version = peer_info.version
                # Signal that authentication is complete
                self._auth_event.set()

    async def _handle_video_frame(self, frame: message_pb2.VideoFrame) -> None:
        """Handle incoming video frame.

        Args:
            frame: VideoFrame message
        """
        # Determine frame type
        frame_type = frame.WhichOneof("union")
        logger.debug(
            f"Received video frame type: {frame_type}, display: {frame.display}"
        )

        # Store the frame for later retrieval
        self._video_frames.append(frame)

        # Keep only last 10 frames to avoid memory issues
        if len(self._video_frames) > 10:
            self._video_frames.pop(0)

        # Signal that a frame is available
        self._frame_event.set()

    async def _handle_cursor_position(self, cursor: message_pb2.CursorPosition) -> None:
        """Handle cursor position update.

        Args:
            cursor: CursorPosition message
        """
        logger.debug(f"Cursor position: ({cursor.x}, {cursor.y})")

    async def _handle_signed_id(self, signed_id: message_pb2.SignedId) -> None:
        """Handle SignedId message from peer.

        This is part of the secure connection handshake. For non-secure mode,
        we respond with an empty PublicKey message.

        Args:
            signed_id: SignedId message containing peer's signed public key
        """
        logger.debug(f"SignedId id length: {len(signed_id.id)} bytes")

        # For non-secure connection, send an empty PublicKey response
        # This tells the peer we don't want encryption
        public_key = message_pb2.PublicKey()
        # Leave all fields empty for non-secure mode

        msg = message_pb2.Message()
        msg.public_key.CopyFrom(public_key)

        await self._send_message(msg)
        logger.info("Sent empty PublicKey response (non-secure mode)")

    async def _send_mouse_event(self, event: MouseEvent) -> None:
        """Send mouse event to peer.

        Args:
            event: MouseEvent to send
        """
        # Convert to protobuf
        mouse_event = message_pb2.MouseEvent()
        mouse_event.mask = event.mask
        mouse_event.x = event.x
        mouse_event.y = event.y

        # Add modifiers if present
        for modifier in event.modifiers:
            mouse_event.modifiers.append(modifier.value)

        # Wrap in Message
        msg = message_pb2.Message()
        msg.mouse_event.CopyFrom(mouse_event)

        await self._send_message(msg)

    async def _send_key_event(self, event: KeyEvent) -> None:
        """Send keyboard event to peer.

        Args:
            event: KeyEvent to send
        """
        # Convert to protobuf
        key_event = message_pb2.KeyEvent()
        key_event.down = event.down
        key_event.press = event.press

        if event.chr > 0:
            key_event.chr = event.chr

        if event.control_key is not None:
            key_event.control_key = event.control_key.value

        # Add modifiers if present
        for modifier in event.modifiers:
            key_event.modifiers.append(modifier.value)

        # Set keyboard mode
        key_event.mode = event.mode.value

        # Wrap in Message
        msg = message_pb2.Message()
        msg.key_event.CopyFrom(key_event)

        await self._send_message(msg)

    async def capture_screen(
        self, timeout: float = 10.0
    ) -> Optional[message_pb2.VideoFrame]:
        """Wait for and capture a screen frame from the peer.

        After authentication, the peer should automatically start sending
        video frames. This method waits for a frame to arrive.

        Args:
            timeout: Maximum time to wait for a frame (seconds)

        Returns:
            VideoFrame if successful, None otherwise
        """
        logger.info(f"Waiting for video frame (timeout: {timeout}s)...")

        # Clear the event and wait for a new frame
        self._frame_event.clear()

        try:
            await asyncio.wait_for(self._frame_event.wait(), timeout=timeout)

            if self._video_frames:
                frame = self._video_frames[-1]  # Get the most recent frame
                logger.info(f"Captured video frame: type={frame.WhichOneof('union')}")
                return frame
            else:
                logger.warning("Frame event triggered but no frames available")
                return None

        except asyncio.TimeoutError:
            logger.warning(f"No video frame received within {timeout} seconds")
            return None

    def get_raw_frame_data(self, frame: message_pb2.VideoFrame) -> Optional[bytes]:
        """Extract raw encoded data from a video frame.

        Args:
            frame: VideoFrame message

        Returns:
            Raw encoded frame data (VP9, H264, etc.) or None
        """
        frame_type = frame.WhichOneof("union")

        if frame_type == "vp9s" and frame.vp9s.frames:
            # VP9 encoded frames
            return frame.vp9s.frames[0].data
        elif frame_type == "h264s" and frame.h264s.frames:
            # H264 encoded frames
            return frame.h264s.frames[0].data
        elif frame_type == "h265s" and frame.h265s.frames:
            # H265 encoded frames
            return frame.h265s.frames[0].data
        elif frame_type == "vp8s" and frame.vp8s.frames:
            # VP8 encoded frames
            return frame.vp8s.frames[0].data
        elif frame_type == "av1s" and frame.av1s.frames:
            # AV1 encoded frames
            return frame.av1s.frames[0].data
        else:
            logger.warning(f"Unknown or empty frame type: {frame_type}")
            return None

    def is_keyframe(self, frame: message_pb2.VideoFrame) -> bool:
        """Check if a video frame is a keyframe.

        Args:
            frame: VideoFrame message

        Returns:
            True if the frame is a keyframe, False otherwise
        """
        frame_type = frame.WhichOneof("union")

        if frame_type == "vp9s" and frame.vp9s.frames:
            return frame.vp9s.frames[0].key
        elif frame_type == "h264s" and frame.h264s.frames:
            return frame.h264s.frames[0].key
        elif frame_type == "h265s" and frame.h265s.frames:
            return frame.h265s.frames[0].key
        elif frame_type == "vp8s" and frame.vp8s.frames:
            return frame.vp8s.frames[0].key
        elif frame_type == "av1s" and frame.av1s.frames:
            return frame.av1s.frames[0].key
        else:
            return False

    async def capture_keyframe(
        self, timeout: float = 10.0
    ) -> Optional[message_pb2.VideoFrame]:
        """Wait for and capture a keyframe from the peer.

        Keyframes are complete frames that can be decoded without reference frames.

        Args:
            timeout: Maximum time to wait for a keyframe (seconds)

        Returns:
            VideoFrame if a keyframe is received, None otherwise
        """
        logger.info(f"Waiting for keyframe (timeout: {timeout}s)...")

        # Check if we already have a keyframe
        for frame in self._video_frames:
            if self.is_keyframe(frame):
                logger.info("Found existing keyframe in buffer")
                return frame

        # Wait for new frames until we get a keyframe
        start_time = asyncio.get_event_loop().time()
        while (asyncio.get_event_loop().time() - start_time) < timeout:
            self._frame_event.clear()
            try:
                await asyncio.wait_for(self._frame_event.wait(), timeout=1.0)
            except asyncio.TimeoutError:
                continue

            # Check if any of the recent frames is a keyframe
            if self._video_frames:
                frame = self._video_frames[-1]
                if self.is_keyframe(frame):
                    frame_type = frame.WhichOneof("union")
                    logger.info(f"Captured keyframe: type={frame_type}")
                    return frame

        logger.warning(f"No keyframe received within {timeout} seconds")
        return None

    @property
    def mouse(self) -> MouseController:
        """Get the mouse controller.

        Returns:
            MouseController instance

        Raises:
            ConnectionError: If not connected
        """
        if not self._mouse:
            raise ConnectionError("Not connected to peer")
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
            raise ConnectionError("Not connected to peer")
        return self._keyboard

    @property
    def is_connected(self) -> bool:
        """Check if connected to peer.

        Returns:
            True if connected, False otherwise
        """
        return self._writer is not None and not self._writer.is_closing()

    @property
    def is_authenticated(self) -> bool:
        """Check if authenticated with peer.

        Returns:
            True if authenticated, False otherwise
        """
        return self._connection_info is not None and self._connection_info.authenticated

    async def close(self) -> None:
        """Close connection to the peer."""
        # Cancel keepalive task
        if self._keepalive_task:
            self._keepalive_task.cancel()
            try:
                await self._keepalive_task
            except asyncio.CancelledError:
                pass
            self._keepalive_task = None

        # Cancel message handler
        if self._message_handler_task:
            self._message_handler_task.cancel()
            try:
                await self._message_handler_task
            except asyncio.CancelledError:
                pass

        # Close connection
        if self._writer:
            self._writer.close()
            await self._writer.wait_closed()
            self._writer = None
            self._reader = None

        self._connection_info = None
        logger.info("Connection closed")

    async def _keepalive_loop(self) -> None:
        """Send periodic heartbeat messages to prevent connection timeout.

        RustDesk uses TestDelay messages as heartbeats to keep the connection alive.
        This is especially important for relay connections which may timeout quickly.
        """
        import time

        logger.info(f"Starting keepalive loop (interval: {self._keepalive_interval}s)")

        while True:
            try:
                await asyncio.sleep(self._keepalive_interval)

                # Send TestDelay message (RustDesk's heartbeat)
                test_delay = message_pb2.TestDelay()
                test_delay.time = int(
                    time.time() * 1000
                )  # Current time in milliseconds
                test_delay.from_client = True
                test_delay.last_delay = 0

                msg = message_pb2.Message()
                msg.test_delay.CopyFrom(test_delay)

                await self._send_message(msg)
                logger.debug("Keepalive heartbeat sent")

            except asyncio.CancelledError:
                logger.debug("Keepalive loop cancelled")
                break
            except Exception as e:
                logger.warning(f"Keepalive failed: {e}")
                # Connection may be lost, don't crash the loop
                break

    async def __aenter__(self):
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
