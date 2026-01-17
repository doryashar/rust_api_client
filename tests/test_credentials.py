"""Unit tests for credentials module."""

import json
import pytest
import tempfile
from pathlib import Path

from rustdesk_client.credentials import ClientCredentials, CredentialsManager


class TestClientCredentials:
    """Tests for ClientCredentials class."""

    def test_create_credentials(self):
        """Test creating client credentials."""
        creds = ClientCredentials(
            id="123456789",
            uuid=b"\x01\x02\x03\x04" * 4,
            private_key=b"\xaa" * 32,
            public_key=b"\xbb" * 32,
            serial=0
        )

        assert creds.id == "123456789"
        assert creds.uuid == b"\x01\x02\x03\x04" * 4
        assert creds.private_key == b"\xaa" * 32
        assert creds.public_key == b"\xbb" * 32
        assert creds.serial == 0

    def test_public_key_hex(self):
        """Test public key hex property."""
        public_key = b"\xaa\xbb\xcc\xdd" * 8
        creds = ClientCredentials(
            id="123",
            uuid=b"\x00" * 16,
            private_key=b"\x00" * 32,
            public_key=public_key,
            serial=0
        )

        assert creds.public_key_hex == public_key.hex()

    def test_uuid_hex(self):
        """Test UUID hex property."""
        uuid = b"\x11\x22\x33\x44" * 4
        creds = ClientCredentials(
            id="123",
            uuid=uuid,
            private_key=b"\x00" * 32,
            public_key=b"\x00" * 32,
            serial=0
        )

        assert creds.uuid_hex == uuid.hex()


