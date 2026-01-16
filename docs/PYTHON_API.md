# Python API Documentation

Complete reference for using the RustDesk Python client library.

## Installation

```bash
pip install rustdesk-client
```

Or from source:

```bash
git clone https://github.com/yourusername/rustdesk-client.git
cd rustdesk-client
pip install -e .
```

## Quick Start

```python
import asyncio
from rustdesk_client import RustDeskIDClient

async def main():
    async with await RustDeskIDClient.connect(
        peer_id="1900048422",
        password="your_password",
        rendezvous_server="rustdesk.yourserver.com"
    ) as client:
        await client.mouse.move_to(500, 300)
        await client.keyboard.type("Hello!")

asyncio.run(main())
```

---

## Connection Classes

### RustDeskIDClient

The recommended client for connecting to RustDesk peers using their ID.

#### `RustDeskIDClient.connect()`

```python
@classmethod
async def connect(
    peer_id: str,
    password: str,
    rendezvous_server: str = "rs-ny.rustdesk.com",
    rendezvous_port: int = 21116,
    licence_key: str = ""
) -> RustDeskIDClient
```

**Parameters:**
- `peer_id`: Target peer ID (e.g., "1900048422")
- `password`: Connection password
- `rendezvous_server`: Rendezvous/relay server hostname
- `rendezvous_port`: Rendezvous server port (default: 21116)
- `licence_key`: Server licence key for private servers

**Example:**

```python
# Public server
client = await RustDeskIDClient.connect(
    peer_id="1900048422",
    password="secret123"
)

# Private server with licence key
client = await RustDeskIDClient.connect(
    peer_id="1900048422",
    password="secret123",
    rendezvous_server="rustdesk.mycompany.com",
    licence_key="ABCD1234..."
)
```

#### Properties

- `is_authenticated` (bool): True if connection is authenticated
- `mouse` (MouseController): Mouse control interface
- `keyboard` (KeyboardController): Keyboard input interface
- `screen` (ScreenCapture): Screen capture interface
- `file` (FileController): File operations interface

#### Methods

```python
async def close() -> None
```
Close the connection.

```python
async def capture_screen(
    display_idx: int = -1,
    width: int = 0,
    height: int = 0,
    quality: int = -1
) -> bytes
```
Capture screen as raw image bytes.

---

### RustDeskClient

Direct IP-based connection client, primarily for testing with local networks.

#### `RustDeskClient.connect()`

```python
@classmethod
async def connect(
    host: str,
    password: str,
    port: int = 21114
) -> RustDeskClient
```

**Parameters:**
- `host`: IP address or hostname
- `password`: Connection password
- `port`: Port number (default: 21114)

**Example:**

```python
async with await RustDeskClient.connect(
    host="192.168.1.100",
    password="password123"
) as client:
    await client.mouse.left_click()
```

---

## Controllers

### MouseController

Access via `client.mouse`.

#### Movement

```python
async def move_to(x: int, y: int) -> None
```
Move cursor to absolute position.

```python
async def move_relative(dx: int, dy: int) -> None
```
Move cursor relative to current position.

```python
def get_position() -> tuple[int, int]
```
Get current cursor position.

#### Clicking

```python
async def click(
    button: MouseButton = MouseButton.LEFT,
    count: int = 1
) -> None
```
Click a button one or more times.

```python
async def left_click() -> None
async def right_click() -> None
async def middle_click() -> None
```
Convenience methods for single clicks.

```python
async def double_click(button: MouseButton = MouseButton.LEFT) -> None
```
Double-click a button.

#### Press/Release

```python
async def press(button: MouseButton = MouseButton.LEFT) -> None
async def release(button: MouseButton = MouseButton.LEFT) -> None
async def release_all() -> None
```
For drag operations or holding buttons.

#### Scrolling

```python
async def scroll(delta: int) -> None
```
Scroll wheel (positive = up, negative = down).

```python
async def scroll_up(amount: int = 1) -> None
async def scroll_down(amount: int = 1) -> None
```
Convenience scroll methods.

#### Example

```python
async with await RustDeskIDClient.connect(...) as client:
    # Move and click
    await client.mouse.move_to(100, 200)
    await client.mouse.left_click()

    # Double-click
    await client.mouse.double_click()

    # Right-click context menu
    await client.mouse.right_click()

    # Drag operation
    await client.mouse.move_to(100, 100)
    await client.mouse.press()
    await client.mouse.move_to(300, 300)
    await client.mouse.release()

    # Scroll
    await client.mouse.scroll_down(3)
```

---

### KeyboardController

Access via `client.keyboard`.

