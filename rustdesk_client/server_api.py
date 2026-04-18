"""RustDesk Server REST API client.

Provides methods for interacting with RustDesk server HTTP API endpoints
including user authentication, address book management, and device management.
"""

import aiohttp
import asyncio
from dataclasses import dataclass, field
from typing import Optional, Any
import json

from rustdesk_client.protocol import ConnType


@dataclass
class ServerConfig:
    """RustDesk server configuration.

    Attributes:
        host: Server hostname or IP address
        api_port: API server port (default: 21114)
        id_server_port: ID server port (default: 21116)
        relay_server_port: Relay server port (default: 21117)
    """

    host: str
    api_port: int = 21114
    id_server_port: int = 21116
    relay_server_port: int = 21117

    @property
    def api_url(self) -> str:
        """Get the base API URL."""
        return f"http://{self.host}:{self.api_port}"

    @property
    def ws_url(self) -> str:
        """Get the WebSocket URL for ID server."""
        return f"ws://{self.host}:{self.id_server_port}"


@dataclass
class UserInfo:
    """User information from server.

    Attributes:
        name: Username
        email: User email
        note: User notes
        status: User status (0=normal, 1=admin, -1=disabled)
        is_admin: Whether user is an admin
    """

    name: str
    email: str
    note: str
    status: int
    is_admin: bool


@dataclass
class LoginResult:
    """Result of login attempt.

    Attributes:
        success: Whether login was successful
        access_token: Access token if successful
        user: User information if successful
        error: Error message if failed
        requires_2fa: Whether 2FA is required
    """

    success: bool
    access_token: Optional[str] = None
    user: Optional[UserInfo] = None
    error: Optional[str] = None
    requires_2fa: bool = False


@dataclass
class AddressBookPeer:
    """Peer information in address book.

    Attributes:
        id: Peer ID
        alias: Peer alias name
        hash: Peer hash (for authentication)
        password: Connection password
        note: Notes about the peer
        tags: List of tags
    """

    id: str
    alias: str = ""
    hash: str = ""
    password: str = ""
    note: str = ""
    tags: list[str] = field(default_factory=list)


