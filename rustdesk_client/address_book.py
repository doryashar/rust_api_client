"""RustDesk address book for managing connections.

This module provides an address book for storing and managing RustDesk connections
with friendly names, phone numbers, and other metadata.
"""

import json
import logging
import typing as t
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class AddressBookEntry:
    """Address book entry for a RustDesk connection.

    Attributes:
        name: Friendly name for the connection
        connection_type: Type of connection ('ip' or 'id')
        address: IP address or RustDesk ID
        port: Port number (for IP connections, default: 21114)
        password: Password for the connection (optional)
        phone_number: Phone number associated with this connection (optional)
        email: Email address (optional)
        notes: Additional notes about this connection (optional)
        tags: List of tags for categorization (optional)
        created_at: Timestamp when entry was created
        updated_at: Timestamp when entry was last updated
    """

    name: str
    connection_type: str  # 'ip' or 'id'
    address: str
    port: int = 21114
    password: t.Optional[str] = None
    phone_number: t.Optional[str] = None
    email: t.Optional[str] = None
    notes: t.Optional[str] = None
    tags: t.List[str] = None
    created_at: t.Optional[str] = None
    updated_at: t.Optional[str] = None

    def __post_init__(self):
        """Initialize default values."""
        if self.tags is None:
            self.tags = []
        if self.created_at is None:
            self.created_at = datetime.utcnow().isoformat()
        if self.updated_at is None:
            self.updated_at = self.created_at

        # Validate connection type
        if self.connection_type not in ('ip', 'id'):
            raise ValueError(f"connection_type must be 'ip' or 'id', got: {self.connection_type}")

    def to_dict(self) -> dict:
        """Convert entry to dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "AddressBookEntry":
        """Create entry from dictionary.

        Args:
            data: Dictionary containing entry data

        Returns:
            AddressBookEntry instance
        """
        return cls(**data)

    def update_timestamp(self):
        """Update the updated_at timestamp."""
        self.updated_at = datetime.utcnow().isoformat()


class AddressBook:
    """Manages RustDesk address book.

    This class handles storage and retrieval of connection entries,
    providing CRUD operations for managing the address book.

    Example:
        >>> book = AddressBook()
        >>> entry = AddressBookEntry(
        ...     name="Office PC",
        ...     connection_type="ip",
        ...     address="192.168.1.100",
        ...     phone_number="+1-555-0123"
        ... )
        >>> book.add_entry(entry)
        >>> office_pc = book.get_entry("Office PC")
    """

    DEFAULT_ADDRESS_BOOK_FILE = Path.home() / ".rustdesk_address_book.json"

    def __init__(self, address_book_file: t.Optional[Path] = None):
        """Initialize address book.

        Args:
            address_book_file: Path to store address book. If None, uses default.
        """
        self.address_book_file = address_book_file or self.DEFAULT_ADDRESS_BOOK_FILE
        self._entries: t.Dict[str, AddressBookEntry] = {}
        self._load_entries()

    def _load_entries(self) -> None:
        """Load entries from file."""
        if not self.address_book_file.exists():
            logger.debug("No existing address book file found")
            return

        try:
            with open(self.address_book_file, 'r') as f:
                data = json.load(f)

            self._entries = {
                name: AddressBookEntry.from_dict(entry_data)
                for name, entry_data in data.items()
            }
            logger.info(f"Loaded {len(self._entries)} entries from address book")
        except Exception as e:
            logger.error(f"Failed to load address book: {e}")
            self._entries = {}

    def _save_entries(self) -> None:
        """Save entries to file."""
        try:
            data = {
                name: entry.to_dict()
                for name, entry in self._entries.items()
            }

            # Create parent directories if needed
            self.address_book_file.parent.mkdir(parents=True, exist_ok=True)

            with open(self.address_book_file, 'w') as f:
                json.dump(data, f, indent=2)

            logger.debug(f"Saved {len(self._entries)} entries to address book")
        except Exception as e:
            logger.error(f"Failed to save address book: {e}")

    def add_entry(self, entry: AddressBookEntry, overwrite: bool = False) -> None:
        """Add an entry to the address book.

        Args:
            entry: AddressBookEntry to add
            overwrite: If True, overwrite existing entry with same name

        Raises:
            ValueError: If entry with same name exists and overwrite=False

        Example:
            >>> book = AddressBook()
            >>> entry = AddressBookEntry(
            ...     name="Home PC",
            ...     connection_type="id",
            ...     address="123456789",
            ...     password="mypassword",
            ...     phone_number="+1-555-0100"
            ... )
            >>> book.add_entry(entry)
        """
        if entry.name in self._entries and not overwrite:
            raise ValueError(f"Entry with name '{entry.name}' already exists")

        self._entries[entry.name] = entry
        self._save_entries()
        logger.info(f"Added entry: {entry.name}")

    def get_entry(self, name: str) -> t.Optional[AddressBookEntry]:
        """Get an entry by name.

        Args:
            name: Name of the entry to retrieve

        Returns:
            AddressBookEntry if found, None otherwise

        Example:
            >>> book = AddressBook()
            >>> entry = book.get_entry("Office PC")
            >>> if entry:
            ...     print(f"Address: {entry.address}")
        """
        return self._entries.get(name)

    def update_entry(self, name: str, **kwargs) -> None:
        """Update an existing entry.

        Args:
            name: Name of the entry to update
            **kwargs: Fields to update

        Raises:
            KeyError: If entry does not exist

        Example:
            >>> book = AddressBook()
            >>> book.update_entry("Office PC", phone_number="+1-555-9999")
        """
        if name not in self._entries:
            raise KeyError(f"Entry '{name}' not found")

        entry = self._entries[name]

        # Update allowed fields
        allowed_fields = {
            'connection_type', 'address', 'port', 'password',
            'phone_number', 'email', 'notes', 'tags'
        }

        for key, value in kwargs.items():
            if key in allowed_fields:
                setattr(entry, key, value)

        entry.update_timestamp()
        self._save_entries()
        logger.info(f"Updated entry: {name}")

    def delete_entry(self, name: str) -> None:
        """Delete an entry from the address book.

        Args:
            name: Name of the entry to delete

        Raises:
            KeyError: If entry does not exist

        Example:
            >>> book = AddressBook()
            >>> book.delete_entry("Old PC")
        """
        if name not in self._entries:
            raise KeyError(f"Entry '{name}' not found")

        del self._entries[name]
        self._save_entries()
        logger.info(f"Deleted entry: {name}")

    def list_entries(
        self,
        connection_type: t.Optional[str] = None,
        tags: t.Optional[t.List[str]] = None
    ) -> t.List[AddressBookEntry]:
        """List all entries, optionally filtered.

        Args:
            connection_type: Filter by connection type ('ip' or 'id')
            tags: Filter by tags (entries must have at least one matching tag)

        Returns:
            List of AddressBookEntry objects

        Example:
            >>> book = AddressBook()
            >>> all_entries = book.list_entries()
            >>> ip_entries = book.list_entries(connection_type='ip')
            >>> work_entries = book.list_entries(tags=['work'])
        """
        entries = list(self._entries.values())

        if connection_type:
            entries = [e for e in entries if e.connection_type == connection_type]

        if tags:
            entries = [
                e for e in entries
                if any(tag in e.tags for tag in tags)
            ]

        return entries

    def search_entries(self, query: str) -> t.List[AddressBookEntry]:
        """Search entries by name, address, phone number, or email.

        Args:
            query: Search query (case-insensitive)

        Returns:
            List of matching AddressBookEntry objects

        Example:
            >>> book = AddressBook()
            >>> results = book.search_entries("office")
        """
        query_lower = query.lower()
        results = []

        for entry in self._entries.values():
            if (
                query_lower in entry.name.lower()
                or query_lower in entry.address.lower()
                or (entry.phone_number and query_lower in entry.phone_number.lower())
                or (entry.email and query_lower in entry.email.lower())
                or (entry.notes and query_lower in entry.notes.lower())
            ):
                results.append(entry)

        return results

    def clear(self) -> None:
        """Clear all entries from the address book.

        Example:
            >>> book = AddressBook()
            >>> book.clear()
        """
        self._entries.clear()
        self._save_entries()
        logger.info("Cleared all entries from address book")

    def export_to_file(self, file_path: Path) -> None:
        """Export address book to a JSON file.

        Args:
            file_path: Path to export to

        Example:
            >>> book = AddressBook()
            >>> book.export_to_file(Path("backup.json"))
        """
        data = {
            name: entry.to_dict()
            for name, entry in self._entries.items()
        }

        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2)

        logger.info(f"Exported {len(self._entries)} entries to {file_path}")

    def import_from_file(self, file_path: Path, overwrite: bool = False) -> int:
        """Import entries from a JSON file.

        Args:
            file_path: Path to import from
            overwrite: If True, overwrite existing entries with same names

        Returns:
            Number of entries imported

        Example:
            >>> book = AddressBook()
            >>> count = book.import_from_file(Path("backup.json"))
            >>> print(f"Imported {count} entries")
        """
        with open(file_path, 'r') as f:
            data = json.load(f)

        imported = 0
        for name, entry_data in data.items():
            try:
                entry = AddressBookEntry.from_dict(entry_data)
                if name in self._entries and not overwrite:
                    logger.warning(f"Skipping existing entry: {name}")
                    continue
                self._entries[name] = entry
                imported += 1
            except Exception as e:
                logger.error(f"Failed to import entry '{name}': {e}")

        if imported > 0:
            self._save_entries()

        logger.info(f"Imported {imported} entries from {file_path}")
        return imported

    def __len__(self) -> int:
        """Get the number of entries in the address book."""
        return len(self._entries)

    def __contains__(self, name: str) -> bool:
        """Check if an entry exists in the address book."""
        return name in self._entries

    def __iter__(self):
        """Iterate over entry names."""
        return iter(self._entries)