#### Typing

```python
async def type(text: str, delay: float = 0.01) -> None
```
Type a string of text with optional delay between keystrokes.

#### Key Operations

```python
async def press(key: str) -> None
async def release(key: str) -> None
async def click(key: str) -> None
```
Press, release, or click (press+release) a single key.

```python
async def release_all() -> None
```
Release all currently pressed keys.

#### Hotkeys

```python
async def hotkey(*keys: str) -> None
```
Press a combination of keys using positional arguments.

```python
async def hotkey_string(keys: str) -> None
```
Press a combination using a string format (e.g., "Ctrl+Shift+M").

**Supported key aliases for hotkey_string:**

| Alias | Key |
|-------|-----|
| `Ctrl`, `Control` | Control |
| `Alt`, `Option` | Alt |
| `Shift` | Shift |
| `Cmd`, `Meta`, `Win` | Meta |
| `Esc` | Escape |
| `Del` | Delete |
| `Ins` | Insert |
| `PgUp`, `PgDn` | Page Up/Down |
| `Tab`, `Enter`, `Space` | Tab, Enter, Space |
| `Backspace`, `bspc` | Backspace |
| `F1`-`F12` | Function keys |
| `Up`, `Down`, `Left`, `Right` | Arrow keys |

#### Example

```python
async with await RustDeskIDClient.connect(...) as client:
    # Type text
    await client.keyboard.type("Hello, World!")

    # Press Enter
    await client.keyboard.click("Return")

    # Hotkey using positional args
    await client.keyboard.hotkey("Control", "c")

    # Hotkey using string format
    await client.keyboard.hotkey_string("Ctrl+V")
    await client.keyboard.hotkey_string("Alt+F4")
    await client.keyboard.hotkey_string("Ctrl+Shift+T")

    # Hold shift while typing
    await client.keyboard.press("Shift")
    await client.keyboard.type("hello")  # Types "HELLO"
    await client.keyboard.release("Shift")
```

---

### ScreenCapture

Access via `client.screen`.

#### Capture Methods

```python
async def capture(
    display_idx: int = -1,
    width: int = 0,
    height: int = 0,
    quality: int = -1
) -> bytes
```
Capture screen as raw bytes.

```python
async def capture_as_image(
    display_idx: int = -1,
    width: int = 0,
    height: int = 0,
    quality: int = -1
) -> PIL.Image.Image
```
Capture screen as PIL Image object.

```python
async def capture_to_file(
    filename: str,
    display_idx: int = -1,
    width: int = 0,
    height: int = 0,
    quality: int = -1
) -> None
```
Capture and save directly to file.

**Parameters:**
- `display_idx`: Display index (-1 for primary, 0, 1, 2... for specific)
- `width`: Requested width (0 for original resolution)
- `height`: Requested height (0 for original resolution)
- `quality`: JPEG quality 0-100 (-1 for default)

#### Display Information

```python
def get_display_count() -> int
```
Get number of available displays.

#### Example

```python
async with await RustDeskIDClient.connect(...) as client:
    # Capture as PIL Image
    img = await client.screen.capture_as_image()
    img.save("screenshot.png")

    # Capture at specific resolution
    img = await client.screen.capture_as_image(width=1920, height=1080)

    # Capture secondary display
    img = await client.screen.capture_as_image(display_idx=1)

    # Direct to file
    await client.screen.capture_to_file("capture.jpg", quality=90)
```

---

### FileController

Access via `client.file`.

#### List Files

```python
async def list_files(
    path: str,
    include_hidden: bool = False
) -> list[FileEntry]
```

**FileEntry properties:**
- `name` (str): File or directory name
- `entry_type` (FileType): Type of entry
- `is_directory` (bool): True if directory
- `is_file` (bool): True if file
- `is_hidden` (bool): True if hidden
- `size` (int): Size in bytes
- `modified_time` (int): Unix timestamp
- `modified_datetime` (datetime): As datetime object

#### Transfer Files

```python
async def send_file(
    local_path: str,
    remote_path: str,
    progress_callback: Callable[[FileTransferProgress], None] = None
) -> None
```
Upload a file to the remote host.

```python
async def receive_file(
    remote_path: str,
    local_path: str,
    progress_callback: Callable[[FileTransferProgress], None] = None
) -> None
```
Download a file from the remote host.

**FileTransferProgress properties:**
- `file_num` (int): Current file number
- `total_files` (int): Total files
- `transferred_size` (int): Bytes transferred
- `total_size` (int): Total bytes
- `current_file` (str): Current file name
- `progress_percent` (float): Progress 0-100

