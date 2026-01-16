"""RustDesk client credentials management.

This module handles the generation and management of client credentials
needed for registration with RustDesk rendezvous servers:

- ID: Unique client identifier (similar to RustDesk ID)
- UUID: Machine identifier for tracking
- Key Pair: Ed25519 key pair for encryption/signing
- Serial: Configuration serial number
"""

import os
import logging
import typing as t
from dataclasses import dataclass, field
from pathlib import Path

import nacl.signing
import nacl.encoding

logger = logging.getLogger(__name__)


@dataclass
class ClientCredentials:
    """RustDesk client credentials.

    Attributes:
        id: Client ID (generated from public key)
        uuid: Machine UUID identifier
        private_key: Ed25519 private key (32 bytes)
        public_key: Ed25519 public key (32 bytes)
        serial: Configuration serial number
    """

    id: str
    uuid: bytes
    private_key: bytes
    public_key: bytes
    serial: int = 0

    @property
    def public_key_hex(self) -> str:
        """Get public key as hex string."""
        return self.public_key.hex()

    @property
    def uuid_hex(self) -> str:
        """Get UUID as hex string."""
        return self.uuid.hex()


class CredentialsManager:
    """Manages RustDesk client credentials.

    This class handles generation, loading, and saving of client credentials.
    Credentials are stored locally to persist across sessions.
    """

    DEFAULT_CREDENTIALS_FILE = Path.home() / ".rustdesk_client_credentials.json"

    def __init__(self, credentials_file: t.Optional[Path] = None):
        """Initialize credentials manager.

        Args:
            credentials_file: Path to store credentials. If None, uses default.
        """
        self.credentials_file = credentials_file or self.DEFAULT_CREDENTIALS_FILE
        self._credentials: t.Optional[ClientCredentials] = None

    def get_or_create_credentials(self) -> ClientCredentials:
        """Get existing credentials or create new ones.

        Returns:
            ClientCredentials instance

        Example:
            >>> manager = CredentialsManager()
            >>> creds = manager.get_or_create_credentials()
            >>> print(f"Client ID: {creds.id}")
        """
        if self._credentials is not None:
            return self._credentials

        # Try to load existing credentials
        loaded = self._load_credentials()
        if loaded is not None:
            self._credentials = loaded
            logger.info(f"Loaded existing credentials (ID: {loaded.id})")
            return loaded

        # Generate new credentials
        generated = self._generate_credentials()
        self._credentials = generated
        self._save_credentials(generated)
        logger.info(f"Generated new credentials (ID: {generated.id})")
        return generated

    def _generate_credentials(self) -> ClientCredentials:
        """Generate new client credentials.

        Returns:
            New ClientCredentials instance
        """
        # Generate Ed25519 key pair
        signing_key = nacl.signing.SigningKey.generate()
        private_key = signing_key.encode()
        public_key = signing_key.verify_key.encode()

        # Generate ID from public key
        # RustDesk uses a specific format: base10 encoding of part of the public key
        # We'll use a simpler approach: base10 of last 8 bytes modulo 10 digits
        import base64

        # Take last 8 bytes of public key and encode as base10 number
        last_bytes = public_key[-8:]
        id_num = int.from_bytes(last_bytes, byteorder='big') % 1_000_000_000
        client_id = str(id_num).zfill(9)

        # Generate UUID (machine identifier)
        # For simplicity, we use a hash of the public key
        import hashlib
        uuid_bytes = hashlib.sha256(public_key).digest()[:16]

        return ClientCredentials(
            id=client_id,
            uuid=uuid_bytes,
            private_key=private_key,
            public_key=public_key,
            serial=0,
        )

    def _load_credentials(self) -> t.Optional[ClientCredentials]:
        """Load credentials from file.

        Returns:
            ClientCredentials if file exists and is valid, None otherwise
        """
        if not self.credentials_file.exists():
            return None

        try:
            import json

            with open(self.credentials_file, 'r') as f:
                data = json.load(f)

            return ClientCredentials(
                id=data['id'],
                uuid=bytes.fromhex(data['uuid']),
                private_key=bytes.fromhex(data['private_key']),
                public_key=bytes.fromhex(data['public_key']),
                serial=data.get('serial', 0),
            )
        except Exception as e:
            logger.warning(f"Failed to load credentials: {e}")
            return None

    def _save_credentials(self, credentials: ClientCredentials) -> None:
        """Save credentials to file.

        Args:
            credentials: ClientCredentials to save
        """
        try:
            import json

            data = {
                'id': credentials.id,
                'uuid': credentials.uuid_hex,
                'private_key': credentials.private_key.hex(),
                'public_key': credentials.public_key_hex,
                'serial': credentials.serial,
            }

            # Create parent directories if needed
            self.credentials_file.parent.mkdir(parents=True, exist_ok=True)

            with open(self.credentials_file, 'w') as f:
                json.dump(data, f, indent=2)

            logger.debug(f"Saved credentials to {self.credentials_file}")
        except Exception as e:
            logger.error(f"Failed to save credentials: {e}")

    def clear_credentials(self) -> None:
        """Clear stored credentials.

        This deletes the credentials file and resets the in-memory credentials.
        """
        try:
            if self.credentials_file.exists():
                self.credentials_file.unlink()
            self._credentials = None
            logger.info("Cleared stored credentials")
        except Exception as e:
            logger.error(f"Failed to clear credentials: {e}")

    def update_id(self) -> ClientCredentials:
        """Generate a new ID (keeping the same key pair).

        This is useful when the server reports UUID_MISMATCH.

        Returns:
            Updated ClientCredentials with new ID
        """
        current = self.get_or_create_credentials()

        # Generate new ID from same public key with different offset
        import base64
        import hashlib

        # Use different hash method to get new ID
        last_bytes = hashlib.md5(current.public_key + b'update').digest()[-8:]
        id_num = int.from_bytes(last_bytes, byteorder='big') % 1_000_000_000
        new_id = str(id_num).zfill(9)

        updated = ClientCredentials(
            id=new_id,
            uuid=current.uuid,
            private_key=current.private_key,
            public_key=current.public_key,
            serial=current.serial + 1,
        )

        self._credentials = updated
        self._save_credentials(updated)
        logger.info(f"Updated ID to {new_id}")
        return updated
