# RustDesk Python Client

A Python client library for controlling RustDesk remote desktop hosts. This library provides both a **Python API** for programmatic control and an **MCP (Model Context Protocol) Server** for AI assistant integration.

## Features

- **ID-Based Connection**: Connect to peers using RustDesk ID and password
- **Direct IP Connection**: Connect directly via IP address for testing/local networks
- **Mouse Control**: Move, click, hold, release, and scroll
- **Keyboard Input**: Send keystrokes, type text, use hotkeys, and send key sequences
- **Screen Capture**: Capture screenshots from remote displays with format/quality control
- **File Operations**: List, send, receive files and manage directories
- **Async API**: Built on asyncio for efficient concurrent operations
- **MCP Server**: Full integration with AI assistants via Model Context Protocol

## Installation

```bash
pip install rustdesk-client
```

Or install from source:

```bash
git clone https://github.com/yourusername/rustdesk-client.git
cd rustdesk-client
pip install -e .
```

### With MCP Server Support

```bash
# From PyPI
pip install rustdesk-client[mcp]

# From source
pip install -e ".[mcp]"
```

### With All Development Dependencies

```bash
pip install -e ".[all]"
```

### Dependencies

**Core:**
- Python 3.10+
- protobuf >= 4.25.0
- websockets >= 12.0
- Pillow >= 10.0.0
- PyNaCl >= 1.6.0

**MCP Server (optional):**
- mcp >= 1.0.0

---

## Usage

### Option 1: Python API

Use the library directly in your Python code for full programmatic control.

#### Connect by Peer ID (Recommended)

```python
import asyncio
from rustdesk_client import RustDeskIDClient

async def main():
    async with await RustDeskIDClient.connect(
        peer_id="1900048422",
        password="your_password",
        rendezvous_server="rustdesk.yourserver.com"  # Or use default public servers
    ) as client:
        # Mouse control
        await client.mouse.move_to(500, 300)
        await client.mouse.left_click()

        # Keyboard input
        await client.keyboard.type("Hello, World!")
        await client.keyboard.hotkey_string("Ctrl+S")  # Save

        # Screen capture
        img = await client.screen.capture_as_image()
        img.save("screenshot.png")

        # File operations
        entries = await client.file.list_files("/home/user/Documents")
        await client.file.send_file("./local.txt", "/home/user/remote.txt")

asyncio.run(main())
```

#### Connect by Direct IP (For Testing)

```python
import asyncio
from rustdesk_client import RustDeskClient

async def main():
    async with await RustDeskClient.connect(
        host="192.168.1.100",
        password="your_password"
    ) as client:
        # All the same operations are available
        await client.mouse.move_to(500, 300)
        await client.keyboard.type("Hello!")
        img = await client.screen.capture_as_image()
        img.save("screenshot.png")

asyncio.run(main())
```

See [Python API Documentation](./docs/PYTHON_API.md) for complete API reference.

---

### Option 2: MCP Server (For AI Assistants)

The MCP server exposes all RustDesk functionality as tools that AI assistants can use.

#### Quick Start with Docker

```bash
# Build and run the MCP server
./run_mcp_docker.sh
```

The server runs on `http://localhost:8000` by default.

#### Running Directly

```bash
# Install MCP dependencies
pip install mcp

# Run the server
python -m rustdesk_client.mcp.server
```

#### Configure in Claude Desktop

Add to your Claude Desktop configuration:

