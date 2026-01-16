"""Tests for file controller functionality.

Tests file listing, transfers, and directory operations.
"""

import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime

import pytest

# Add parent directory to path to import from rustdesk_client package
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

from rustdesk_client.file import (
    FileController,
    FileEntry,
    FileType,
    FileTransferProgress,
    FileTransferError,
)


class TestFileEntry:
    """Test the FileEntry dataclass."""

    def test_file_entry_is_directory(self):
        """Test FileEntry is_directory property."""
        entry = FileEntry(
            entry_type=FileType.DIR,
            name="test_dir",
            is_hidden=False,
            size=0,
            modified_time=0,
        )
        assert entry.is_directory is True
        assert entry.is_file is False

    def test_file_entry_is_file(self):
        """Test FileEntry is_file property."""
        entry = FileEntry(
            entry_type=FileType.FILE,
            name="test.txt",
            is_hidden=False,
            size=1024,
            modified_time=0,
        )
        assert entry.is_file is True
        assert entry.is_directory is False

    def test_file_entry_modified_datetime(self):
        """Test FileEntry modified_datetime property."""
        timestamp = 1609459200  # 2021-01-01 00:00:00 UTC
        entry = FileEntry(
            entry_type=FileType.FILE,
            name="test.txt",
            is_hidden=False,
            size=1024,
            modified_time=timestamp,
        )
        dt = entry.modified_datetime
        assert isinstance(dt, datetime)
        assert dt.year == 2021

    def test_file_entry_dir_link(self):
        """Test FileEntry with DIR_LINK type."""
        entry = FileEntry(
            entry_type=FileType.DIR_LINK,
            name="link",
            is_hidden=False,
            size=0,
            modified_time=0,
        )
        assert entry.is_directory is True

    def test_file_entry_dir_drive(self):
        """Test FileEntry with DIR_DRIVE type."""
        entry = FileEntry(
            entry_type=FileType.DIR_DRIVE,
            name="C:",
            is_hidden=False,
            size=0,
            modified_time=0,
        )
        assert entry.is_directory is True

    def test_file_entry_file_link(self):
        """Test FileEntry with FILE_LINK type."""
        entry = FileEntry(
            entry_type=FileType.FILE_LINK,
            name="link.txt",
            is_hidden=False,
            size=1024,
            modified_time=0,
        )
        assert entry.is_file is True


class TestFileTransferProgress:
    """Test the FileTransferProgress dataclass."""

    def test_progress_percent_complete(self):
        """Test progress calculation when complete."""
        progress = FileTransferProgress(
            file_num=1,
            total_files=1,
            transferred_size=1024,
            total_size=1024,
            current_file="test.txt",
        )
        assert progress.progress_percent == 100.0

    def test_progress_percent_half(self):
        """Test progress calculation when half complete."""
        progress = FileTransferProgress(
            file_num=1,
            total_files=1,
            transferred_size=512,
            total_size=1024,
            current_file="test.txt",
        )
        assert progress.progress_percent == 50.0

    def test_progress_percent_zero_size(self):
        """Test progress calculation when total size is zero."""
        progress = FileTransferProgress(
            file_num=1,
            total_files=1,
            transferred_size=0,
            total_size=0,
            current_file="test.txt",
        )
        assert progress.progress_percent == 0.0


