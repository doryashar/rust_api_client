"""RustDesk Rendezvous Server Client for peer ID resolution and NAT traversal.

This module implements the client-side of the RustDesk rendezvous protocol,
which is used to:
1. Resolve peer IDs to network addresses
2. Coordinate NAT traversal (hole punching)
3. Provide relay server fallback for symmetric NATs
4. Register client with rendezvous server

Based on RustDesk protocol: https://github.com/rustdesk/rustdesk/
"""

import asyncio
import logging
import socket
import struct
import os
import uuid
from typing import Optional, Tuple, Any
from dataclasses import dataclass

import nacl.public
import nacl.secret
import nacl.utils
import websockets
import websockets.client

from rustdesk_client import rendezvous_pb2
from rustdesk_client.credentials import CredentialsManager, ClientCredentials

# Configure logging
logger = logging.getLogger(__name__)

# Default rendezvous server port
DEFAULT_RENDEZVOUS_PORT = 21116
# Default relay server port
RELAY_PORT = 21117


@dataclass
class PeerAddress:
    """Resolved peer address information."""

    host: str
    port: int
    relay_server: Optional[str] = None
    use_relay: bool = False
    is_local: bool = False  # True if peer is on local network


class UDPRendezvousProtocol(asyncio.DatagramProtocol):
    """UDP protocol for rendezvous server communication."""

    def __init__(self):
        self.transport: Optional[asyncio.DatagramTransport] = None
        self.responses: asyncio.Queue = asyncio.Queue()
        self.remote_addr: Optional[Tuple[str, int]] = None

    def connection_made(self, transport):
        self.transport = transport
        logger.debug("UDP protocol connection made")

    def datagram_received(self, data: bytes, addr: Tuple[str, int]):
        """Handle received UDP datagram."""
        self.remote_addr = addr
        # DIAGNOSTIC: Enhanced logging
        logger.info(f"UDP datagram received from {addr}: {len(data)} bytes")
        logger.debug(f"Datagram hex: {data.hex()}")
        logger.debug(f"Expected server: {self.transport._server_addr if hasattr(self.transport, '_server_addr') else 'unknown'}")
        self.responses.put_nowait(data)

    def error_received(self, exc):
        """Handle protocol errors."""
        logger.error(f"UDP protocol error: {exc}")

    def connection_lost(self, exc):
        """Handle connection loss."""
        if exc:
            logger.error(f"UDP connection lost: {exc}")
        else:
            logger.debug("UDP connection closed")