**Linux:** `~/.config/claude/claude_desktop_config.json`
**macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "rustdesk": {
      "command": "python",
      "args": ["-m", "rustdesk_client.mcp.server"],
      "env": {
        "MCP_HOST": "0.0.0.0",
        "MCP_PORT": "8000"
      }
    }
  }
}
```

#### Configure in Claude Code

Add to your Claude Code MCP settings (`~/.claude/settings.json`):

```json
{
  "mcpServers": {
    "rustdesk": {
      "command": "python",
      "args": ["-m", "rustdesk_client.mcp.server"]
    }
  }
}
```

#### Available MCP Tools

**Connection Management:**
- `connect_by_ip` - Connect via IP address
- `connect_by_id` - Connect via peer ID and rendezvous server
- `disconnect` - Disconnect current session
- `connection_status` - Check connection state
- `check_peer_online` - Verify peer availability

**Mouse Control:**
- `mouse_move_to`, `mouse_move_relative` - Position cursor
- `mouse_click`, `mouse_left_click`, `mouse_right_click`, `mouse_middle_click` - Click buttons
- `mouse_press`, `mouse_release`, `mouse_release_all` - Button state control
- `mouse_scroll`, `mouse_scroll_up`, `mouse_scroll_down` - Scrolling
- `mouse_get_position` - Get current cursor position

**Keyboard Input:**
- `keyboard_type` - Type text strings
- `keyboard_press`, `keyboard_release`, `keyboard_click` - Individual key control
- `keyboard_hotkey`, `keyboard_hotkey_string` - Key combinations (e.g., "Ctrl+C")
- `keyboard_press_enter`, `keyboard_press_tab`, `keyboard_press_escape`, etc. - Special keys
- `keyboard_arrow_up/down/left/right` - Arrow keys
- `keyboard_copy`, `keyboard_paste`, `keyboard_cut`, `keyboard_select_all` - Clipboard shortcuts

**Screen Capture:**
- `screen_capture` - Return screenshot as base64
- `screen_capture_to_file` - Save screenshot to file
- `screen_get_display_count` - Get number of displays

**File Operations:**
- `file_list_files` - List directory contents
- `file_send_file` - Upload file to remote
- `file_receive_file` - Download file from remote
- `file_create_directory` - Create directory
- `file_remove_file`, `file_remove_directory` - Delete files/directories

See [MCP Server Documentation](./docs/MCP_SERVER.md) for complete reference.

---

## Documentation

Full documentation is available in the [docs](./docs) directory:

### Core Documentation
- [Python API](./docs/PYTHON_API.md) - Complete Python API reference
- [MCP Server](./docs/MCP_SERVER.md) - MCP server setup and tools reference
- [ID-Based Connection](./docs/id_based_connection.md) - Connect using peer ID and password

### Feature Guides
- [Mouse Control](./docs/mouse_control.md) - Mouse control operations
- [Keyboard Input](./docs/keyboard_input.md) - Keyboard input and typing
- [Keyboard Sequences](./docs/keyboard_sequences.md) - Hotkey string format and shortcuts
- [Screen Capture](./docs/screen_capture.md) - Screenshot capture options
- [File Operations](./docs/file_operations.md) - File transfer and directory operations

### Technical Reference
- [Protocol](./docs/protocol.md) - RustDesk protocol implementation details
- [License Key Setup](./docs/LICENSE_KEY_SETUP.md) - Private server configuration
- [Relay Connection](./docs/RELAY_CONNECTION.md) - Relay server connection details
- [Private Server Setup](./docs/private_server_screenshot.md) - Private server configuration

---

## Development

### Running Tests

```bash
# Run all tests
pytest tests/

# Run specific test file
pytest tests/test_keyboard.py

# Run unit tests only
pytest rustdesk_client/tests/
```

### Code Formatting

```bash
black rustdesk_client/ tests/
```

### Type Checking

```bash
mypy rustdesk_client/
```

---

## Project Structure

```
rustdesk_client/
├── __init__.py           # Package exports
├── client.py             # IP-based connection client
├── rustdesk_id_client.py # ID-based connection client
├── rendezvous_client.py  # Rendezvous server protocol
├── mouse.py              # Mouse controller
├── keyboard.py           # Keyboard controller
├── screen.py             # Screen capture
├── file.py               # File operations
├── protocol.py           # Protocol definitions
├── credentials.py        # Credential management
├── mcp/                  # MCP server
│   └── server.py         # FastMCP server implementation
└── tests/                # Unit tests

tests/                    # Integration tests
docs/                     # Documentation
protos/                   # Protocol buffer definitions
```

---

## Protocol Information

This client implements the RustDesk protocol as documented in:
- [RustDesk Repository](https://github.com/rustdesk/rustdesk)
- [Input Service Source](https://github.com/rustdesk/rustdesk/blob/master/src/server/input_service.rs)

---

## License

This project is licensed under the MIT License.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Support

For issues and questions, please open an issue on GitHub.