class TestFileController:
    """Test the FileController class."""

    @pytest.fixture
    def send_callback(self):
        """Create a mock send callback."""
        return AsyncMock()

    @pytest.fixture
    def wait_callback(self):
        """Create a mock wait callback."""
        async def mock_wait(msg_id, timeout=5.0):
            # Return a mock response
            return {"id": msg_id}
        return mock_wait

    @pytest.fixture
    def file_controller(self, send_callback, wait_callback):
        """Create a FileController instance."""
        return FileController(send_callback, wait_callback)

    @pytest.mark.asyncio
    async def test_list_files(self, file_controller, send_callback, wait_callback):
        """Test listing files."""
        # Mock the response
        async def mock_wait(msg_id, timeout=5.0):
            return {
                "id": msg_id,
                "dir": {
                    "id": 0,
                    "path": "/home/user",
                    "entries": [
                        {
                            "entry_type": FileType.DIR,
                            "name": "Documents",
                            "is_hidden": False,
                            "size": 0,
                            "modified_time": 1609459200,
                        },
                        {
                            "entry_type": FileType.FILE,
                            "name": "test.txt",
                            "is_hidden": False,
                            "size": 1024,
                            "modified_time": 1609459200,
                        },
                    ],
                },
            }

        file_controller._wait = mock_wait

        entries = await file_controller.list_files("/home/user")

        assert len(entries) == 2
        assert entries[0].name == "Documents"
        assert entries[0].is_directory is True
        assert entries[1].name == "test.txt"
        assert entries[1].is_file is True
        assert entries[1].size == 1024

    @pytest.mark.asyncio
    async def test_list_files_with_error(self, file_controller, send_callback, wait_callback):
        """Test listing files with error response."""
        async def mock_wait(msg_id, timeout=5.0):
            return {
                "id": msg_id,
                "error": "Permission denied",
            }

        file_controller._wait = mock_wait

        with pytest.raises(FileTransferError, match="Permission denied"):
            await file_controller.list_files("/root")

    @pytest.mark.asyncio
    async def test_list_files_include_hidden(self, file_controller, send_callback):
        """Test listing files with hidden files included."""
        async def mock_wait(msg_id, timeout=5.0):
            return {
                "id": msg_id,
                "dir": {
                    "id": 0,
                    "path": "/home/user",
                    "entries": [
                        {
                            "entry_type": FileType.FILE,
                            "name": ".hidden",
                            "is_hidden": True,
                            "size": 0,
                            "modified_time": 0,
                        },
                    ],
                },
            }

        file_controller._wait = mock_wait

        entries = await file_controller.list_files("/home/user", include_hidden=True)

        assert len(entries) == 1
        assert entries[0].is_hidden is True

    @pytest.mark.asyncio
    async def test_create_directory(self, file_controller, send_callback):
        """Test creating a directory."""
        async def mock_wait(msg_id, timeout=5.0):
            return {"id": msg_id}

        file_controller._wait = mock_wait

        await file_controller.create_directory("/home/user/new_dir")

        assert send_callback.called

    @pytest.mark.asyncio
    async def test_create_directory_error(self, file_controller, send_callback):
        """Test creating a directory with error."""
        async def mock_wait(msg_id, timeout=5.0):
            return {
                "id": msg_id,
                "error": "Directory already exists",
            }

        file_controller._wait = mock_wait

        with pytest.raises(FileTransferError, match="Failed to create directory"):
            await file_controller.create_directory("/home/user/existing")

    @pytest.mark.asyncio
    async def test_remove_file(self, file_controller, send_callback):
        """Test removing a file."""
        async def mock_wait(msg_id, timeout=5.0):
            return {"id": msg_id}

        file_controller._wait = mock_wait

        await file_controller.remove_file("/home/user/test.txt")

        assert send_callback.called

    @pytest.mark.asyncio
    async def test_remove_file_with_num(self, file_controller, send_callback):
        """Test removing a file with file number."""
        async def mock_wait(msg_id, timeout=5.0):
            return {"id": msg_id}

        file_controller._wait = mock_wait

        await file_controller.remove_file("/home/user/test.txt", file_num=5)

        assert send_callback.called

    @pytest.mark.asyncio
    async def test_remove_directory(self, file_controller, send_callback):
        """Test removing a directory."""
        async def mock_wait(msg_id, timeout=5.0):
            return {"id": msg_id}

        file_controller._wait = mock_wait

        await file_controller.remove_directory("/home/user/empty_dir")

        assert send_callback.called

    @pytest.mark.asyncio
    async def test_remove_directory_recursive(self, file_controller, send_callback):
        """Test removing a directory recursively."""
        async def mock_wait(msg_id, timeout=5.0):
            return {"id": msg_id}

        file_controller._wait = mock_wait

        await file_controller.remove_directory("/home/user/dir_with_files", recursive=True)

        assert send_callback.called

    @pytest.mark.asyncio
    async def test_remove_directory_error(self, file_controller, send_callback):
        """Test removing a directory with error."""
        async def mock_wait(msg_id, timeout=5.0):
            return {
                "id": msg_id,
                "error": "Directory not empty",
            }

        file_controller._wait = mock_wait

        with pytest.raises(FileTransferError, match="Failed to remove directory"):
            await file_controller.remove_directory("/home/user/non_empty")

    @pytest.mark.asyncio
    async def test_send_file_not_found(self, file_controller):
        """Test sending a file that doesn't exist."""
        with pytest.raises(FileNotFoundError):
            await file_controller.send_file("/nonexistent/file.txt", "/remote/file.txt")

    @pytest.mark.asyncio
    async def test_send_file_error_response(self, file_controller, tmp_path):
        """Test sending a file with error response."""
        # Create a test file
        test_file = tmp_path / "test.txt"
        test_file.write_text("Hello, World!")

        async def mock_wait(msg_id, timeout=5.0):
            return {
                "id": msg_id,
                "error": "Transfer failed",
            }

        file_controller._wait = mock_wait

        with pytest.raises(FileTransferError, match="Send failed"):
            await file_controller.send_file(str(test_file), "/remote/test.txt")

    @pytest.mark.asyncio
    async def test_receive_file(self, file_controller, tmp_path, send_callback):
        """Test receiving a file."""
        local_file = tmp_path / "received.txt"

        # Mock the file info response
        call_count = [0]

        async def mock_wait(msg_id, timeout=5.0):
            call_count[0] += 1
            if call_count[0] == 1:
                # First call - file info
                return {"id": msg_id}
            elif call_count[0] == 2:
                # Second call - data block
                return {
                    "id": msg_id,
                    "block": {
                        "id": msg_id,
                        "file_num": 0,
                        "data": "48656c6c6f",  # "Hello" in hex
                        "file_size": 5,
                    },
                }
            else:
                # Done
                return {"id": msg_id, "done": {"id": msg_id, "file_num": 0}}

        file_controller._wait = mock_wait

        await file_controller.receive_file("/remote/test.txt", str(local_file))

        assert local_file.exists()

    @pytest.mark.asyncio
    async def test_receive_file_error(self, file_controller, tmp_path):
        """Test receiving a file with error."""
        local_file = tmp_path / "received.txt"

        async def mock_wait(msg_id, timeout=5.0):
            return {
                "id": msg_id,
                "error": "File not found on remote",
            }

        file_controller._wait = mock_wait

        with pytest.raises(FileTransferError, match="Receive failed"):
            await file_controller.receive_file("/remote/nonexistent.txt", str(local_file))

    @pytest.mark.asyncio
    async def test_execute_not_implemented(self, file_controller):
        """Test that execute raises NotImplementedError."""
        with pytest.raises(NotImplementedError):
            await file_controller.execute("/path/to/file")

    def test_next_id_increments(self, file_controller):
        """Test that _next_id increments correctly."""
        id1 = file_controller._next_id()
        id2 = file_controller._next_id()
        id3 = file_controller._next_id()

        assert id1 < id2 < id3


class TestFileTransferError:
    """Test the FileTransferError exception."""

    def test_error_with_message(self):
        """Test error with message."""
        error = FileTransferError("Test error")
        assert error.message == "Test error"
        assert error.file_num == 0
        assert str(error) == "Test error"

    def test_error_with_file_num(self):
        """Test error with file number."""
        error = FileTransferError("Transfer failed", file_num=5)
        assert error.message == "Transfer failed"
        assert error.file_num == 5
