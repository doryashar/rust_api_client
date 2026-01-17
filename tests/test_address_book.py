"""Unit tests for address book module."""

import json
import pytest
import tempfile
from pathlib import Path
from datetime import datetime

from rustdesk_client.address_book import AddressBook, AddressBookEntry


class TestAddressBookEntry:
    """Tests for AddressBookEntry class."""

    def test_create_ip_entry(self):
        """Test creating an IP-based entry."""
        entry = AddressBookEntry(
            name="Test PC",
            connection_type="ip",
            address="192.168.1.100",
            port=21114,
            password="test123"
        )

        assert entry.name == "Test PC"
        assert entry.connection_type == "ip"
        assert entry.address == "192.168.1.100"
        assert entry.port == 21114
        assert entry.password == "test123"
        assert entry.tags == []
        assert entry.created_at is not None
        assert entry.updated_at is not None

    def test_create_id_entry(self):
        """Test creating an ID-based entry."""
        entry = AddressBookEntry(
            name="Remote Server",
            connection_type="id",
            address="123456789",
            phone_number="+1-555-0123"
        )

        assert entry.name == "Remote Server"
        assert entry.connection_type == "id"
        assert entry.address == "123456789"
        assert entry.phone_number == "+1-555-0123"

    def test_invalid_connection_type(self):
        """Test that invalid connection type raises ValueError."""
        with pytest.raises(ValueError, match="connection_type must be"):
            AddressBookEntry(
                name="Test",
                connection_type="invalid",
                address="test"
            )

    def test_to_dict(self):
        """Test converting entry to dictionary."""
        entry = AddressBookEntry(
            name="Test",
            connection_type="ip",
            address="192.168.1.1",
            tags=["work", "server"]
        )

        data = entry.to_dict()
        assert data["name"] == "Test"
        assert data["connection_type"] == "ip"
        assert data["address"] == "192.168.1.1"
        assert data["tags"] == ["work", "server"]

    def test_from_dict(self):
        """Test creating entry from dictionary."""
        data = {
            "name": "Test",
            "connection_type": "id",
            "address": "987654321",
            "port": 21114,
            "password": "pass",
            "phone_number": "+1-555-9999",
            "email": "test@example.com",
            "notes": "Test notes",
            "tags": ["personal"],
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-02T00:00:00"
        }

        entry = AddressBookEntry.from_dict(data)
        assert entry.name == "Test"
        assert entry.connection_type == "id"
        assert entry.phone_number == "+1-555-9999"
        assert entry.email == "test@example.com"
        assert entry.notes == "Test notes"
        assert entry.tags == ["personal"]

    def test_update_timestamp(self):
        """Test updating the timestamp."""
        entry = AddressBookEntry(
            name="Test",
            connection_type="ip",
            address="127.0.0.1"
        )

        original_time = entry.updated_at
        import time
        time.sleep(0.01)
        entry.update_timestamp()

        assert entry.updated_at != original_time


