"""Tests for address book functionality."""

import pytest
import tempfile
import json
from pathlib import Path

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
            password="test123",
            phone_number="+1-555-0100"
        )

        assert entry.name == "Test PC"
        assert entry.connection_type == "ip"
        assert entry.address == "192.168.1.100"
        assert entry.port == 21114
        assert entry.password == "test123"
        assert entry.phone_number == "+1-555-0100"
        assert entry.tags == []
        assert entry.created_at is not None
        assert entry.updated_at is not None

    def test_create_id_entry(self):
        """Test creating an ID-based entry."""
        entry = AddressBookEntry(
            name="Remote Server",
            connection_type="id",
            address="123456789",
            password="secret",
            email="admin@example.com",
            tags=["work", "server"]
        )

        assert entry.name == "Remote Server"
        assert entry.connection_type == "id"
        assert entry.address == "123456789"
        assert entry.password == "secret"
        assert entry.email == "admin@example.com"
        assert entry.tags == ["work", "server"]

    def test_invalid_connection_type(self):
        """Test that invalid connection type raises ValueError."""
        with pytest.raises(ValueError):
            AddressBookEntry(
                name="Invalid",
                connection_type="invalid_type",
                address="test"
            )

    def test_to_dict(self):
        """Test converting entry to dictionary."""
        entry = AddressBookEntry(
            name="Test",
            connection_type="ip",
            address="10.0.0.1",
            password="pass"
        )

        entry_dict = entry.to_dict()

        assert entry_dict["name"] == "Test"
        assert entry_dict["connection_type"] == "ip"
        assert entry_dict["address"] == "10.0.0.1"
        assert entry_dict["password"] == "pass"

    def test_from_dict(self):
        """Test creating entry from dictionary."""
        data = {
            "name": "From Dict",
            "connection_type": "id",
            "address": "987654321",
            "port": 21114,
            "password": "test",
            "phone_number": "+1-555-9999",
            "email": "test@example.com",
            "notes": "Test notes",
            "tags": ["test"],
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-01T00:00:00"
        }

        entry = AddressBookEntry.from_dict(data)

        assert entry.name == "From Dict"
        assert entry.connection_type == "id"
        assert entry.address == "987654321"
        assert entry.phone_number == "+1-555-9999"
        assert entry.email == "test@example.com"
        assert entry.notes == "Test notes"
        assert entry.tags == ["test"]