class RustDeskServerClient:
    """Client for RustDesk server HTTP API.

    This class provides methods for:
    - User authentication (login, logout)
    - Address book management
    - Device group management
    - Peer management
    - Audit logging

    Example:
        >>> async with RustDeskServerClient("my-server.com") as client:
        ...     result = await client.login("username", "password")
        ...     if result.success:
        ...         print(f"Logged in as {result.user.name}")
        ...     peers = await client.get_address_book_peers()
        ...     for peer in peers:
        ...         print(f"Peer: {peer.alias or peer.id}")
    """

    def __init__(
        self,
        server: str | ServerConfig,
        api_port: int = 21114,
    ):
        """Initialize server client.

        Args:
            server: Server hostname, IP, or ServerConfig object
            api_port: API server port (default: 21114)
        """
        if isinstance(server, ServerConfig):
            self.config = server
        else:
            self.config = ServerConfig(host=server, api_port=api_port)

        self._session: Optional[aiohttp.ClientSession] = None
        self._access_token: Optional[str] = None
        self._user_info: Optional[UserInfo] = None

    async def __aenter__(self) -> "RustDeskServerClient":
        self._session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        if self._session:
            await self._session.close()

    @property
    def is_authenticated(self) -> bool:
        """Check if currently authenticated."""
        return self._access_token is not None

    @property
    def current_user(self) -> Optional[UserInfo]:
        """Get current user information."""
        return self._user_info

    def _get_headers(self) -> dict[str, str]:
        """Get headers for API requests.

        Returns:
            Dictionary with authorization header if authenticated
        """
        headers = {"Content-Type": "application/json"}
        if self._access_token:
            headers["Authorization"] = f"Bearer {self._access_token}"
        return headers

    async def _request(
        self,
        method: str,
        endpoint: str,
        data: Optional[dict] = None,
        params: Optional[dict] = None,
    ) -> dict[str, Any]:
        """Make an API request.

        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint path
            data: Request body data
            params: Query parameters

        Returns:
            Response data as dictionary

        Raises:
            ConnectionError: If request fails
        """
        if not self._session:
            raise ConnectionError("Not connected to server")

        url = f"{self.config.api_url}{endpoint}"

        try:
            async with self._session.request(
                method,
                url,
                headers=self._get_headers(),
                json=data,
                params=params,
            ) as response:
                if response.status == 401:
                    error_data = await response.json()
                    raise ConnectionError(
                        f"Authentication failed: {error_data.get('error', 'Unknown error')}"
                    )

                if response.status >= 400:
                    error_text = await response.text()
                    raise ConnectionError(
                        f"Request failed ({response.status}): {error_text}"
                    )

                return await response.json()

        except aiohttp.ClientError as e:
            raise ConnectionError(f"Request failed: {e}")

    async def login(
        self,
        username: str,
        password: str,
        device_id: Optional[str] = None,
        uuid: Optional[str] = None,
    ) -> LoginResult:
        """Login to the RustDesk server.

        Args:
            username: Username
            password: Password
            device_id: Optional device ID
            uuid: Optional device UUID

        Returns:
            LoginResult with success status and user info

        Example:
            >>> result = await client.login("admin", "password")
            >>> if result.success:
            ...     print(f"Logged in as {result.user.name}")
        """
        request_data = {
            "username": username,
            "password": password,
        }

        if device_id:
            request_data["id"] = device_id
        if uuid:
            request_data["uuid"] = uuid

        try:
            response = await self._request("POST", "/api/login", data=request_data)

            access_token = response.get("access_token")
            if not access_token:
                return LoginResult(
                    success=False,
                    error=response.get("error", "Login failed"),
                    requires_2fa=response.get("type") in ["email_check", "tfa_check"],
                )

            self._access_token = access_token

            user_data = response.get("user", {})
            if user_data:
                self._user_info = UserInfo(
                    name=user_data.get("name", ""),
                    email=user_data.get("email", ""),
                    note=user_data.get("note", ""),
                    status=user_data.get("status", 0),
                    is_admin=user_data.get("is_admin", False),
                )

            return LoginResult(
                success=True,
                access_token=access_token,
                user=self._user_info,
            )

        except ConnectionError as e:
            return LoginResult(success=False, error=str(e))

    async def logout(self) -> bool:
        """Logout from the RustDesk server.

        Returns:
            True if logout successful

        Example:
            >>> success = await client.logout()
        """
        try:
            await self._request("POST", "/api/logout")
            self._access_token = None
            self._user_info = None
            return True
        except ConnectionError:
            return False

    async def get_current_user(self) -> Optional[UserInfo]:
        """Get current user information.

        Returns:
            UserInfo if authenticated, None otherwise

        Example:
            >>> user = await client.get_current_user()
            >>> if user:
            ...     print(f"User: {user.name}, Admin: {user.is_admin}")
        """
        if not self.is_authenticated:
            return None

        try:
            response = await self._request("POST", "/api/currentUser")
            user_data = response.get("user", {})
            if user_data:
                self._user_info = UserInfo(
                    name=user_data.get("name", ""),
                    email=user_data.get("email", ""),
                    note=user_data.get("note", ""),
                    status=user_data.get("status", 0),
                    is_admin=user_data.get("is_admin", False),
                )
            return self._user_info
        except ConnectionError:
            return None

    async def get_address_book(
        self,
        guid: Optional[str] = None,
    ) -> list[AddressBookPeer]:
        """Get peers from address book.

        Args:
            guid: Address book GUID (optional, uses personal if not provided)

        Returns:
            List of AddressBookPeer objects

        Example:
            >>> peers = await client.get_address_book()
            >>> for peer in peers:
            ...     print(f"Peer: {peer.alias or peer.id}")
        """
        if guid:
            endpoint = f"/api/ab/peers"
            params = {"guid": guid}
        else:
            endpoint = "/api/ab"
            params = {}

        response = await self._request("POST", endpoint, params=params)

        peers = []
        for peer_data in response.get("peers", []):
            peer = AddressBookPeer(
                id=peer_data.get("id", ""),
                alias=peer_data.get("alias", ""),
                hash=peer_data.get("hash", ""),
                password=peer_data.get("password", ""),
                note=peer_data.get("note", ""),
                tags=peer_data.get("tags", []),
            )
            peers.append(peer)

        return peers

    async def add_peer_to_address_book(
        self,
        peer_id: str,
        alias: str = "",
        password: str = "",
        note: str = "",
        tags: Optional[list[str]] = None,
        guid: Optional[str] = None,
    ) -> bool:
        """Add a peer to the address book.

        Args:
            peer_id: Peer ID to add
            alias: Peer alias name
            password: Connection password
            note: Notes about the peer
            tags: Tags for the peer
            guid: Address book GUID (optional)

        Returns:
            True if successful

        Example:
            >>> success = await client.add_peer_to_address_book(
            ...     "123456789",
            ...     alias="My PC",
            ...     password="secret"
            ... )
        """
        if tags is None:
            tags = []

        endpoint = f"/api/ab/peer/add/{guid}" if guid else "/api/ab/peer/add"

        data = {
            "id": peer_id,
            "alias": alias,
            "password": password,
            "note": note,
            "tags": tags,
        }

        try:
            await self._request("POST", endpoint, data=data)
            return True
        except ConnectionError:
            return False

    async def update_peer_in_address_book(
        self,
        peer_id: str,
        alias: Optional[str] = None,
        password: Optional[str] = None,
        note: Optional[str] = None,
        tags: Optional[list[str]] = None,
        guid: Optional[str] = None,
    ) -> bool:
        """Update a peer in the address book.

        Args:
            peer_id: Peer ID to update
            alias: New alias name
            password: New connection password
            note: New notes
            tags: New tags
            guid: Address book GUID (optional)

        Returns:
            True if successful

        Example:
            >>> success = await client.update_peer_in_address_book(
            ...     "123456789",
            ...     alias="Updated PC Name"
            ... )
        """
        data: dict[str, Any] = {"id": peer_id}
        if alias is not None:
            data["alias"] = alias
        if password is not None:
            data["password"] = password
        if note is not None:
            data["note"] = note
        if tags is not None:
            data["tags"] = tags

        endpoint = f"/api/ab/peer/update/{guid}" if guid else "/api/ab/peer/update"

        try:
            await self._request("PUT", endpoint, data=data)
            return True
        except ConnectionError:
            return False

    async def remove_peer_from_address_book(
        self,
        peer_id: str,
        guid: Optional[str] = None,
    ) -> bool:
        """Remove a peer from the address book.

        Args:
            peer_id: Peer ID to remove
            guid: Address book GUID (optional)

        Returns:
            True if successful

        Example:
            >>> success = await client.remove_peer_from_address_book("123456789")
        """
        endpoint = f"/api/ab/peer/{guid}" if guid else "/api/ab/peer"

        data = {"id": peer_id}

        try:
            await self._request("DELETE", endpoint, data=data)
            return True
        except ConnectionError:
            return False

    async def get_device_groups(
        self,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        """Get accessible device groups.

        Args:
            page: Page number (default: 1)
            page_size: Items per page (default: 20)

        Returns:
            Dictionary with device groups and pagination info

        Example:
            >>> groups = await client.get_device_groups()
            >>> for group in groups.get("groups", []):
            ...     print(f"Group: {group.get('name')}")
        """
        params = {
            "current": page,
            "pageSize": page_size,
        }

        return await self._request("GET", "/api/device-group/accessible", params=params)

    async def get_peers(
        self,
        page: int = 1,
        page_size: int = 20,
        status: Optional[int] = None,
    ) -> dict[str, Any]:
        """Get accessible peers.

        Args:
            page: Page number (default: 1)
            page_size: Items per page (default: 20)
            status: Filter by status (1=active)

        Returns:
            Dictionary with peers and pagination info

        Example:
            >>> peers = await client.get_peers()
            >>> for peer in peers.get("peers", []):
            ...     print(f"Peer: {peer.get('id')}")
        """
        params = {
            "current": page,
            "pageSize": page_size,
        }

        if status is not None:
            params["status"] = status

        return await self._request("GET", "/api/peers", params=params)

    async def get_users(
        self,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        """Get accessible users.

        Args:
            page: Page number (default: 1)
            page_size: Items per page (default: 20)

        Returns:
            Dictionary with users and pagination info

        Example:
            >>> users = await client.get_users()
            >>> for user in users.get("users", []):
            ...     print(f"User: {user.get('name')}")
        """
        params = {
            "current": page,
            "pageSize": page_size,
        }

        return await self._request("GET", "/api/users", params=params)

    async def register_device_via_cli(
        self,
        device_id: str,
        device_uuid: str,
        address_book_name: Optional[str] = None,
        address_book_alias: Optional[str] = None,
        address_book_password: Optional[str] = None,
        device_group_name: Optional[str] = None,
    ) -> bool:
        """Register a device via CLI.

        Args:
            device_id: Device ID
            device_uuid: Device UUID
            address_book_name: Address book name to add device to
            address_book_alias: Alias for the device in address book
            address_book_password: Password for the device in address book
            device_group_name: Device group name to add device to

        Returns:
            True if successful

        Example:
            >>> success = await client.register_device_via_cli(
            ...     "123456789",
            ...     "uuid-here",
            ...     address_book_name="My Devices",
            ... )
        """
        data = {
            "id": device_id,
            "uuid": device_uuid,
        }

        if address_book_name:
            data["address_book_name"] = address_book_name
        if address_book_alias:
            data["address_book_alias"] = address_book_alias
        if address_book_password:
            data["address_book_password"] = address_book_password
        if device_group_name:
            data["device_group_name"] = device_group_name

        try:
            await self._request("POST", "/api/devices/cli", data=data)
            return True
        except ConnectionError:
            return False

    async def send_heartbeat(
        self,
        device_id: str,
        device_uuid: str,
        version: int = 1,
        connections: Optional[list[str]] = None,
    ) -> bool:
        """Send a heartbeat to the server.

        Args:
            device_id: Device ID
            device_uuid: Device UUID
            version: Client version number
            connections: List of active connection IDs

        Returns:
            True if successful

        Example:
            >>> success = await client.send_heartbeat("123456789", "uuid-here")
        """
        if connections is None:
            connections = []

        data = {
            "id": device_id,
            "uuid": device_uuid,
            "ver": version,
            "conns": connections,
        }

        try:
            await self._request("POST", "/api/heartbeat", data=data)
            return True
        except ConnectionError:
            return False

    async def upload_audit_log(
        self,
        audit_type: str,
        device_id: str,
        device_uuid: str,
        info: dict[str, Any],
        note: str = "",
    ) -> bool:
        """Upload an audit log entry.

        Args:
            audit_type: Type of audit event (connection, disconnection, etc.)
            device_id: Device ID
            device_uuid: Device UUID
            info: Audit information as dictionary
            note: Additional notes

        Returns:
            True if successful

        Example:
            >>> success = await client.upload_audit_log(
            ...     "connection",
            ...     "123456789",
            ...     "uuid-here",
            ...     {"peer_id": "987654321", "duration": 3600},
            ... )
        """
        data = {
            "id": device_id,
            "uuid": device_uuid,
            "typ": audit_type,
            "info": json.dumps(info),
            "note": note,
        }

        try:
            await self._request("POST", f"/api/audit/{audit_type}", data=data)
            return True
        except ConnectionError:
            return False
