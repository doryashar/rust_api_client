"""File transfer controller for RustDesk remote file operations.

Provides methods for sending, receiving, listing, and executing files
on a remote RustDesk host.
"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from enum import IntEnum
from pathlib import Path
from typing import Optional, Callable, List

logger = logging.getLogger(__name__)


class FileType(IntEnum):
    """File entry types as defined in RustDesk protobuf."""

    DIR = 0
    DIR_LINK = 2
    DIR_DRIVE = 3
    FILE = 4
    FILE_LINK = 5


@dataclass
class FileEntry:
    """Represents a file or directory entry from the remote host.
    Attributes:
        entry_type: Type of entry (file, directory, etc.)
        name: Name of the file/directory
        is_hidden: Whether the entry is hidden
        size: Size in bytes (0 for directories)
        modified_time: Last modified time as timestamp
    """

    entry_type: FileType
    name: str
    is_hidden: bool
    size: int
    modified_time: int

    @property
    def is_directory(self) -> bool:
        """Check if this entry is a directory."""
        return self.entry_type in (FileType.DIR, FileType.DIR_LINK, FileType.DIR_DRIVE)

    @property
    def is_file(self) -> bool:
        """Check if this entry is a file."""
        return self.entry_type in (FileType.FILE, FileType.FILE_LINK)

    @property
    def modified_datetime(self) -> datetime:
        """Get the modification time as a datetime object."""
        return datetime.fromtimestamp(self.modified_time)


@dataclass
class FileTransferProgress:
    """Progress information for an ongoing file transfer.
    Attributes:
        file_num: Current file number being transferred
        total_files: Total number of files
        transferred_size: Bytes transferred so far
        total_size: Total bytes to transfer
        current_file: Name of the current file being transferred
    """

    file_num: int
    total_files: int
    transferred_size: int
    total_size: int
    current_file: str

    @property
    def progress_percent(self) -> float:
        """Calculate progress as a percentage."""
        if self.total_size == 0:
            return 0.0
        return (self.transferred_size / self.total_size) * 100.0


class FileTransferError(Exception):
    """Exception raised when a file transfer operation fails."""

    def __init__(self, message: str, file_num: int = 0):
        self.message = message
        self.file_num = file_num
        super().__init__(message)


class FileController:
    """Controller for file operations on a RustDesk host.
    This class provides methods to list, send, receive, and execute
    files on the remote host.
    Example:
        >>> # List files in a directory
        >>> entries = await client.file.list_files("/home/user/Documents")
        >>> for entry in entries:
        ...     print(f"{entry.name} ({'DIR' if entry.is_directory else 'FILE'})")
        ...
        >>> # Send a file to remote
        >>> await client.file.send_file("./local_file.txt", "/home/user/remote_file.txt")
        ...
        >>> # Receive a file from remote
        >>> await client.file.receive_file("/home/user/remote_file.txt", "./local_file.txt")
        ...
        >>> # Execute a file
        >>> await client.file.execute("/home/user/script.sh")
    """

    MSG_TYPE_FILE_ACTION = 40
    MSG_TYPE_FILE_RESPONSE = 41

    def __init__(
        self,
        send_callback: Callable,
        wait_for_response: Callable,
    ):
        """Initialize the file controller.
        Args:
            send_callback: Async function to send file action messages.
                          Should accept a message dictionary.
            wait_for_response: Async function to wait for responses.
                             Should accept a message ID and timeout.
        """
        self._send = send_callback
        self._wait = wait_for_response
        self._transfer_id = 0
        self._pending_transfers: dict[int, dict] = {}
        self._active_sends: dict[int, dict] = {}
        self._active_receives: dict[int, dict] = {}

    def _next_id(self) -> int:
        """Get the next transfer ID.
        Returns:
            New unique transfer ID
        """
        self._transfer_id += 1
        return self._transfer_id

    async def list_files(
        self,
        path: str = "/",
        include_hidden: bool = False,
    ) -> List[FileEntry]:
        """List files and directories in a remote path.
        Args:
            path: Remote path to list (default: "/")
            include_hidden: Whether to include hidden files
        Returns:
            List of FileEntry objects
        Raises:
            ConnectionError: If not connected
            FileTransferError: If the operation fails
        """
        message = {
            "type": self.MSG_TYPE_FILE_ACTION,
            "id": self._next_id(),
            "read_dir": {
                "path": path,
                "include_hidden": include_hidden,
            },
        }
        await self._send(message)
        response = await self._wait(message["id"], timeout=30.0)
        if response.get("error"):
            raise FileTransferError(response.get("error", "Unknown error"))
        dir_info = response.get("dir", {})
        entries = []
        for entry_data in dir_info.get("entries", []):
            entry = FileEntry(
                entry_type=FileType(entry_data.get("entry_type", 0)),
                name=entry_data.get("name", ""),
                is_hidden=entry_data.get("is_hidden", False),
                size=entry_data.get("size", 0),
                modified_time=entry_data.get("modified_time", 0),
            )
            entries.append(entry)
        return entries

    async def create_directory(self, path: str) -> None:
        """Create a directory on the remote host.
        Args:
            path: Remote directory path to create
        Raises:
            ConnectionError: If not connected
            FileTransferError: If the operation fails
        """
        message = {
            "type": self.MSG_TYPE_FILE_ACTION,
            "id": self._next_id(),
            "create": {
                "id": 0,
                "path": path,
            },
        }
        await self._send(message)
        response = await self._wait(message["id"], timeout=30.0)
        if response.get("error"):
            raise FileTransferError(
                f"Failed to create directory: {response.get('error')}"
            )

    async def remove_file(self, path: str, file_num: int = 0) -> None:
        """Remove a file from the remote host.
        Args:
            path: Remote file path to remove
            file_num: File number (for multi-file transfers)
        Raises:
            ConnectionError: If not connected
            FileTransferError: If the operation fails
        """
        message = {
            "type": self.MSG_TYPE_FILE_ACTION,
            "id": self._next_id(),
            "remove_file": {
                "id": 0,
                "path": path,
                "file_num": file_num,
            },
        }
        await self._send(message)
        response = await self._wait(message["id"], timeout=30.0)
        if response.get("error"):
            raise FileTransferError(
                f"Failed to remove file: {response.get('error')}",
                file_num=file_num,
            )

    async def remove_directory(self, path: str, recursive: bool = False) -> None:
        """Remove a directory from the remote host.
        Args:
            path: Remote directory path to remove
            recursive: Whether to remove recursively
        Raises:
            ConnectionError: If not connected
            FileTransferError: If the operation fails
        """
        message = {
            "type": self.MSG_TYPE_FILE_ACTION,
            "id": self._next_id(),
            "remove_dir": {
                "id": 0,
                "path": path,
                "recursive": recursive,
            },
        }
        await self._send(message)
        response = await self._wait(message["id"], timeout=60.0)
        if response.get("error"):
            raise FileTransferError(
                f"Failed to remove directory: {response.get('error')}"
            )

    async def rename_file(self, path: str, new_name: str) -> None:
        """Rename a file on the remote host.
        Args:
            path: Full path to the file to rename
            new_name: New name for the file
        Raises:
            ConnectionError: If not connected
            FileTransferError: If the operation fails
        """
        message = {
            "type": self.MSG_TYPE_FILE_ACTION,
            "id": self._next_id(),
            "rename": {
                "id": 0,
                "path": path,
                "new_name": new_name,
            },
        }
        await self._send(message)
        response = await self._wait(message["id"], timeout=30.0)
        if response.get("error"):
            raise FileTransferError(f"Failed to rename file: {response.get('error')}")

    async def cancel_transfer(self, transfer_id: int) -> None:
        """Cancel an ongoing file transfer.
        Args:
            transfer_id: ID of the transfer to cancel
        Raises:
            ConnectionError: If not connected
        """
        message = {
            "type": self.MSG_TYPE_FILE_ACTION,
            "id": self._next_id(),
            "cancel": {
                "id": transfer_id,
            },
        }
        await self._send(message)
        if transfer_id in self._active_sends:
            del self._active_sends[transfer_id]
        if transfer_id in self._active_receives:
            del self._active_receives[transfer_id]
        if transfer_id in self._pending_transfers:
            del self._pending_transfers[transfer_id]

    async def send_file(
        self,
        local_path: str,
        remote_path: str,
        include_hidden: bool = False,
        progress_callback: Optional[Callable[[FileTransferProgress], None]] = None,
    ) -> None:
        """Send a file to the remote host.
        Args:
            local_path: Local file path to send
            remote_path: Remote destination path
            include_hidden: Whether to include hidden files (for directories)
            progress_callback: Optional callback for progress updates
        Raises:
            ConnectionError: If not connected
            FileTransferError: If the operation fails
            FileNotFoundError: If local file doesn't exist
        """
        local_file = Path(local_path)
        if not local_file.exists():
            raise FileNotFoundError(f"Local file not found: {local_path}")
        file_size = local_file.stat().st_size
        transfer_id = self._next_id()
        self._active_sends[transfer_id] = {
            "local_path": local_path,
            "remote_path": remote_path,
            "file_size": file_size,
            "transferred": 0,
        }
        message = {
            "type": self.MSG_TYPE_FILE_ACTION,
            "id": transfer_id,
            "send": {
                "id": transfer_id,
                "path": remote_path,
                "include_hidden": include_hidden,
                "file_num": 0,
                "file_type": 0,
            },
        }
        await self._send(message)
        response = await self._wait(transfer_id, timeout=30.0)
        if response.get("error"):
            raise FileTransferError(f"Send failed: {response.get('error')}")
        if response.get("digest"):
            digest = response["digest"]
            is_identical = digest.get("is_identical", False)
            if is_identical:
                logger.info(f"File already exists and is identical, skipping transfer")
                if progress_callback:
                    progress = FileTransferProgress(
                        file_num=0,
                        total_files=1,
                        transferred_size=file_size,
                        total_size=file_size,
                        current_file=local_file.name,
                    )
                    progress_callback(progress)
                return
            resume_offset = digest.get("transferred_size", 0)
        else:
            resume_offset = 0
        self._active_sends[transfer_id]["resume_offset"] = resume_offset
        chunk_size = 64 * 1024
        transferred = resume_offset
        with open(local_file, "rb") as f:
            f.seek(resume_offset)
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                chunk_offset = f.tell()
                chunk_message = {
                    "type": self.MSG_TYPE_FILE_ACTION,
                    "id": self._next_id(),
                    "send_confirm": {
                        "id": transfer_id,
                        "file_num": 0,
                        "offset_blk": chunk_offset,
                    },
                }
                await self._send(chunk_message)
                self._active_sends[transfer_id]["transferred"] = chunk_offset + len(
                    chunk
                )
                if progress_callback:
                    progress = FileTransferProgress(
                        file_num=0,
                        total_files=1,
                        transferred_size=chunk_offset + len(chunk),
                        total_size=file_size,
                        current_file=local_file.name,
                    )
                    progress_callback(progress)
                await asyncio.sleep(0.001)
        done_message = {
            "type": self.MSG_TYPE_FILE_ACTION,
            "id": self._next_id(),
            "send_confirm": {
                "id": transfer_id,
                "file_num": 0,
                "offset_blk": -1,
            },
        }
        await self._send(done_message)
        final_response = await self._wait(transfer_id, timeout=60.0)
        if final_response.get("error"):
            raise FileTransferError(f"Transfer failed: {final_response.get('error')}")
        if final_response.get("done"):
            logger.info(f"File sent successfully: {local_path} -> {remote_path}")
        del self._active_sends[transfer_id]

    async def receive_file(
        self,
        remote_path: str,
        local_path: str,
        progress_callback: Optional[Callable[[FileTransferProgress], None]] = None,
    ) -> None:
        """Receive a file from the remote host.
        Args:
            remote_path: Remote file path to receive
            local_path: Local destination path
            progress_callback: Optional callback for progress updates
        Raises:
            ConnectionError: If not connected
            FileTransferError: If the operation fails
        """
        transfer_id = self._next_id()
        local_file = Path(local_path)
        local_file.parent.mkdir(parents=True, exist_ok=True)
        self._active_receives[transfer_id] = {
            "remote_path": remote_path,
            "local_path": local_path,
            "received_size": 0,
        }
        message = {
            "type": self.MSG_TYPE_FILE_ACTION,
            "id": transfer_id,
            "receive": {
                "id": transfer_id,
                "path": str(local_file.parent),
                "files": [
                    {
                        "entry_type": FileType.FILE,
                        "name": local_file.name,
                        "is_hidden": False,
                        "size": 0,
                        "modified_time": 0,
                    }
                ],
                "file_num": 0,
                "total_size": 0,
            },
        }
        await self._send(message)
        digest_response = await self._wait(transfer_id, timeout=30.0)
        if digest_response.get("error"):
            raise FileTransferError(f"Receive failed: {digest_response.get('error')}")
        file_size = 0
        if digest_response.get("digest"):
            digest = digest_response["digest"]
            file_size = digest.get("file_size", 0)
            self._active_receives[transfer_id]["file_size"] = file_size
        with open(local_file, "wb") as f:
            while True:
                block_response = await self._wait(transfer_id, timeout=30.0)
                if block_response.get("done"):
                    break
                if block_response.get("error"):
                    raise FileTransferError(
                        f"Receive failed: {block_response.get('error')}"
                    )
                if block_response.get("block"):
                    block = block_response["block"]
                    data = block.get("data", b"")
                    if data:
                        f.write(bytes.fromhex(data) if isinstance(data, str) else data)
                        received_size = len(data)
                        self._active_receives[transfer_id]["received_size"] = (
                            received_size
                        )
                        if progress_callback:
                            progress = FileTransferProgress(
                                file_num=block.get("file_num", 0),
                                total_files=1,
                                transferred_size=received_size,
                                total_size=file_size,
                                current_file=local_file.name,
                            )
                            progress_callback(progress)
        logger.info(f"File received successfully: {remote_path} -> {local_path}")
        del self._active_receives[transfer_id]

    async def execute(self, file_path: str) -> None:
        """Execute a file on the remote host.
        Note: File execution on remote hosts is typically done
        through the terminal or by sending appropriate keyboard shortcuts.
        This is a platform-specific operation and may require different
        approaches depending on the remote OS.
        For Windows, we could send Win+R, then type the path and Enter
        For Linux/Mac, similar approaches or terminal commands
        This is a simplified implementation that would need to be
        expanded based on the specific requirements and remote OS
        """
        raise NotImplementedError(
            "Direct file execution is not yet implemented. "
            "Use terminal commands or keyboard shortcuts for execution."
        )