#### Directory Operations

```python
async def create_directory(path: str) -> None
async def remove_file(path: str) -> None
async def remove_directory(path: str, recursive: bool = False) -> None
```

#### Example

```python
async with await RustDeskIDClient.connect(...) as client:
    # List files
    entries = await client.file.list_files("/home/user/Documents")
    for entry in entries:
        print(f"{entry.name}: {'DIR' if entry.is_directory else f'{entry.size} bytes'}")

    # Upload with progress
    def on_progress(p):
        print(f"Progress: {p.progress_percent:.1f}%")

    await client.file.send_file(
        "./local_file.txt",
        "/home/user/remote_file.txt",
        progress_callback=on_progress
    )

    # Download
    await client.file.receive_file(
        "/home/user/document.pdf",
        "./downloaded.pdf"
    )

    # Create directory
    await client.file.create_directory("/home/user/new_folder")

    # Remove files
    await client.file.remove_file("/home/user/unwanted.txt")
    await client.file.remove_directory("/home/user/old_folder", recursive=True)
```

---

## Protocol Enums

### MouseButton

```python
from rustdesk_client import MouseButton

MouseButton.LEFT
MouseButton.RIGHT
MouseButton.MIDDLE
MouseButton.BACK
MouseButton.FORWARD
```

### MouseEventType

```python
from rustdesk_client import MouseEventType

MouseEventType.MOVE
MouseEventType.DOWN
MouseEventType.UP
MouseEventType.WHEEL
```

### ControlKey

```python
from rustdesk_client import ControlKey

ControlKey.Alt
ControlKey.Control
ControlKey.Shift
ControlKey.Meta
ControlKey.Return
ControlKey.Escape
ControlKey.Tab
ControlKey.Space
ControlKey.Backspace
ControlKey.Delete
ControlKey.Insert
ControlKey.Home
ControlKey.End
ControlKey.PageUp
ControlKey.PageDown
ControlKey.UpArrow
ControlKey.DownArrow
ControlKey.LeftArrow
ControlKey.RightArrow
ControlKey.F1 ... ControlKey.F12
```

---

## Error Handling

```python
from rustdesk_client.file import FileTransferError

try:
    async with await RustDeskIDClient.connect(...) as client:
        await client.file.send_file("local.txt", "/root/file.txt")
except ConnectionError as e:
    print(f"Connection failed: {e}")
except PermissionError as e:
    print(f"Authentication failed: {e}")
except FileTransferError as e:
    print(f"File operation failed: {e.message}")
except Exception as e:
    print(f"Unexpected error: {e}")
```

---

## Complete Example

```python
import asyncio
from rustdesk_client import RustDeskIDClient

async def remote_desktop_automation():
    """Complete example demonstrating all features."""

    async with await RustDeskIDClient.connect(
        peer_id="1900048422",
        password="your_password",
        rendezvous_server="rustdesk.yourserver.com"
    ) as client:

        # Take initial screenshot
        img = await client.screen.capture_as_image()
        img.save("before.png")

        # Open Notepad (Windows) or gedit (Linux)
        await client.keyboard.hotkey_string("Meta+r")  # Windows Run
        await asyncio.sleep(0.5)
        await client.keyboard.type("notepad")
        await client.keyboard.click("Return")
        await asyncio.sleep(1)

        # Type some text
        await client.keyboard.type("Hello from RustDesk Python Client!\n")
        await client.keyboard.type("This is automated input.")

        # Save the file
        await client.keyboard.hotkey_string("Ctrl+S")
        await asyncio.sleep(0.5)
        await client.keyboard.type("test_file.txt")
        await client.keyboard.click("Return")

        # Take final screenshot
        img = await client.screen.capture_as_image()
        img.save("after.png")

        # List files on remote
        entries = await client.file.list_files("/home/user/Documents")
        print("Remote files:")
        for entry in entries:
            print(f"  - {entry.name}")

        # Download a file
        await client.file.receive_file(
            "/home/user/Documents/report.pdf",
            "./downloaded_report.pdf"
        )

if __name__ == "__main__":
    asyncio.run(remote_desktop_automation())
```

---

## Best Practices

1. **Always use context manager**: Ensures proper connection cleanup
2. **Add delays for UI operations**: Use `await asyncio.sleep()` after UI actions
3. **Check authentication**: Verify `client.is_authenticated` before operations
4. **Handle errors gracefully**: Wrap operations in try/except blocks
5. **Use hotkey_string for readability**: Prefer "Ctrl+C" over hotkey("Control", "c")
6. **Optimize screen captures**: Use appropriate resolution for your needs
