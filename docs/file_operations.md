# File Operations

The RustDesk client supports file operations on remote hosts through the `FileController`.

## Accessing the File Controller

Once connected to a remote host, access the file controller via the `file` property:

```python
async with RustDeskClient.connect(host="192.168.1.100", password="pass123") as client:
    # Use client.file for file operations
    entries = await client.file.list_files("/home/user/Documents")
```

## List Files

List files and directories in a remote path:

```python
entries = await client.file.list_files("/home/user/Documents")

for entry in entries:
    if entry.is_directory:
        print(f"[DIR]  {entry.name}")
    else:
        print(f"[FILE] {entry.name} ({entry.size} bytes)")
```

### Include Hidden Files

```python
entries = await client.file.list_files("/home/user", include_hidden=True)
```

### FileEntry Properties

Each `FileEntry` has the following properties:

| Property | Type | Description |
|----------|------|-------------|
| `name` | `str` | File or directory name |
| `entry_type` | `FileType` | Type of entry (DIR, FILE, etc.) |
| `is_directory` | `bool` | True if this is a directory |
| `is_file` | `bool` | True if this is a file |
| `is_hidden` | `bool` | True if the entry is hidden |
| `size` | `int` | Size in bytes (0 for directories) |
| `modified_time` | `int` | Unix timestamp of last modification |
| `modified_datetime` | `datetime` | Modification time as datetime object |

## Send Files

Send a local file to the remote host:

```python
# Simple file transfer
await client.file.send_file("./local_file.txt", "/home/user/remote_file.txt")
```

### Progress Callback

Track transfer progress with a callback:

```python
def progress_callback(progress):
    print(f"Progress: {progress.progress_percent:.1f}%")
    print(f"File: {progress.current_file}")
    print(f"Transferred: {progress.transferred_size} / {progress.total_size} bytes")

await client.file.send_file(
    "./large_file.zip",
    "/home/user/large_file.zip",
    progress_callback=progress_callback
)
```

### FileTransferProgress Properties

| Property | Type | Description |
|----------|------|-------------|
| `file_num` | `int` | Current file number (0-indexed) |
| `total_files` | `int` | Total number of files in transfer |
| `transferred_size` | `int` | Bytes transferred so far |
| `total_size` | `int` | Total bytes to transfer |
| `current_file` | `str` | Name of current file |
| `progress_percent` | `float` | Progress as percentage (0-100) |

## Receive Files

Download a file from the remote host:

```python
await client.file.receive_file("/home/user/remote_file.txt", "./local_file.txt")
```

### With Progress Tracking

```python
def progress_callback(progress):
    print(f"Downloading: {progress.progress_percent:.1f}%")

await client.file.receive_file(
    "/home/user/large_file.zip",
    "./large_file.zip",
    progress_callback=progress_callback
)
```

## Directory Operations

### Create Directory

```python
await client.file.create_directory("/home/user/new_directory")
```

### Remove File

```python
await client.file.remove_file("/home/user/unwanted_file.txt")
```

### Remove Directory

```python
# Remove empty directory
await client.file.remove_directory("/home/user/empty_dir")

# Remove directory recursively (with contents)
await client.file.remove_directory("/home/user/dir_with_files", recursive=True)
```

## Error Handling

All file operations can raise `FileTransferError` on failure:

```python
from rustdesk_client.file import FileTransferError

try:
    entries = await client.file.list_files("/root")
except FileTransferError as e:
    print(f"Failed to list files: {e.message}")
    if e.file_num > 0:
        print(f"Error on file number: {e.file_num}")
```

## Complete Example

```python
import asyncio
from rustdesk_client import RustDeskClient

async def file_transfer_example():
    async with RustDeskClient.connect(
        host="192.168.1.100",
        password="password123"
    ) as client:
        # List files in Documents
        print("Remote files:")
        entries = await client.file.list_files("/home/user/Documents")
        for entry in entries:
            print(f"  {entry.name} - {'DIR' if entry.is_directory else 'FILE'}")

        # Send a file
        print("\nSending file...")
        await client.file.send_file(
            "./test.txt",
            "/home/user/Documents/test.txt"
        )
        print("File sent successfully!")

        # Receive a file
        print("\nReceiving file...")
        await client.file.receive_file(
            "/home/user/Documents/result.txt",
            "./result.txt"
        )
        print("File received successfully!")

asyncio.run(file_transfer_example())
```

## Limitations

- File execute functionality (`file.execute()`) is not yet implemented. Use keyboard shortcuts or terminal commands for remote file execution.
- Large file transfers may take significant time depending on network conditions.
- Some operations may require appropriate permissions on the remote host.