class TestAddressBook:
    """Tests for AddressBook class."""

    def test_create_address_book(self):
        """Test creating an address book."""
        with tempfile.TemporaryDirectory() as tmpdir:
            book_file = Path(tmpdir) / "test_book.json"
            book = AddressBook(address_book_file=book_file)

            assert len(book) == 0

    def test_add_entry(self):
        """Test adding an entry to the address book."""
        with tempfile.TemporaryDirectory() as tmpdir:
            book_file = Path(tmpdir) / "test_book.json"
            book = AddressBook(address_book_file=book_file)

            entry = AddressBookEntry(
                name="Office PC",
                connection_type="ip",
                address="192.168.1.50",
                password="office123",
                phone_number="+1-555-0200"
            )

            book.add_entry(entry)

            assert len(book) == 1
            assert "Office PC" in book

    def test_add_duplicate_entry(self):
        """Test that adding duplicate entry raises ValueError."""
        with tempfile.TemporaryDirectory() as tmpdir:
            book_file = Path(tmpdir) / "test_book.json"
            book = AddressBook(address_book_file=book_file)

            entry1 = AddressBookEntry(
                name="Duplicate",
                connection_type="ip",
                address="10.0.0.1",
                password="pass1"
            )

            entry2 = AddressBookEntry(
                name="Duplicate",
                connection_type="ip",
                address="10.0.0.2",
                password="pass2"
            )

            book.add_entry(entry1)

            with pytest.raises(ValueError):
                book.add_entry(entry2)

    def test_add_duplicate_entry_with_overwrite(self):
        """Test adding duplicate entry with overwrite=True."""
        with tempfile.TemporaryDirectory() as tmpdir:
            book_file = Path(tmpdir) / "test_book.json"
            book = AddressBook(address_book_file=book_file)

            entry1 = AddressBookEntry(
                name="Test",
                connection_type="ip",
                address="10.0.0.1",
                password="old_pass"
            )

            entry2 = AddressBookEntry(
                name="Test",
                connection_type="ip",
                address="10.0.0.2",
                password="new_pass"
            )

            book.add_entry(entry1)
            book.add_entry(entry2, overwrite=True)

            retrieved = book.get_entry("Test")
            assert retrieved.address == "10.0.0.2"
            assert retrieved.password == "new_pass"

    def test_get_entry(self):
        """Test getting an entry from the address book."""
        with tempfile.TemporaryDirectory() as tmpdir:
            book_file = Path(tmpdir) / "test_book.json"
            book = AddressBook(address_book_file=book_file)

            entry = AddressBookEntry(
                name="Test Entry",
                connection_type="id",
                address="111222333",
                password="testpass"
            )

            book.add_entry(entry)
            retrieved = book.get_entry("Test Entry")

            assert retrieved is not None
            assert retrieved.name == "Test Entry"
            assert retrieved.address == "111222333"

    def test_get_nonexistent_entry(self):
        """Test getting a non-existent entry returns None."""
        with tempfile.TemporaryDirectory() as tmpdir:
            book_file = Path(tmpdir) / "test_book.json"
            book = AddressBook(address_book_file=book_file)

            assert book.get_entry("Nonexistent") is None

    def test_update_entry(self):
        """Test updating an entry."""
        with tempfile.TemporaryDirectory() as tmpdir:
            book_file = Path(tmpdir) / "test_book.json"
            book = AddressBook(address_book_file=book_file)

            entry = AddressBookEntry(
                name="Update Test",
                connection_type="ip",
                address="10.0.0.1",
                password="oldpass"
            )

            book.add_entry(entry)
            book.update_entry("Update Test", password="newpass", phone_number="+1-555-1234")

            updated = book.get_entry("Update Test")
            assert updated.password == "newpass"
            assert updated.phone_number == "+1-555-1234"
            assert updated.address == "10.0.0.1"  # Unchanged fields remain

    def test_update_nonexistent_entry(self):
        """Test updating a non-existent entry raises KeyError."""
        with tempfile.TemporaryDirectory() as tmpdir:
            book_file = Path(tmpdir) / "test_book.json"
            book = AddressBook(address_book_file=book_file)

            with pytest.raises(KeyError):
                book.update_entry("Nonexistent", password="test")

    def test_delete_entry(self):
        """Test deleting an entry."""
        with tempfile.TemporaryDirectory() as tmpdir:
            book_file = Path(tmpdir) / "test_book.json"
            book = AddressBook(address_book_file=book_file)

            entry = AddressBookEntry(
                name="Delete Test",
                connection_type="ip",
                address="10.0.0.1",
                password="test"
            )

            book.add_entry(entry)
            assert "Delete Test" in book

            book.delete_entry("Delete Test")
            assert "Delete Test" not in book
            assert len(book) == 0

    def test_delete_nonexistent_entry(self):
        """Test deleting a non-existent entry raises KeyError."""
        with tempfile.TemporaryDirectory() as tmpdir:
            book_file = Path(tmpdir) / "test_book.json"
            book = AddressBook(address_book_file=book_file)

            with pytest.raises(KeyError):
                book.delete_entry("Nonexistent")

    def test_list_entries(self):
        """Test listing all entries."""
        with tempfile.TemporaryDirectory() as tmpdir:
            book_file = Path(tmpdir) / "test_book.json"
            book = AddressBook(address_book_file=book_file)

            book.add_entry(AddressBookEntry("Entry1", "ip", "10.0.0.1", password="p1"))
            book.add_entry(AddressBookEntry("Entry2", "id", "123456", password="p2"))
            book.add_entry(AddressBookEntry("Entry3", "ip", "10.0.0.2", password="p3"))

            entries = book.list_entries()
            assert len(entries) == 3

    def test_list_entries_filtered_by_type(self):
        """Test listing entries filtered by connection type."""
        with tempfile.TemporaryDirectory() as tmpdir:
            book_file = Path(tmpdir) / "test_book.json"
            book = AddressBook(address_book_file=book_file)

            book.add_entry(AddressBookEntry("IP1", "ip", "10.0.0.1", password="p1"))
            book.add_entry(AddressBookEntry("ID1", "id", "123456", password="p2"))
            book.add_entry(AddressBookEntry("IP2", "ip", "10.0.0.2", password="p3"))

            ip_entries = book.list_entries(connection_type="ip")
            id_entries = book.list_entries(connection_type="id")

            assert len(ip_entries) == 2
            assert len(id_entries) == 1

    def test_list_entries_filtered_by_tags(self):
        """Test listing entries filtered by tags."""
        with tempfile.TemporaryDirectory() as tmpdir:
            book_file = Path(tmpdir) / "test_book.json"
            book = AddressBook(address_book_file=book_file)

            book.add_entry(AddressBookEntry("E1", "ip", "10.0.0.1", password="p1", tags=["work"]))
            book.add_entry(AddressBookEntry("E2", "ip", "10.0.0.2", password="p2", tags=["home"]))
            book.add_entry(AddressBookEntry("E3", "ip", "10.0.0.3", password="p3", tags=["work", "server"]))

            work_entries = book.list_entries(tags=["work"])
            home_entries = book.list_entries(tags=["home"])

            assert len(work_entries) == 2
            assert len(home_entries) == 1

    def test_search_entries(self):
        """Test searching entries."""
        with tempfile.TemporaryDirectory() as tmpdir:
            book_file = Path(tmpdir) / "test_book.json"
            book = AddressBook(address_book_file=book_file)

            book.add_entry(AddressBookEntry(
                "Office PC",
                "ip",
                "192.168.1.100",
                password="p1",
                phone_number="+1-555-0100"
            ))
            book.add_entry(AddressBookEntry(
                "Home Server",
                "id",
                "123456",
                password="p2",
                email="home@example.com"
            ))
            book.add_entry(AddressBookEntry(
                "Lab Computer",
                "ip",
                "10.0.0.50",
                password="p3",
                phone_number="+1-555-0200"
            ))

            # Search by name
            office_results = book.search_entries("office")
            assert len(office_results) == 1
            assert office_results[0].name == "Office PC"

            # Search by address
            ip_results = book.search_entries("192.168")
            assert len(ip_results) == 1

            # Search by email
            email_results = book.search_entries("home@example")
            assert len(email_results) == 1

            # Search by phone
            phone_results = book.search_entries("555-0100")
            assert len(phone_results) == 1

    def test_persistence(self):
        """Test that entries persist across instances."""
        with tempfile.TemporaryDirectory() as tmpdir:
            book_file = Path(tmpdir) / "test_book.json"

            # Create and populate address book
            book1 = AddressBook(address_book_file=book_file)
            book1.add_entry(AddressBookEntry("Test", "ip", "10.0.0.1", password="pass"))

            # Create new instance and verify data persisted
            book2 = AddressBook(address_book_file=book_file)
            assert len(book2) == 1
            entry = book2.get_entry("Test")
            assert entry is not None
            assert entry.address == "10.0.0.1"

    def test_export_import(self):
        """Test exporting and importing address book."""
        with tempfile.TemporaryDirectory() as tmpdir:
            book_file = Path(tmpdir) / "test_book.json"
            export_file = Path(tmpdir) / "export.json"

            # Create and populate address book
            book1 = AddressBook(address_book_file=book_file)
            book1.add_entry(AddressBookEntry("Entry1", "ip", "10.0.0.1", password="p1"))
            book1.add_entry(AddressBookEntry("Entry2", "id", "123456", password="p2"))

            # Export
            book1.export_to_file(export_file)

            # Create new address book and import
            book2_file = Path(tmpdir) / "test_book2.json"
            book2 = AddressBook(address_book_file=book2_file)
            count = book2.import_from_file(export_file)

            assert count == 2
            assert len(book2) == 2
            assert book2.get_entry("Entry1") is not None
            assert book2.get_entry("Entry2") is not None

    def test_clear(self):
        """Test clearing the address book."""
        with tempfile.TemporaryDirectory() as tmpdir:
            book_file = Path(tmpdir) / "test_book.json"
            book = AddressBook(address_book_file=book_file)

            book.add_entry(AddressBookEntry("Entry1", "ip", "10.0.0.1", password="p1"))
            book.add_entry(AddressBookEntry("Entry2", "ip", "10.0.0.2", password="p2"))

            assert len(book) == 2

            book.clear()

            assert len(book) == 0
            assert book.get_entry("Entry1") is None

    def test_iteration(self):
        """Test iterating over entry names."""
        with tempfile.TemporaryDirectory() as tmpdir:
            book_file = Path(tmpdir) / "test_book.json"
            book = AddressBook(address_book_file=book_file)

            book.add_entry(AddressBookEntry("A", "ip", "10.0.0.1", password="p1"))
            book.add_entry(AddressBookEntry("B", "ip", "10.0.0.2", password="p2"))
            book.add_entry(AddressBookEntry("C", "ip", "10.0.0.3", password="p3"))

            names = list(book)
            assert set(names) == {"A", "B", "C"}
