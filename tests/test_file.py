"""Unit tests for file transfer module."""

import asyncio
import pytest
import tempfile
from pathlib import Path
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, call

from rustdesk_client.file import (
    FileController,
    FileEntry,
    FileType,
    FileTransferProgress,
    FileTransferError,
)


class TestFileType:
    """Tests for FileType enum."""

    def test_file_types(self):
        """Test file type enum values."""
        assert FileType.DIR == 0
        assert FileType.DIR_LINK == 2
        assert FileType.DIR_DRIVE == 3
        assert FileType.FILE == 4
        assert FileType.FILE_LINK == 5


class TestFileEntry:
    """Tests for FileEntry class."""

    def test_create_file_entry(self):
        """Test creating a file entry."""
        entry = FileEntry(
            entry_type=FileType.FILE,
            name="test.txt",
            is_hidden=False,
            size=1024,
            modified_time=1704067200
        )

        assert entry.entry_type == FileType.FILE
        assert entry.name == "test.txt"
        assert entry.is_hidden is False
        assert entry.size == 1024
        assert entry.modified_time == 1704067200

    def test_create_directory_entry(self):
        """Test creating a directory entry."""
        entry = FileEntry(
            entry_type=FileType.DIR,
            name="Documents",
            is_hidden=False,
            size=0,
            modified_time=1704067200
        )

        assert entry.entry_type == FileType.DIR
        assert entry.name == "Documents"

    def test_is_directory_property(self):
        """Test is_directory property."""
        dir_entry = FileEntry(
            entry_type=FileType.DIR,
            name="dir",
            is_hidden=False,
            size=0,
            modified_time=0
        )
        dir_link_entry = FileEntry(
            entry_type=FileType.DIR_LINK,
            name="link",
            is_hidden=False,
            size=0,
            modified_time=0
        )
        dir_drive_entry = FileEntry(
            entry_type=FileType.DIR_DRIVE,
            name="drive",
            is_hidden=False,
            size=0,
            modified_time=0
        )
        file_entry = FileEntry(
            entry_type=FileType.FILE,
            name="file",
            is_hidden=False,
            size=0,
            modified_time=0
        )

        assert dir_entry.is_directory is True
        assert dir_link_entry.is_directory is True
        assert dir_drive_entry.is_directory is True
        assert file_entry.is_directory is False

    def test_is_file_property(self):
        """Test is_file property."""
        file_entry = FileEntry(
            entry_type=FileType.FILE,
            name="file.txt",
            is_hidden=False,
            size=100,
            modified_time=0
        )
        file_link_entry = FileEntry(
            entry_type=FileType.FILE_LINK,
            name="link.txt",
            is_hidden=False,
            size=0,
            modified_time=0
        )
        dir_entry = FileEntry(
            entry_type=FileType.DIR,
            name="dir",
            is_hidden=False,
            size=0,
            modified_time=0
        )

        assert file_entry.is_file is True
        assert file_link_entry.is_file is True
        assert dir_entry.is_file is False

    def test_modified_datetime_property(self):
        """Test modified_datetime property."""
        timestamp = 1704067200  # 2024-01-01 00:00:00
        entry = FileEntry(
            entry_type=FileType.FILE,
            name="test.txt",
            is_hidden=False,
            size=100,
            modified_time=timestamp
        )

        dt = entry.modified_datetime
        assert isinstance(dt, datetime)
        assert dt.timestamp() == timestamp


class TestFileTransferProgress:
    """Tests for FileTransferProgress class."""

    def test_create_progress(self):
        """Test creating transfer progress."""
        progress = FileTransferProgress(
            file_num=1,
            total_files=5,
            transferred_size=512,
            total_size=1024,
            current_file="test.txt"
        )

        assert progress.file_num == 1
        assert progress.total_files == 5
        assert progress.transferred_size == 512
        assert progress.total_size == 1024
        assert progress.current_file == "test.txt"

    def test_progress_percent(self):
        """Test progress percentage calculation."""
        progress = FileTransferProgress(
            file_num=1,
            total_files=1,
            transferred_size=512,
            total_size=1024,
            current_file="test.txt"
        )

        assert progress.progress_percent == 50.0

    def test_progress_percent_zero_total(self):
        """Test progress percentage with zero total."""
        progress = FileTransferProgress(
            file_num=0,
            total_files=0,
            transferred_size=0,
            total_size=0,
            current_file=""
        )

        assert progress.progress_percent == 0.0

    def test_progress_percent_complete(self):
        """Test progress percentage at 100%."""
        progress = FileTransferProgress(
            file_num=1,
            total_files=1,
            transferred_size=1024,
            total_size=1024,
            current_file="test.txt"
        )

        assert progress.progress_percent == 100.0