class RendezvousClient:
    """Client for communicating with RustDesk rendezvous server.

    The rendezvous server is used to:
    - Register this client
    - Look up peers by ID
    - Coordinate NAT traversal
    - Provide relay server addresses
    """

    def __init__(
        self,
        server_host: str,
        server_port: int = DEFAULT_RENDEZVOUS_PORT,
        use_tcp: bool = False,
        licence_key: str = "",
        token: str = "",
        credentials_manager: Optional[CredentialsManager] = None,
        auto_register: bool = True,
        use_websocket: bool = False,
    ):
        """Initialize rendezvous client.

        Args:
            server_host: Rendezvous server hostname or IP
            server_port: Rendezvous server port (default: 21116)
            use_tcp: Use TCP instead of UDP (default: False, UDP is standard)
            licence_key: Licence key for encryption (empty = public server, no encryption)
            token: Access token for secure TCP (empty = no encryption)
            credentials_manager: Optional credentials manager for registration
            auto_register: Automatically register with server on connect (default: True)
            use_websocket: Use WebSocket instead of raw TCP (required for public servers)
        """
        self.server_host = server_host
        self.server_port = server_port
        self.use_tcp = use_tcp
        self.licence_key = licence_key
        self.token = token
        self.auto_register = auto_register
        self.use_websocket = use_websocket
        self._socket: Optional[socket.socket] = None
        self._reader: Optional[asyncio.StreamReader] = None
        self._writer: Optional[asyncio.StreamWriter] = None
        self._transport: Optional[asyncio.DatagramTransport] = None
        self._protocol: Optional[asyncio.DatagramProtocol] = None
        self._websocket: Optional[websockets.client.WebSocketClientProtocol] = None

        # Encryption state (only used for TCP with licence_key)
        self._symmetric_key: Optional[bytes] = None
        self._send_sequence: int = 0
        self._recv_sequence: int = 0

        # Credentials and registration state
        self._credentials_manager = credentials_manager or CredentialsManager()
        self._credentials: Optional[ClientCredentials] = None
        self._key_confirmed: bool = False
        self._registered: bool = False

    async def connect(self) -> None:
        """Connect to the rendezvous server.

        UDP mode (default): No KeyExchange needed, direct communication
        TCP mode: KeyExchange ONLY if both licence_key AND token are provided
                 (Public servers use plain TCP without encryption)

        After connection, performs registration if auto_register is True.
        """
        connection_type = "WebSocket" if self.use_websocket else ("TCP" if self.use_tcp else "UDP")
        logger.info(f"Connecting to rendezvous server {self.server_host}:{self.server_port} ({connection_type})")

        try:
            if self.use_websocket:
                # WebSocket connection
                uri = f"ws://{self.server_host}:{self.server_port}"
                logger.info(f"Connecting to WebSocket: {uri}")
                self._websocket = await websockets.connect(uri, close_timeout=1)
                logger.info("WebSocket connection established")

                # KeyExchange for WebSocket
                await self._perform_key_exchange()

                # Perform registration if enabled
                if self.auto_register:
                    await self._register_with_server()

            elif self.use_tcp:
                # Raw TCP connection
                self._reader, self._writer = await asyncio.open_connection(
                    self.server_host,
                    self.server_port
                )
                logger.info("TCP connection established")

                # KeyExchange is ONLY performed if BOTH licence_key AND token are not empty
                # This matches the official RustDesk client behavior (client.rs:424-428)
                # For public servers (empty key/token), no KeyExchange is done
                if self.licence_key and self.token:
                    # Private server with both licence key AND access token - perform KeyExchange
                    await self._perform_key_exchange()
                else:
                    logger.info("No KeyExchange (key=%s, token=%s) - using plain TCP" %
                              (bool(self.licence_key), bool(self.token)))

                # Perform registration if enabled and using TCP
                if self.auto_register:
                    await self._register_with_server()
            else:
                # UDP connection (standard for rendezvous)
                loop = asyncio.get_event_loop()
                self._protocol = UDPRendezvousProtocol()

                # Resolve hostname to IP address
                import socket as socket_module
                try:
                    resolved_host = socket_module.gethostbyname(self.server_host)
                    logger.debug(f"Resolved {self.server_host} to {resolved_host}")
                except Exception as e:
                    logger.warning(f"Failed to resolve {self.server_host}: {e}, using as-is")
                    resolved_host = self.server_host

                # Create unconnected UDP socket so we can receive from any address
                self._transport, _ = await loop.create_datagram_endpoint(
                    lambda: self._protocol,
                    local_addr=('0.0.0.0', 0)  # Bind to any local address and random port
                )
                # Store server address for sending (using resolved IP)
                self._server_addr = (resolved_host, self.server_port)
                logger.info(f"UDP connection established (target: {self._server_addr})")

                # Perform registration if enabled
                if self.auto_register:
                    await self._register_with_server()

        except Exception as e:
            raise ConnectionError(f"Failed to connect to rendezvous server: {e}")

    async def _perform_key_exchange(self) -> None:
        """Perform KeyExchange handshake to establish encrypted connection.

        Protocol flow:
        1. Server sends KeyExchange with its public key
        2. Client generates symmetric key and sends KeyExchange with:
           - Client's public key
           - Encrypted symmetric key
        3. Both parties enable encryption for future messages
        """
        logger.info("Performing KeyExchange handshake...")

        # Phase 1: Receive server's KeyExchange
        server_msg_data = await self._recv_message_raw()
        server_msg = rendezvous_pb2.RendezvousMessage()
        server_msg.ParseFromString(server_msg_data)

        if not server_msg.HasField('key_exchange'):
            raise ConnectionError("Expected KeyExchange from server")

        if len(server_msg.key_exchange.keys) == 0:
            raise ConnectionError("Server KeyExchange has no keys")

        server_public_key_bytes = server_msg.key_exchange.keys[0]
        logger.debug(f"Received server public key ({len(server_public_key_bytes)} bytes)")

        # Phase 2: Generate client keypair and symmetric key
        client_private_key = nacl.public.PrivateKey.generate()
        client_public_key = client_private_key.public_key
        symmetric_key = os.urandom(32)  # Generate 32-byte random symmetric key

        logger.debug(f"Generated client keypair and symmetric key")

        # Phase 3: Encrypt symmetric key with server's public key
        try:
            server_public_key = nacl.public.PublicKey(server_public_key_bytes)
            box = nacl.public.Box(client_private_key, server_public_key)

            # Use zero nonce (as per RustDesk protocol, though not ideal)
            nonce = bytes(24)
            encrypted_symmetric_key = box.encrypt(symmetric_key, nonce).ciphertext

            logger.debug(f"Encrypted symmetric key ({len(encrypted_symmetric_key)} bytes)")
        except Exception as e:
            raise ConnectionError(f"Failed to encrypt symmetric key: {e}")

        # Phase 4: Send client's KeyExchange response
        response_msg = rendezvous_pb2.RendezvousMessage()
        response_msg.key_exchange.keys.append(bytes(client_public_key))
        response_msg.key_exchange.keys.append(encrypted_symmetric_key)

        await self._send_message_raw(response_msg.SerializeToString())

        logger.debug("Sent client KeyExchange response")

        # Phase 5: Enable encryption for all future messages
        self._symmetric_key = symmetric_key
        self._send_sequence = 0
        self._recv_sequence = 0

        logger.info("✓ KeyExchange completed, encryption enabled")

    async def close(self) -> None:
        """Close connection to rendezvous server."""
        if self.use_websocket and self._websocket:
            await self._websocket.close()
            self._websocket = None
        elif self.use_tcp and self._writer:
            self._writer.close()
            await self._writer.wait_closed()
            self._writer = None
            self._reader = None
        elif not self.use_tcp and not self.use_websocket and self._transport:
            self._transport.close()
            self._transport = None
            self._protocol = None
        logger.info("Closed rendezvous server connection")

    def _decode_addr_mangle(self, data: bytes) -> tuple:
        """Decode RustDesk's mangled socket address format.

        RustDesk mangles IP addresses to avoid router/firewall detection.
        For IPv4 (len <= 16): XOR with timestamp
        For IPv6 (len == 18): Raw IP bytes + 2-byte port

        Args:
            data: Mangled address bytes

        Returns:
            Tuple of (host: str, port: int)
        """
        if len(data) > 16:
            # IPv6 format: 16 bytes IP + 2 bytes port
            if len(data) != 18:
                logger.warning(f"Invalid IPv6 address length: {len(data)}")
                return ("0.0.0.0", 0)
            port = int.from_bytes(data[16:18], 'little')
            ip_bytes = data[:16]
            # Format as IPv6 address
            parts = []
            for i in range(0, 16, 2):
                parts.append(f"{ip_bytes[i]:02x}{ip_bytes[i+1]:02x}")
            host = ":".join(parts)
            return (host, port)
        else:
            # IPv4 format: mangled with timestamp
            # Pad to 16 bytes
            padded = bytearray(16)
            padded[:len(data)] = data

            # Decode as little-endian u128
            number = int.from_bytes(padded, 'little')

            # Extract timestamp (bits 17-48)
            tm = (number >> 17) & 0xFFFFFFFF

            # Extract IP (bits 49+, XOR with timestamp)
            ip_raw = ((number >> 49) - tm) & 0xFFFFFFFF
            ip_bytes = ip_raw.to_bytes(4, 'little')

            # Extract port (bits 0-23, minus low 16 bits of timestamp)
            port = (number & 0xFFFFFF) - (tm & 0xFFFF)
            port = port & 0xFFFF  # Ensure valid port range

            # Format as IPv4 address
            host = f"{ip_bytes[0]}.{ip_bytes[1]}.{ip_bytes[2]}.{ip_bytes[3]}"

            logger.debug(f"Decoded address: {host}:{port} (from {len(data)} bytes)")
            return (host, int(port))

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
            # 1-byte header: length << 2, low bits = 0b00
            return bytes([(length << 2) & 0xFF])
        elif length <= 0x3FFF:
            # 2-byte header: length << 2 | 0x01, little-endian
            val = (length << 2) | 0x01
            return bytes([val & 0xFF, (val >> 8) & 0xFF])
        elif length <= 0x3FFFFF:
            # 3-byte header: length << 2 | 0x02, little-endian
            val = (length << 2) | 0x02
            return bytes([val & 0xFF, (val >> 8) & 0xFF, (val >> 16) & 0xFF])
        elif length <= 0x3FFFFFFF:
            # 4-byte header: length << 2 | 0x03, little-endian
            val = (length << 2) | 0x03
            return bytes([val & 0xFF, (val >> 8) & 0xFF, (val >> 16) & 0xFF, (val >> 24) & 0xFF])
        else:
            raise ValueError(f"Message too large: {length}")

    async def _read_rustdesk_length(self) -> int:
        """Read length using RustDesk's custom framing format.

        RustDesk uses a variable-length header where:
        - Low 2 bits of first byte indicate header size (0-3 = 1-4 bytes)
        - Length is the header value right-shifted by 2

        Returns:
            Decoded message length
        """
        # Read first byte to determine header length
        first_byte = (await self._reader.readexactly(1))[0]
        header_len = (first_byte & 0x03) + 1

        # Build the full header value
        header_val = first_byte
        if header_len > 1:
            rest = await self._reader.readexactly(header_len - 1)
            for i, b in enumerate(rest):
                header_val |= b << (8 * (i + 1))

        # Length is header value right-shifted by 2
        length = header_val >> 2
        return length

    async def _send_message_raw(self, message: bytes) -> None:
        """Send raw bytes to the rendezvous server (unencrypted).

        RustDesk protocol format:
        - TCP: Custom length prefix (1-4 bytes) + message data
        - WebSocket: raw message data (WebSocket handles framing)
        - UDP: raw datagram (no length prefix)

        Args:
            message: Raw message bytes
        """
        if self.use_websocket:
            # WebSocket mode: send raw bytes (WebSocket handles framing)
            if not self._websocket:
                raise ConnectionError("Not connected to rendezvous server")
            await self._websocket.send(message)
        elif self._writer:
            # TCP mode: prepend RustDesk custom length prefix
            length_bytes = self._encode_rustdesk_length(len(message))
            self._writer.write(length_bytes + message)
            await self._writer.drain()
            logger.debug(f"Sent TCP message: {len(length_bytes)} byte length prefix + {len(message)} bytes")
        else:
            raise ConnectionError("Not connected to rendezvous server")

    async def _recv_message_raw(self) -> bytes:
        """Receive raw bytes from the rendezvous server (unencrypted).

        Returns:
            Raw message bytes
        """
        if self.use_websocket:
            # WebSocket mode: receive raw bytes
            if not self._websocket:
                raise ConnectionError("Not connected to rendezvous server")
            data = await self._websocket.recv()
            if isinstance(data, str):
                data = data.encode('utf-8')
            return data
        elif self._reader:
            # TCP mode: read RustDesk custom length prefix then message
            length = await self._read_rustdesk_length()
            logger.debug(f"TCP message length: {length} bytes")
            message_data = await self._reader.readexactly(length)
            return message_data
        else:
            raise ConnectionError("Not connected to rendezvous server")

    async def _send_message(self, message: bytes, retry: bool = False) -> None:
        """Send a protobuf message to the rendezvous server.

        UDP: Sends raw datagram
        TCP/WebSocket: Sends with optional encryption

        Args:
            message: Serialized protobuf message
            retry: If True and using UDP, send 3 times with delays (for unreliable operations like PunchHoleRequest)
        """
        if self.use_websocket or self.use_tcp:
            # TCP/WebSocket mode: use encryption if enabled
            if self._symmetric_key:
                # Encrypt message with symmetric key
                box = nacl.secret.SecretBox(self._symmetric_key)

                # Use sequence number as nonce (converted to 24 bytes)
                nonce = self._send_sequence.to_bytes(24, 'little')
                encrypted_message = box.encrypt(message, nonce).ciphertext

                self._send_sequence += 1

                logger.debug(f"Sending encrypted message (seq={self._send_sequence-1}, len={len(encrypted_message)})")
                await self._send_message_raw(encrypted_message)
            else:
                # Send unencrypted
                await self._send_message_raw(message)
        else:
            # UDP mode: send raw datagram (no length prefix)
            if not self._transport or not self._protocol:
                raise ConnectionError("Not connected to rendezvous server")

            # DIAGNOSTIC: Log before sending
            logger.debug(f"About to send UDP message ({len(message)} bytes) to {self._server_addr}")
            logger.debug(f"Message hex: {message.hex()}")

            import random
            try:
                if retry:
                    # Send 3 times with random delays to handle packet loss (like official client)
                    # Only used for PunchHoleRequest
                    for i in range(3):
                        self._transport.sendto(message, self._server_addr)
                        logger.debug(f"Successfully sent UDP message to {self._server_addr} (attempt {i+1}/3)")
                        if i < 2:  # Don't delay after last send
                            delay = random.uniform(0.01, 0.03)  # 10-30ms
                            await asyncio.sleep(delay)
                else:
                    # Send once (for registration and other reliable operations)
                    self._transport.sendto(message, self._server_addr)
                    logger.debug(f"Successfully sent UDP message to {self._server_addr}")
            except Exception as e:
                logger.error(f"Failed to send UDP message: {e}")
                raise

    async def _recv_message(self, timeout: float = 5.0) -> bytes:
        """Receive a protobuf message from the rendezvous server.

        UDP: Receives raw datagram
        TCP/WebSocket: Receives with optional decryption

        Args:
            timeout: Timeout in seconds

        Returns:
            Serialized protobuf message
        """
        if self.use_websocket or self.use_tcp:
            # TCP/WebSocket mode: use decryption if enabled
            if self.use_websocket:
                # WebSocket: receive with timeout
                message_data = await asyncio.wait_for(self._recv_message_raw(), timeout=timeout)
            else:
                message_data = await self._recv_message_raw()

            if self._symmetric_key:
                # Decrypt message with symmetric key
                box = nacl.secret.SecretBox(self._symmetric_key)

                # Use sequence number as nonce (converted to 24 bytes)
                nonce = self._recv_sequence.to_bytes(24, 'little')

                try:
                    decrypted_message = box.decrypt(message_data, nonce)
                    self._recv_sequence += 1

                    logger.debug(f"Received encrypted message (seq={self._recv_sequence-1}, len={len(decrypted_message)})")
                    return decrypted_message
                except Exception as e:
                    raise ConnectionError(f"Failed to decrypt message: {e}")
            else:
                # Return unencrypted
                return message_data
        else:
            # UDP mode: receive raw datagram
            if not self._protocol:
                raise ConnectionError("Not connected to rendezvous server")

            # DIAGNOSTIC: Log waiting for response
            logger.debug(f"Waiting for UDP response from {self._server_addr} (timeout={timeout}s)")
            
            try:
                message_data = await asyncio.wait_for(
                    self._protocol.responses.get(),
                    timeout=timeout
                )
                # DIAGNOSTIC: Log received message
                logger.debug(f"Received UDP message ({len(message_data)} bytes)")
                logger.debug(f"Message hex: {message_data.hex()}")
                return message_data
            except asyncio.TimeoutError:
                logger.error(f"Timeout waiting for UDP response from {self._server_addr}")
                logger.error(f"Queue size: {self._protocol.responses.qsize()}")
                raise TimeoutError(f"No response received within {timeout} seconds")

    async def check_peer_online(self, peer_id: str) -> bool:
        """Check if a peer is online.

        IMPORTANT: OnlineRequest must be sent via TCP to the NAT test port (main port - 1).
        This is port 21115 when the main port is 21116.

        The server does not accept OnlineRequest over UDP or over the main TCP port.
        See: https://github.com/rustdesk/rustdesk-server/blob/master/src/rendezvous_server.rs
        (handle_listener2 function)

        Args:
            peer_id: Target peer ID

        Returns:
            True if peer is online, False otherwise
        """
        logger.info(f"Checking if peer {peer_id} is online")

        if self.use_tcp:
            # Already connected via TCP - send over existing connection
            # Create online request
            request = rendezvous_pb2.OnlineRequest()
            request.id = peer_id

            # Wrap in RendezvousMessage
            msg = rendezvous_pb2.RendezvousMessage()
            msg.online_request.CopyFrom(request)

            # Send request
            await self._send_message(msg.SerializeToString())

            # Receive response
            response_data = await self._recv_message()
            response_msg = rendezvous_pb2.RendezvousMessage()
            response_msg.ParseFromString(response_data)

            if response_msg.HasField('online_response'):
                # Check if peer is in the online states
                # The response contains a bytes field with state information
                online = len(response_msg.online_response.states) > 0
                logger.info(f"Peer {peer_id} online status: {online}")
                return online

            return False
        else:
            # UDP mode - need to create a separate TCP connection to NAT test port
            return await self._check_peer_online_via_nat_port(peer_id)

    async def _check_peer_online_via_nat_port(self, peer_id: str) -> bool:
        """Check if peer is online by connecting directly to NAT test port.

        The NAT test port (main port - 1, typically 21115) accepts OnlineRequest
        messages without requiring KeyExchange or encryption.

        Args:
            peer_id: Target peer ID

        Returns:
            True if peer is online, False otherwise
        """
        nat_port = self.server_port - 1
        logger.info(f"Checking peer online status via NAT test port {nat_port}")

        try:
            # Open direct TCP connection to NAT test port
            reader, writer = await asyncio.open_connection(
                self.server_host,
                nat_port
            )

            try:
                # Create online request
                request = rendezvous_pb2.OnlineRequest()
                request.id = peer_id

                # Wrap in RendezvousMessage
                msg = rendezvous_pb2.RendezvousMessage()
                msg.online_request.CopyFrom(request)

                # Send with length prefix (4 bytes big-endian)
                msg_bytes = msg.SerializeToString()
                length = struct.pack('>I', len(msg_bytes))
                writer.write(length + msg_bytes)
                await writer.drain()

                logger.debug(f"Sent OnlineRequest ({len(msg_bytes)} bytes)")

                # Receive response (with length prefix)
                try:
                    length_data = await asyncio.wait_for(
                        reader.readexactly(4),
                        timeout=5.0
                    )
                    length = struct.unpack('>I', length_data)[0]
                    response_data = await asyncio.wait_for(
                        reader.readexactly(length),
                        timeout=5.0
                    )

                    logger.debug(f"Received response ({len(response_data)} bytes)")

                    # Parse response
                    response_msg = rendezvous_pb2.RendezvousMessage()
                    response_msg.ParseFromString(response_data)

                    if response_msg.HasField('online_response'):
                        states = response_msg.online_response.states
                        # Check if peer is online (bit set in states)
                        online = len(states) > 0 and states[0] & 0x01
                        logger.info(f"Peer {peer_id} online status: {online}")
                        return online

                except asyncio.TimeoutError:
                    logger.warning(f"Timeout waiting for OnlineResponse")
                    return False

            finally:
                writer.close()
                await writer.wait_closed()

        except Exception as e:
            logger.error(f"Error checking peer online status: {e}")
            return False

        return False

    async def punch_hole(self, peer_id: str, nat_type: int = 1) -> PeerAddress:
        """Initiate NAT hole punching to reach a peer.

        Args:
            peer_id: Target peer ID
            nat_type: NAT type (1=FullCone, 2=Restricted, 3=PortRestricted, 4=Symmetric)

        Returns:
            PeerAddress with connection information

        Raises:
            ConnectionError: If peer cannot be reached
        """
        logger.info(f"Requesting hole punch for peer {peer_id}")

        # Create punch hole request with all required fields
        request = rendezvous_pb2.PunchHoleRequest()
        request.id = peer_id
        request.nat_type = nat_type
        request.licence_key = self.licence_key  # API key from config
        request.conn_type = 0  # DEFAULT_CONN
        request.token = self.token  # access_token (often empty)
        request.version = "1.0.0"  # Client version string
        request.udp_port = 0  # 0 means not using UDP punch
        request.force_relay = False  # Don't force relay

        # DIAGNOSTIC: Log the request details
        logger.debug(f"PunchHoleRequest details:")
        logger.debug(f"  id: {request.id}")
        logger.debug(f"  nat_type: {request.nat_type}")
        logger.debug(f"  licence_key: {request.licence_key!r}")
        logger.debug(f"  conn_type: {request.conn_type}")
        logger.debug(f"  token: {request.token!r}")
        logger.debug(f"  version: {request.version}")
        logger.debug(f"  udp_port: {request.udp_port}")
        logger.debug(f"  force_relay: {request.force_relay}")

        # Wrap in RendezvousMessage
        msg = rendezvous_pb2.RendezvousMessage()
        msg.punch_hole_request.CopyFrom(request)

        # DIAGNOSTIC: Log serialized message size
        serialized = msg.SerializeToString()
        logger.debug(f"Serialized PunchHoleRequest: {len(serialized)} bytes")
        logger.debug(f"Hex dump: {serialized.hex()}")

        # Clear any stale responses from the queue
        if self._protocol:
            while not self._protocol.responses.empty():
                try:
                    stale_msg = self._protocol.responses.get_nowait()
                    logger.debug(f"Cleared stale response from queue: {stale_msg.hex()}")
                except:
                    break

        # Send request with retry (3x for UDP reliability)
        await self._send_message(serialized, retry=True)
        logger.debug("PunchHoleRequest sent, waiting for response...")

        # Receive response (with retry loop to filter out stale messages)
        max_attempts = 5
        for attempt in range(max_attempts):
            response_data = await self._recv_message(timeout=5.0 if attempt == 0 else 1.0)
            response_msg = rendezvous_pb2.RendezvousMessage()
            response_msg.ParseFromString(response_data)

            # DIAGNOSTIC: Log which field is present
            logger.debug(f"Response attempt {attempt+1}: {response_msg.ListFields()}")

            if response_msg.HasField('punch_hole_response'):
                break
            else:
                logger.debug(f"Received unexpected message type, waiting for punch_hole_response...")

        if not response_msg.HasField('punch_hole_response'):
            raise ConnectionError(f"Did not receive punch_hole_response after {max_attempts} attempts")

        if response_msg.HasField('punch_hole_response'):
            response = response_msg.punch_hole_response

            # Check for failure field (scalar int32, not a message field)
            if hasattr(response, 'failure') and response.failure != 0:
                failure_code = response.failure
                failure_names = {
                    1: "ID_NOT_EXIST",
                    2: "OFFLINE",
                    3: "LICENSE_MISMATCH",
                    4: "LICENSE_OVERUSE"
                }
                failure_name = failure_names.get(failure_code, f"UNKNOWN({failure_code})")
                logger.error(f"PunchHole failed: {failure_name} (code={failure_code})")
                raise ConnectionError(f"Peer {peer_id} is not reachable: {failure_name}")

            # Check if we got a socket address (bytes field in proto3, use len() not HasField)
            if response.socket_addr and len(response.socket_addr) > 0:
                # Decode the mangled socket address using RustDesk's AddrMangle format
                host, port = self._decode_addr_mangle(response.socket_addr)
                logger.info(f"Peer {peer_id} address: {host}:{port}")

                # Check if relay server is needed
                relay_server = None
                use_relay = False
                is_local = getattr(response, 'is_local', False)

                if response.relay_server:
                    relay_server = response.relay_server
                    logger.info(f"Relay server provided: {relay_server}")

                if is_local:
                    logger.info(f"Peer is on local network (is_local=True)")

                # If pk field is present, might need relay
                if hasattr(response, 'pk') and response.pk:
                    use_relay = True

                return PeerAddress(
                    host=host,
                    port=port,
                    relay_server=relay_server,
                    use_relay=use_relay,
                    is_local=is_local
                )

            # Check for other_failure (string field in proto3)
            if response.other_failure:
                raise ConnectionError(f"Failed to reach peer: {response.other_failure}")

        raise ConnectionError(f"No valid response for punch hole request")

    async def request_relay(
        self,
        peer_id: str,
        relay_server: str,
        conn_type: int = 0
    ) -> Tuple[asyncio.StreamReader, asyncio.StreamWriter]:
        """Request a relay connection to a peer through the relay server.

        This implements the RustDesk relay protocol:
        1. Send RequestRelay to rendezvous server (to notify the peer)
        2. Wait for RelayResponse from rendezvous server
        3. Connect directly to relay server on RELAY_PORT
        4. Send RequestRelay to relay server
        5. Return the relay connection stream

        Args:
            peer_id: Target peer ID
            relay_server: Relay server hostname from PunchHoleResponse
            conn_type: Connection type (0=DEFAULT_CONN, 1=FILE_TRANSFER, etc.)

        Returns:
            Tuple of (reader, writer) for the relay connection

        Raises:
            ConnectionError: If relay connection fails
        """
        logger.info(f"Requesting relay connection to peer {peer_id} via {relay_server}")

        # Generate a unique UUID for this connection
        connection_uuid = str(uuid.uuid4())
        logger.debug(f"Relay connection UUID: {connection_uuid}")

        # Phase 1: Send RequestRelay to the rendezvous server
        # This tells the server to forward the relay request to the peer
        request = rendezvous_pb2.RequestRelay()
        request.id = peer_id
        request.uuid = connection_uuid
        request.relay_server = relay_server
        request.secure = False  # No encryption for public servers
        request.licence_key = self.licence_key  # API key for private server authentication
        request.token = self.token  # Access token (often empty)
        request.conn_type = conn_type

        msg = rendezvous_pb2.RendezvousMessage()
        msg.request_relay.CopyFrom(request)

        await self._send_message(msg.SerializeToString())
        logger.debug("RequestRelay sent to rendezvous server")

        # Phase 2: Wait for RelayResponse from rendezvous server
        # Loop to skip KeyExchange messages
        for attempt in range(3):
            try:
                response_data = await self._recv_message(timeout=10.0)
                response_msg = rendezvous_pb2.RendezvousMessage()
                response_msg.ParseFromString(response_data)

                logger.debug(f"Relay response attempt {attempt+1}: {response_msg.ListFields()}")

                # Skip KeyExchange messages
                if response_msg.HasField('key_exchange'):
                    logger.debug("Skipping KeyExchange message")
                    continue

                if response_msg.HasField('relay_response'):
                    relay_response = response_msg.relay_response

                    # Check for refusal
                    if relay_response.refuse_reason:
                        raise ConnectionError(f"Relay refused: {relay_response.refuse_reason}")

                    logger.info("RelayResponse received from rendezvous server")
                    break
            except asyncio.TimeoutError:
                logger.warning(f"Timeout waiting for RelayResponse (attempt {attempt+1})")
                continue
        else:
            raise ConnectionError("Failed to get RelayResponse from rendezvous server")

        # Phase 3: Connect directly to the relay server
        # Extract host from relay_server (may include port)
        relay_host = relay_server.split(':')[0] if ':' in relay_server else relay_server
        relay_port = RELAY_PORT

        logger.info(f"Connecting to relay server {relay_host}:{relay_port}")

        try:
            relay_reader, relay_writer = await asyncio.open_connection(
                relay_host,
                relay_port
            )
            logger.info("Connected to relay server")
        except Exception as e:
            raise ConnectionError(f"Failed to connect to relay server: {e}")

        # Phase 4: Send RequestRelay to the relay server
        relay_request = rendezvous_pb2.RequestRelay()
        relay_request.id = peer_id
        relay_request.uuid = connection_uuid
        relay_request.licence_key = self.licence_key  # For server authentication
        relay_request.conn_type = conn_type

        relay_msg = rendezvous_pb2.RendezvousMessage()
        relay_msg.request_relay.CopyFrom(relay_request)

        # Send with RustDesk framing
        relay_msg_bytes = relay_msg.SerializeToString()
        length_bytes = self._encode_rustdesk_length(len(relay_msg_bytes))
        relay_writer.write(length_bytes + relay_msg_bytes)
        await relay_writer.drain()

        logger.info("RequestRelay sent to relay server")
        logger.info(f"Relay connection established for peer {peer_id}")

        # Return the relay connection - ready for peer communication
        return relay_reader, relay_writer

    async def _register_with_server(self) -> None:
        """Register this client with the rendezvous server.

        This implements the registration flow:
        1. Get or load client credentials
        2. Send RegisterPeer message
        3. If server requests public key (request_pk == True), send RegisterPk message
        4. Handle responses and update registration state

        Raises:
            ConnectionError: If registration fails
        """
        logger.info("Starting registration with rendezvous server")

        # Get or create client credentials
        self._credentials = self._credentials_manager.get_or_create_credentials()
        logger.info(f"Client ID: {self._credentials.id}, Serial: {self._credentials.serial}")

        # Check if we need to register public key directly (key not confirmed)
        if not self._key_confirmed:
            await self._register_pk()
            return

        # Send RegisterPeer message
        await self._register_peer()

    async def _register_peer(self) -> None:
        """Send RegisterPeer message to rendezvous server.

        This tells the server "I am here" with our client ID.
        The server may respond requesting our public key for future connections.

        Raises:
            ConnectionError: If registration fails
        """
        logger.info("Sending RegisterPeer message")

        # Create RegisterPeer message
        request = rendezvous_pb2.RegisterPeer()
        request.id = self._credentials.id
        request.serial = self._credentials.serial

        # Wrap in RendezvousMessage
        msg = rendezvous_pb2.RendezvousMessage()
        msg.register_peer.CopyFrom(request)

        # Send request
        await self._send_message(msg.SerializeToString())

        # Receive response
        response_data = await self._recv_message(timeout=10.0)
        response_msg = rendezvous_pb2.RendezvousMessage()
        response_msg.ParseFromString(response_data)

        if response_msg.HasField('register_peer_response'):
            response = response_msg.register_peer_response
            logger.info(f"RegisterPeerResponse received: request_pk={response.request_pk}")

            # If server requests public key, send RegisterPk
            if response.request_pk:
                logger.info("Server requested public key, sending RegisterPk...")
                await self._register_pk()
            else:
                self._registered = True
                logger.info("✓ Registration complete (no public key requested)")
        else:
            raise ConnectionError(f"Unexpected response to RegisterPeer: {response_msg}")

    async def _register_pk(self) -> None:
        """Send RegisterPk message to rendezvous server.

        This registers our public key with the server, allowing other peers
        to verify our identity when connecting.

        This is called when:
        1. Server requests it via request_pk == True in RegisterPeerResponse
        2. Our key is not yet confirmed

        Raises:
            ConnectionError: If registration fails
        """
        logger.info("Sending RegisterPk message")

        # Create RegisterPk message
        request = rendezvous_pb2.RegisterPk()
        request.id = self._credentials.id
        request.uuid = self._credentials.uuid
        request.pk = self._credentials.public_key
        request.no_register_device = False  # We want to register this device

        # Wrap in RendezvousMessage
        msg = rendezvous_pb2.RendezvousMessage()
        msg.register_pk.CopyFrom(request)

        # Send request
        await self._send_message(msg.SerializeToString())

        # Receive response
        try:
            response_data = await self._recv_message(timeout=10.0)
            response_msg = rendezvous_pb2.RendezvousMessage()
            response_msg.ParseFromString(response_data)

            if response_msg.HasField('register_pk_response'):
                response = response_msg.register_pk_response

                # Check result
                result = response.result
                result_name = rendezvous_pb2.RegisterPkResponse.Result.Name(result)

                logger.info(f"RegisterPkResponse: result={result_name}")

                if result == rendezvous_pb2.RegisterPkResponse.OK:
                    self._key_confirmed = True
                    self._registered = True
                    logger.info("✓ Public key registration successful")

                    if response.keep_alive > 0:
                        logger.info(f"  keep_alive: {response.keep_alive}ms")

                elif result == rendezvous_pb2.RegisterPkResponse.UUID_MISMATCH:
                    logger.warning("UUID_MISMATCH - generating new ID and retrying...")
                    self._credentials = self._credentials_manager.update_id()
                    # Retry registration with new ID
                    await self._register_pk()

                elif result == rendezvous_pb2.RegisterPkResponse.ID_EXISTS:
                    # ID already exists, generate a new one
                    logger.warning("ID_EXISTS - generating new ID and retrying...")
                    self._credentials = self._credentials_manager.update_id()
                    await self._register_pk()

                elif result == rendezvous_pb2.RegisterPkResponse.TOO_FREQUENT:
                    raise ConnectionError("Registration too frequent, please wait")

                elif result == rendezvous_pb2.RegisterPkResponse.INVALID_ID_FORMAT:
                    raise ConnectionError(f"Invalid ID format: {self._credentials.id}")

                elif result == rendezvous_pb2.RegisterPkResponse.NOT_SUPPORT:
                    raise ConnectionError("Registration not supported by this server")

                elif result == rendezvous_pb2.RegisterPkResponse.SERVER_ERROR:
                    raise ConnectionError("Server error during registration")

                else:
                    raise ConnectionError(f"Unknown registration result: {result_name}")

            else:
                raise ConnectionError(f"Unexpected response to RegisterPk: {response_msg}")

        except asyncio.TimeoutError:
            raise ConnectionError("Timeout waiting for RegisterPkResponse")

    async def __aenter__(self):
        """Async context manager entry."""
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