class TestAddressBook:
    """Tests for AddressBook class."""

    @pytest.fixture
    def temp_file(self):
        """Create a temporary file for testing."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            temp_path = Path(f.name)
        yield temp_path
        if temp_path.exists():
            temp_path.unlink()

    @pytest.fixture
    def address_book(self, temp_file):
        """Create an address book with temporary file."""
        return AddressBook(address_book_file=temp_file)

    def test_init(self, address_book):
        """Test address book initialization."""
        assert address_book._entries == {}
        assert len(address_book) == 0

    def test_add_entry(self, address_book):
        """Test adding an entry."""
        entry = AddressBookEntry(
            name="Office PC",
            connection_type="ip",
            address="192.168.1.100"
        )

        address_book.add_entry(entry)
        assert len(address_book) == 1
        assert "Office PC" in address_book

    def test_add_duplicate_entry_without_overwrite(self, address_book):
        """Test adding duplicate entry raises error."""
        entry = AddressBookEntry(
            name="Test",
            connection_type="ip",
            address="192.168.1.1"
        )

        address_book.add_entry(entry)

        with pytest.raises(ValueError, match="already exists"):
            address_book.add_entry(entry)

    def test_add_duplicate_entry_with_overwrite(self, address_book):
        """Test adding duplicate entry with overwrite=True."""
        entry1 = AddressBookEntry(
            name="Test",
            connection_type="ip",
            address="192.168.1.1"
        )
        entry2 = AddressBookEntry(
            name="Test",
            connection_type="ip",
            address="192.168.1.2"
        )

        address_book.add_entry(entry1)
        address_book.add_entry(entry2, overwrite=True)

        retrieved = address_book.get_entry("Test")
        assert retrieved.address == "192.168.1.2"

    def test_get_entry(self, address_book):
        """Test getting an entry."""
        entry = AddressBookEntry(
            name="Test",
            connection_type="ip",
            address="192.168.1.1"
        )

        address_book.add_entry(entry)
        retrieved = address_book.get_entry("Test")

        assert retrieved is not None
        assert retrieved.name == "Test"
        assert retrieved.address == "192.168.1.1"

    def test_get_nonexistent_entry(self, address_book):
        """Test getting nonexistent entry returns None."""
        result = address_book.get_entry("Nonexistent")
        assert result is None

    def test_update_entry(self, address_book):
        """Test updating an entry."""
        entry = AddressBookEntry(
            name="Test",
            connection_type="ip",
            address="192.168.1.1",
            phone_number="+1-555-0001"
        )

        address_book.add_entry(entry)
        address_book.update_entry("Test", phone_number="+1-555-9999", notes="Updated")

        updated = address_book.get_entry("Test")
        assert updated.phone_number == "+1-555-9999"
        assert updated.notes == "Updated"

    def test_update_nonexistent_entry(self, address_book):
        """Test updating nonexistent entry raises error."""
        with pytest.raises(KeyError, match="not found"):
            address_book.update_entry("Nonexistent", address="test")

    def test_delete_entry(self, address_book):
        """Test deleting an entry."""
        entry = AddressBookEntry(
            name="Test",
            connection_type="ip",
            address="192.168.1.1"
        )

        address_book.add_entry(entry)
        assert len(address_book) == 1

        address_book.delete_entry("Test")
        assert len(address_book) == 0
        assert "Test" not in address_book

    def test_delete_nonexistent_entry(self, address_book):
        """Test deleting nonexistent entry raises error."""
        with pytest.raises(KeyError, match="not found"):
            address_book.delete_entry("Nonexistent")

    def test_list_entries(self, address_book):
        """Test listing all entries."""
        entry1 = AddressBookEntry(name="PC1", connection_type="ip", address="192.168.1.1")
        entry2 = AddressBookEntry(name="PC2", connection_type="id", address="123456")

        address_book.add_entry(entry1)
        address_book.add_entry(entry2)

        entries = address_book.list_entries()
        assert len(entries) == 2

    def test_list_entries_filter_by_type(self, address_book):
        """Test listing entries filtered by connection type."""
        entry1 = AddressBookEntry(name="PC1", connection_type="ip", address="192.168.1.1")
        entry2 = AddressBookEntry(name="PC2", connection_type="id", address="123456")
        entry3 = AddressBookEntry(name="PC3", connection_type="ip", address="192.168.1.2")

        address_book.add_entry(entry1)
        address_book.add_entry(entry2)
        address_book.add_entry(entry3)

        ip_entries = address_book.list_entries(connection_type="ip")
        assert len(ip_entries) == 2

        id_entries = address_book.list_entries(connection_type="id")
        assert len(id_entries) == 1

    def test_list_entries_filter_by_tags(self, address_book):
        """Test listing entries filtered by tags."""
        entry1 = AddressBookEntry(
            name="PC1", connection_type="ip", address="192.168.1.1", tags=["work"]
        )
        entry2 = AddressBookEntry(
            name="PC2", connection_type="ip", address="192.168.1.2", tags=["personal"]
        )
        entry3 = AddressBookEntry(
            name="PC3", connection_type="ip", address="192.168.1.3", tags=["work", "server"]
        )

        address_book.add_entry(entry1)
        address_book.add_entry(entry2)
        address_book.add_entry(entry3)

        work_entries = address_book.list_entries(tags=["work"])
        assert len(work_entries) == 2

        server_entries = address_book.list_entries(tags=["server"])
        assert len(server_entries) == 1

    def test_search_entries_by_name(self, address_book):
        """Test searching entries by name."""
        entry1 = AddressBookEntry(name="Office PC", connection_type="ip", address="192.168.1.1")
        entry2 = AddressBookEntry(name="Home PC", connection_type="ip", address="192.168.1.2")
        entry3 = AddressBookEntry(name="Server", connection_type="ip", address="192.168.1.3")

        address_book.add_entry(entry1)
        address_book.add_entry(entry2)
        address_book.add_entry(entry3)

        results = address_book.search_entries("PC")
        assert len(results) == 2

    def test_search_entries_by_address(self, address_book):
        """Test searching entries by address."""
        entry1 = AddressBookEntry(name="PC1", connection_type="ip", address="192.168.1.100")
        entry2 = AddressBookEntry(name="PC2", connection_type="ip", address="192.168.2.100")

        address_book.add_entry(entry1)
        address_book.add_entry(entry2)

        results = address_book.search_entries("168.1")
        assert len(results) == 1
        assert results[0].name == "PC1"

    def test_search_entries_by_phone(self, address_book):
        """Test searching entries by phone number."""
        entry = AddressBookEntry(
            name="Test",
            connection_type="ip",
            address="192.168.1.1",
            phone_number="+1-555-1234"
        )

        address_book.add_entry(entry)

        results = address_book.search_entries("555")
        assert len(results) == 1
        assert results[0].name == "Test"

    def test_search_entries_by_email(self, address_book):
        """Test searching entries by email."""
        entry = AddressBookEntry(
            name="Test",
            connection_type="ip",
            address="192.168.1.1",
            email="user@example.com"
        )

        address_book.add_entry(entry)

        results = address_book.search_entries("example")
        assert len(results) == 1

    def test_search_entries_by_notes(self, address_book):
        """Test searching entries by notes."""
        entry = AddressBookEntry(
            name="Test",
            connection_type="ip",
            address="192.168.1.1",
            notes="Important server for production"
        )

        address_book.add_entry(entry)

        results = address_book.search_entries("production")
        assert len(results) == 1

    def test_clear(self, address_book):
        """Test clearing all entries."""
        entry1 = AddressBookEntry(name="PC1", connection_type="ip", address="192.168.1.1")
        entry2 = AddressBookEntry(name="PC2", connection_type="ip", address="192.168.1.2")

        address_book.add_entry(entry1)
        address_book.add_entry(entry2)
        assert len(address_book) == 2

        address_book.clear()
        assert len(address_book) == 0

    def test_persistence(self, temp_file):
        """Test that entries persist across instances."""
        # Create first address book and add entry
        book1 = AddressBook(address_book_file=temp_file)
        entry = AddressBookEntry(
            name="Test",
            connection_type="ip",
            address="192.168.1.1"
        )
        book1.add_entry(entry)

        # Create second address book with same file
        book2 = AddressBook(address_book_file=temp_file)
        assert len(book2) == 1
        assert "Test" in book2

        retrieved = book2.get_entry("Test")
        assert retrieved.address == "192.168.1.1"

    def test_export_to_file(self, address_book):
        """Test exporting address book to file."""
        entry1 = AddressBookEntry(name="PC1", connection_type="ip", address="192.168.1.1")
        entry2 = AddressBookEntry(name="PC2", connection_type="id", address="123456")

        address_book.add_entry(entry1)
        address_book.add_entry(entry2)

        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            export_path = Path(f.name)

        try:
            address_book.export_to_file(export_path)

            assert export_path.exists()

            with open(export_path, 'r') as f:
                data = json.load(f)

            assert "PC1" in data
            assert "PC2" in data
        finally:
            if export_path.exists():
                export_path.unlink()

    def test_import_from_file(self, address_book):
        """Test importing entries from file."""
        # Create import file
        import_data = {
            "PC1": {
                "name": "PC1",
                "connection_type": "ip",
                "address": "192.168.1.1",
                "port": 21114,
                "password": None,
                "phone_number": None,
                "email": None,
                "notes": None,
                "tags": [],
                "created_at": "2024-01-01T00:00:00",
                "updated_at": "2024-01-01T00:00:00"
            },
            "PC2": {
                "name": "PC2",
                "connection_type": "id",
                "address": "123456",
                "port": 21114,
                "password": None,
                "phone_number": "+1-555-0000",
                "email": None,
                "notes": None,
                "tags": ["work"],
                "created_at": "2024-01-01T00:00:00",
                "updated_at": "2024-01-01T00:00:00"
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            json.dump(import_data, f)
            import_path = Path(f.name)

        try:
            count = address_book.import_from_file(import_path)

            assert count == 2
            assert len(address_book) == 2
            assert "PC1" in address_book
            assert "PC2" in address_book

            pc2 = address_book.get_entry("PC2")
            assert pc2.phone_number == "+1-555-0000"
            assert pc2.tags == ["work"]
        finally:
            import_path.unlink()

    def test_import_from_file_skip_existing(self, address_book):
        """Test importing with existing entries (skip mode)."""
        # Add existing entry
        existing = AddressBookEntry(name="PC1", connection_type="ip", address="192.168.1.100")
        address_book.add_entry(existing)

        # Import file with same name
        import_data = {
            "PC1": {
                "name": "PC1",
                "connection_type": "ip",
                "address": "192.168.1.200",  # Different address
                "port": 21114,
                "password": None,
                "phone_number": None,
                "email": None,
                "notes": None,
                "tags": [],
                "created_at": "2024-01-01T00:00:00",
                "updated_at": "2024-01-01T00:00:00"
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            json.dump(import_data, f)
            import_path = Path(f.name)

        try:
            count = address_book.import_from_file(import_path, overwrite=False)

            assert count == 0  # Should skip existing
            pc1 = address_book.get_entry("PC1")
            assert pc1.address == "192.168.1.100"  # Original address
        finally:
            import_path.unlink()

    def test_import_from_file_overwrite_existing(self, address_book):
        """Test importing with existing entries (overwrite mode)."""
        # Add existing entry
        existing = AddressBookEntry(name="PC1", connection_type="ip", address="192.168.1.100")
        address_book.add_entry(existing)

        # Import file with same name
        import_data = {
            "PC1": {
                "name": "PC1",
                "connection_type": "ip",
                "address": "192.168.1.200",  # Different address
                "port": 21114,
                "password": None,
                "phone_number": None,
                "email": None,
                "notes": None,
                "tags": [],
                "created_at": "2024-01-01T00:00:00",
                "updated_at": "2024-01-01T00:00:00"
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            json.dump(import_data, f)
            import_path = Path(f.name)

        try:
            count = address_book.import_from_file(import_path, overwrite=True)

            assert count == 1
            pc1 = address_book.get_entry("PC1")
            assert pc1.address == "192.168.1.200"  # Updated address
        finally:
            import_path.unlink()

    def test_contains(self, address_book):
        """Test __contains__ method."""
        entry = AddressBookEntry(name="Test", connection_type="ip", address="192.168.1.1")
        address_book.add_entry(entry)

        assert "Test" in address_book
        assert "Nonexistent" not in address_book

    def test_len(self, address_book):
        """Test __len__ method."""
        assert len(address_book) == 0

        entry1 = AddressBookEntry(name="PC1", connection_type="ip", address="192.168.1.1")
        address_book.add_entry(entry1)
        assert len(address_book) == 1

        entry2 = AddressBookEntry(name="PC2", connection_type="ip", address="192.168.1.2")
        address_book.add_entry(entry2)
        assert len(address_book) == 2

    def test_iter(self, address_book):
        """Test __iter__ method."""
        entry1 = AddressBookEntry(name="PC1", connection_type="ip", address="192.168.1.1")
        entry2 = AddressBookEntry(name="PC2", connection_type="ip", address="192.168.1.2")

        address_book.add_entry(entry1)
        address_book.add_entry(entry2)

        names = list(address_book)
        assert "PC1" in names
        assert "PC2" in names
        assert len(names) == 2