class TestFileTransferError:
    """Tests for FileTransferError exception."""

    def test_create_error(self):
        """Test creating file transfer error."""
        error = FileTransferError("Transfer failed", file_num=2)

        assert str(error) == "Transfer failed"
        assert error.message == "Transfer failed"
        assert error.file_num == 2

    def test_create_error_default_file_num(self):
        """Test creating error with default file_num."""
        error = FileTransferError("Error occurred")

        assert error.message == "Error occurred"
        assert error.file_num == 0


class TestFileController:
    """Tests for FileController class."""

    @pytest.fixture
    def controller(self):
        """Create a file controller with mock callbacks."""
        send_mock = AsyncMock()
        wait_mock = AsyncMock()
        return FileController(send_mock, wait_mock), send_mock, wait_mock

    def test_init(self, controller):
        """Test file controller initialization."""
        fc, send_mock, wait_mock = controller

        assert fc._send is send_mock
        assert fc._wait is wait_mock
        assert fc._transfer_id == 0
        assert fc._pending_transfers == {}

    def test_next_id(self, controller):
        """Test getting next transfer ID."""
        fc, _, _ = controller

        id1 = fc._next_id()
        id2 = fc._next_id()
        id3 = fc._next_id()

        assert id1 == 1
        assert id2 == 2
        assert id3 == 3

    @pytest.mark.asyncio
    async def test_list_files_success(self, controller):
        """Test listing files successfully."""
        fc, send_mock, wait_mock = controller

        # Mock response
        wait_mock.return_value = {
            "dir": {
                "entries": [
                    {
                        "entry_type": 4,
                        "name": "file1.txt",
                        "is_hidden": False,
                        "size": 1024,
                        "modified_time": 1704067200
                    },
                    {
                        "entry_type": 0,
                        "name": "Documents",
                        "is_hidden": False,
                        "size": 0,
                        "modified_time": 1704067200
                    }
                ]
            }
        }

        entries = await fc.list_files("/home/user")

        assert len(entries) == 2
        assert entries[0].name == "file1.txt"
        assert entries[0].entry_type == FileType.FILE
        assert entries[0].size == 1024
        assert entries[1].name == "Documents"
        assert entries[1].entry_type == FileType.DIR

        send_mock.assert_called_once()
        wait_mock.assert_called_once()

    @pytest.mark.asyncio
    async def test_list_files_with_hidden(self, controller):
        """Test listing files with include_hidden flag."""
        fc, send_mock, wait_mock = controller

        wait_mock.return_value = {"dir": {"entries": []}}

        await fc.list_files("/home", include_hidden=True)

        # Verify the message included include_hidden flag
        call_args = send_mock.call_args[0][0]
        assert call_args["read_dir"]["include_hidden"] is True

    @pytest.mark.asyncio
    async def test_list_files_error(self, controller):
        """Test listing files with error response."""
        fc, send_mock, wait_mock = controller

        wait_mock.return_value = {"error": "Permission denied"}

        with pytest.raises(FileTransferError, match="Permission denied"):
            await fc.list_files("/root")

    @pytest.mark.asyncio
    async def test_create_directory_success(self, controller):
        """Test creating directory successfully."""
        fc, send_mock, wait_mock = controller

        wait_mock.return_value = {}

        await fc.create_directory("/home/user/newdir")

        send_mock.assert_called_once()
        call_args = send_mock.call_args[0][0]
        assert call_args["type"] == fc.MSG_TYPE_FILE_ACTION
        assert call_args["create"]["path"] == "/home/user/newdir"

    @pytest.mark.asyncio
    async def test_create_directory_error(self, controller):
        """Test creating directory with error."""
        fc, send_mock, wait_mock = controller

        wait_mock.return_value = {"error": "Already exists"}

        with pytest.raises(FileTransferError, match="Failed to create directory"):
            await fc.create_directory("/home/user/existing")

    @pytest.mark.asyncio
    async def test_remove_file_success(self, controller):
        """Test removing file successfully."""
        fc, send_mock, wait_mock = controller

        wait_mock.return_value = {}

        await fc.remove_file("/home/user/file.txt")

        send_mock.assert_called_once()
        call_args = send_mock.call_args[0][0]
        assert call_args["remove_file"]["path"] == "/home/user/file.txt"

    @pytest.mark.asyncio
    async def test_remove_file_error(self, controller):
        """Test removing file with error."""
        fc, send_mock, wait_mock = controller

        wait_mock.return_value = {"error": "File not found"}

        with pytest.raises(FileTransferError, match="Failed to remove file"):
            await fc.remove_file("/nonexistent.txt")

    @pytest.mark.asyncio
    async def test_remove_directory_success(self, controller):
        """Test removing directory successfully."""
        fc, send_mock, wait_mock = controller

        wait_mock.return_value = {}

        await fc.remove_directory("/home/user/olddir", recursive=True)

        send_mock.assert_called_once()
        call_args = send_mock.call_args[0][0]
        assert call_args["remove_dir"]["path"] == "/home/user/olddir"
        assert call_args["remove_dir"]["recursive"] is True

    @pytest.mark.asyncio
    async def test_remove_directory_error(self, controller):
        """Test removing directory with error."""
        fc, send_mock, wait_mock = controller

        wait_mock.return_value = {"error": "Directory not empty"}

        with pytest.raises(FileTransferError, match="Failed to remove directory"):
            await fc.remove_directory("/home/user/dir")

    @pytest.mark.asyncio
    async def test_send_file_success(self, controller):
        """Test sending file successfully."""
        fc, send_mock, wait_mock = controller

        # Create a temporary test file
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write("test content")
            temp_path = f.name

        try:
            # Mock responses
            wait_mock.side_effect = [
                {},  # Initial confirmation
                {}   # Completion
            ]

            await fc.send_file(temp_path, "/remote/path/test.txt")

            # Verify send was called
            assert send_mock.call_count >= 1
        finally:
            Path(temp_path).unlink()

    @pytest.mark.asyncio
    async def test_send_file_not_found(self, controller):
        """Test sending non-existent file."""
        fc, send_mock, wait_mock = controller

        with pytest.raises(FileNotFoundError, match="Local file not found"):
            await fc.send_file("/nonexistent/file.txt", "/remote/path")

    @pytest.mark.asyncio
    async def test_send_file_with_progress_callback(self, controller):
        """Test sending file with progress callback."""
        fc, send_mock, wait_mock = controller

        # Create a temporary test file
        with tempfile.NamedTemporaryFile(mode='wb', delete=False) as f:
            f.write(b"x" * 1024)  # 1KB file
            temp_path = f.name

        try:
            wait_mock.side_effect = [{}, {}]

            progress_calls = []

            def progress_callback(progress):
                progress_calls.append(progress)

            await fc.send_file(temp_path, "/remote/path", progress_callback=progress_callback)

            # Progress callback should have been called
            assert len(progress_calls) > 0
            assert all(isinstance(p, FileTransferProgress) for p in progress_calls)
        finally:
            Path(temp_path).unlink()

    @pytest.mark.asyncio
    async def test_send_file_transfer_error(self, controller):
        """Test sending file with transfer error."""
        fc, send_mock, wait_mock = controller

        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write("test")
            temp_path = f.name

        try:
            wait_mock.return_value = {"error": "Disk full"}

            with pytest.raises(FileTransferError, match="Send failed"):
                await fc.send_file(temp_path, "/remote/path")
        finally:
            Path(temp_path).unlink()

    @pytest.mark.asyncio
    async def test_receive_file_success(self, controller):
        """Test receiving file successfully."""
        fc, send_mock, wait_mock = controller

        with tempfile.TemporaryDirectory() as tmpdir:
            local_path = Path(tmpdir) / "received.txt"

            # Mock responses: block data then done
            wait_mock.side_effect = [
                {"block": {"data": "48656c6c6f", "file_num": 0, "file_size": 5}},  # "Hello"
                {"done": True}
            ]

            await fc.receive_file("/remote/file.txt", str(local_path))

            assert local_path.exists()
            with open(local_path, 'rb') as f:
                content = f.read()
                assert content == b"Hello"

    @pytest.mark.asyncio
    async def test_receive_file_creates_directory(self, controller):
        """Test receiving file creates parent directories."""
        fc, send_mock, wait_mock = controller

        with tempfile.TemporaryDirectory() as tmpdir:
            local_path = Path(tmpdir) / "nested" / "dir" / "file.txt"

            wait_mock.side_effect = [{"done": True}]

            await fc.receive_file("/remote/file.txt", str(local_path))

            assert local_path.parent.exists()

    @pytest.mark.asyncio
    async def test_receive_file_with_progress_callback(self, controller):
        """Test receiving file with progress callback."""
        fc, send_mock, wait_mock = controller

        with tempfile.TemporaryDirectory() as tmpdir:
            local_path = Path(tmpdir) / "file.txt"

            progress_calls = []

            def progress_callback(progress):
                progress_calls.append(progress)

            wait_mock.side_effect = [
                {"block": {"data": "48656c6c6f", "file_num": 0, "file_size": 5}},
                {"done": True}
            ]

            await fc.receive_file("/remote/file.txt", str(local_path), progress_callback=progress_callback)

            assert len(progress_calls) > 0

    @pytest.mark.asyncio
    async def test_receive_file_error(self, controller):
        """Test receiving file with error."""
        fc, send_mock, wait_mock = controller

        with tempfile.TemporaryDirectory() as tmpdir:
            local_path = Path(tmpdir) / "file.txt"

            wait_mock.return_value = {"error": "File not found"}

            with pytest.raises(FileTransferError, match="Receive failed"):
                await fc.receive_file("/remote/file.txt", str(local_path))

    @pytest.mark.asyncio
    async def test_execute_not_implemented(self, controller):
        """Test that execute raises NotImplementedError."""
        fc, send_mock, wait_mock = controller

        with pytest.raises(NotImplementedError, match="Direct file execution is not yet implemented"):
            await fc.execute("/path/to/script.sh")