class TestCredentialsManager:
    """Tests for CredentialsManager class."""

    @pytest.fixture
    def temp_file(self):
        """Create a temporary file for testing."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            temp_path = Path(f.name)
        yield temp_path
        if temp_path.exists():
            temp_path.unlink()

    @pytest.fixture
    def manager(self, temp_file):
        """Create a credentials manager with temporary file."""
        return CredentialsManager(credentials_file=temp_file)

    def test_init(self, manager, temp_file):
        """Test credentials manager initialization."""
        assert manager.credentials_file == temp_file
        assert manager._credentials is None

    def test_generate_credentials(self, manager):
        """Test generating new credentials."""
        creds = manager._generate_credentials()

        assert creds is not None
        assert isinstance(creds.id, str)
        assert len(creds.id) == 9
        assert creds.id.isdigit()
        assert len(creds.uuid) == 16
        assert len(creds.private_key) == 32
        assert len(creds.public_key) == 32
        assert creds.serial == 0

    def test_get_or_create_credentials_new(self, manager):
        """Test getting credentials creates new ones if none exist."""
        creds = manager.get_or_create_credentials()

        assert creds is not None
        assert isinstance(creds.id, str)
        assert len(creds.id) == 9

    def test_get_or_create_credentials_cached(self, manager):
        """Test getting credentials returns cached instance."""
        creds1 = manager.get_or_create_credentials()
        creds2 = manager.get_or_create_credentials()

        assert creds1 is creds2

    def test_save_and_load_credentials(self, temp_file):
        """Test saving and loading credentials."""
        # Create and save credentials
        manager1 = CredentialsManager(credentials_file=temp_file)
        creds1 = manager1.get_or_create_credentials()

        # Load in new manager
        manager2 = CredentialsManager(credentials_file=temp_file)
        creds2 = manager2.get_or_create_credentials()

        assert creds1.id == creds2.id
        assert creds1.uuid == creds2.uuid
        assert creds1.private_key == creds2.private_key
        assert creds1.public_key == creds2.public_key
        assert creds1.serial == creds2.serial

    def test_load_nonexistent_file(self, manager):
        """Test loading from nonexistent file returns None."""
        loaded = manager._load_credentials()
        assert loaded is None

    def test_save_credentials_creates_directory(self):
        """Test saving credentials creates parent directories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            nested_path = Path(tmpdir) / "nested" / "dir" / "credentials.json"
            manager = CredentialsManager(credentials_file=nested_path)

            creds = manager.get_or_create_credentials()

            assert nested_path.exists()
            assert nested_path.parent.exists()

    def test_clear_credentials(self, manager):
        """Test clearing credentials."""
        # Create credentials
        creds = manager.get_or_create_credentials()
        assert manager._credentials is not None
        assert manager.credentials_file.exists()

        # Clear credentials
        manager.clear_credentials()

        assert manager._credentials is None
        assert not manager.credentials_file.exists()

    def test_update_id(self, manager):
        """Test updating ID."""
        # Get initial credentials
        original = manager.get_or_create_credentials()
        original_id = original.id
        original_public_key = original.public_key
        original_uuid = original.uuid

        # Update ID
        updated = manager.update_id()

        # ID should be different
        assert updated.id != original_id

        # But other fields should be the same
        assert updated.public_key == original_public_key
        assert updated.uuid == original_uuid
        assert updated.private_key == original.private_key

        # Serial should increment
        assert updated.serial == original.serial + 1

    def test_update_id_persists(self, temp_file):
        """Test that updated ID persists."""
        manager1 = CredentialsManager(credentials_file=temp_file)
        original = manager1.get_or_create_credentials()
        updated = manager1.update_id()

        # Load in new manager
        manager2 = CredentialsManager(credentials_file=temp_file)
        loaded = manager2.get_or_create_credentials()

        assert loaded.id == updated.id
        assert loaded.serial == updated.serial

    def test_save_credentials_format(self, temp_file):
        """Test that credentials are saved in correct format."""
        manager = CredentialsManager(credentials_file=temp_file)
        creds = manager.get_or_create_credentials()

        # Read the file directly
        with open(temp_file, 'r') as f:
            data = json.load(f)

        assert 'id' in data
        assert 'uuid' in data
        assert 'private_key' in data
        assert 'public_key' in data
        assert 'serial' in data

        assert data['id'] == creds.id
        assert data['uuid'] == creds.uuid_hex
        assert data['private_key'] == creds.private_key.hex()
        assert data['public_key'] == creds.public_key_hex
        assert data['serial'] == creds.serial

    def test_load_credentials_with_invalid_json(self, temp_file):
        """Test loading credentials with invalid JSON."""
        # Write invalid JSON
        with open(temp_file, 'w') as f:
            f.write("invalid json {{{")

        manager = CredentialsManager(credentials_file=temp_file)
        loaded = manager._load_credentials()

        assert loaded is None

    def test_load_credentials_with_missing_fields(self, temp_file):
        """Test loading credentials with missing fields."""
        # Write incomplete data
        incomplete_data = {
            'id': '123456789',
            'uuid': '00' * 16
            # Missing private_key and public_key
        }

        with open(temp_file, 'w') as f:
            json.dump(incomplete_data, f)

        manager = CredentialsManager(credentials_file=temp_file)
        loaded = manager._load_credentials()

        # Should fail gracefully
        assert loaded is None

    def test_credentials_are_valid_ed25519(self, manager):
        """Test that generated credentials are valid Ed25519 keys."""
        import nacl.signing
        import nacl.encoding

        creds = manager.get_or_create_credentials()

        # Should be able to create a signing key from private key
        signing_key = nacl.signing.SigningKey(creds.private_key)

        # Verify key should match public key
        assert signing_key.verify_key.encode() == creds.public_key

    def test_multiple_generate_creates_different_ids(self, manager):
        """Test that multiple generations create different IDs."""
        creds1 = manager._generate_credentials()
        creds2 = manager._generate_credentials()
        creds3 = manager._generate_credentials()

        # IDs should be different (very high probability)
        ids = {creds1.id, creds2.id, creds3.id}
        assert len(ids) >= 2  # At least 2 should be different

    def test_id_format(self, manager):
        """Test that generated ID has correct format."""
        creds = manager.get_or_create_credentials()

        # Should be 9 digits
        assert len(creds.id) == 9
        assert creds.id.isdigit()

        # Should start with digit (0-padded if needed)
        assert creds.id[0].isdigit()

    def test_clear_nonexistent_file(self, temp_file):
        """Test clearing credentials when file doesn't exist."""
        # Remove the temp file first
        if temp_file.exists():
            temp_file.unlink()

        manager = CredentialsManager(credentials_file=temp_file)

        # Should not raise an error
        manager.clear_credentials()

        assert manager._credentials is None

    def test_credentials_default_file_location(self):
        """Test default credentials file location."""
        manager = CredentialsManager()

        expected_path = Path.home() / ".rustdesk_client_credentials.json"
        assert manager.credentials_file == expected_path
