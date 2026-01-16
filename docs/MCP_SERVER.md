# MCP Server Documentation

The RustDesk MCP (Model Context Protocol) Server exposes all RustDesk client functionality as tools that AI assistants can use for remote desktop control.

## Overview

The MCP server provides 50+ tools organized into categories:
- Connection management
- Mouse control
- Keyboard input
- Screen capture
- File operations

## Installation & Setup

### Prerequisites

```bash
pip install mcp>=1.0.0
```

### Running the Server

#### Option 1: Direct Python Execution

```bash
python -m rustdesk_client.mcp.server
```

#### Option 2: Docker

```bash
# Build and run
./run_mcp_docker.sh

# Or manually
docker build -f Dockerfile.mcp -t rustdesk-mcp .
docker run -p 8000:8000 rustdesk-mcp
```

### Configuration

The server uses environment variables for configuration:

| Variable | Default | Description |
|----------|---------|-------------|
| `MCP_HOST` | `0.0.0.0` | Host to bind the server |
| `MCP_PORT` | `8000` | Port to listen on |

### Claude Desktop Integration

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

### Claude Code Integration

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

---

## Tool Reference

### Connection Management

#### `connect_by_ip`

Connect to a RustDesk host using IP address and password.

**Parameters:**
- `host` (str, required): Host IP address or hostname
- `password` (str, required): Connection password
- `port` (int, default: 21114): Port number

**Example:**
```
connect_by_ip(host="192.168.1.100", password="mypassword")
```

---

#### `connect_by_id`

Connect to a RustDesk peer using peer ID and password via rendezvous server.

**Parameters:**
- `peer_id` (str, required): Target peer ID (e.g., "1900048422")
- `password` (str, required): Connection password
- `rendezvous_server` (str, default: "rs-ny.rustdesk.com"): Rendezvous server hostname
- `port` (int, default: 21116): Rendezvous server port
- `licence_key` (str, default: ""): Server licence key for private servers

**Example:**
```
connect_by_id(peer_id="1900048422", password="mypassword", rendezvous_server="rustdesk.myserver.com")
```

---

#### `disconnect`

Disconnect from the current RustDesk session.

**Returns:** Confirmation message

---

#### `connection_status`

Get the current connection status.

**Returns:** Connection status information including type and authentication state

---

#### `check_peer_online`

Check if a RustDesk peer is online via the rendezvous server.

**Parameters:**
- `peer_id` (str, required): Target peer ID to check
- `rendezvous_server` (str, default: "rs-ny.rustdesk.com"): Rendezvous server hostname
- `port` (int, default: 21116): Rendezvous server port

**Returns:** Online status of the peer

---

### Mouse Control

#### `mouse_move_to`

Move the mouse cursor to an absolute position.

**Parameters:**
- `x` (int, required): X coordinate (pixels from left)
- `y` (int, required): Y coordinate (pixels from top)

---

#### `mouse_move_relative`

Move the mouse cursor relative to current position.

**Parameters:**
- `dx` (int, required): Change in X (positive = right, negative = left)
- `dy` (int, required): Change in Y (positive = down, negative = up)

---

#### `mouse_click`

Click a mouse button one or more times.

**Parameters:**
- `button` (str, default: "left"): Button to click - "left", "right", "middle", "back", "forward"
- `count` (int, default: 1): Number of clicks (use 2 for double-click)

---

#### `mouse_left_click` / `mouse_right_click` / `mouse_middle_click`

Convenience methods for single clicks.

---

#### `mouse_press` / `mouse_release`

Press or release a mouse button (for drag operations).

**Parameters:**
- `button` (str, default: "left"): Button name

---

#### `mouse_scroll`

Scroll the mouse wheel.

**Parameters:**
- `delta` (int, required): Scroll amount (positive = up, negative = down)

---

#### `mouse_scroll_up` / `mouse_scroll_down`

Convenience methods for scrolling.

**Parameters:**
- `amount` (int, default: 1): Number of scroll units

---

#### `mouse_get_position`

Get the current mouse cursor position.

**Returns:** Current position as (x, y) coordinates

---

#### `mouse_release_all`

Release all currently pressed mouse buttons.

---

### Keyboard Input

#### `keyboard_type`

Type a string of text.

**Parameters:**
- `text` (str, required): The text to type
- `delay` (float, default: 0.01): Delay between keystrokes in seconds

---

#### `keyboard_press` / `keyboard_release` / `keyboard_click`

Press, release, or click (press+release) a single key.

**Parameters:**
- `key` (str, required): Key name (e.g., 'a', 'Enter', 'Control', 'F1')

---

#### `keyboard_hotkey`

Press a combination of keys (hotkey/shortcut).

**Parameters:**
- `keys` (str, required): Key combination separated by '+' (e.g., "Control+c", "Alt+Tab")

---

#### `keyboard_hotkey_string`

Press a keyboard shortcut using a user-friendly string format.

**Parameters:**
- `keys` (str, required): Key combination (e.g., "Ctrl+Shift+M", "Alt+F4")

**Supported Aliases:**
- `Ctrl`, `Control` -> Control key
- `Alt`, `Option` -> Alt key
- `Shift` -> Shift key
- `Cmd`, `Meta`, `Win` -> Meta key
- `Esc` -> Escape
- `Del` -> Delete
- `PgUp`, `PgDn` -> Page Up/Down

---

#### Special Key Methods

- `keyboard_press_enter` - Press Enter
- `keyboard_press_tab` - Press Tab
- `keyboard_press_escape` - Press Escape
- `keyboard_press_space` - Press Space
- `keyboard_press_backspace` - Press Backspace
- `keyboard_press_delete` - Press Delete
- `keyboard_arrow_up` / `keyboard_arrow_down` / `keyboard_arrow_left` / `keyboard_arrow_right` - Arrow keys
- `keyboard_press_function_key(number)` - Press F1-F12

---

#### Clipboard Shortcuts

- `keyboard_copy` - Send Ctrl+C
- `keyboard_paste` - Send Ctrl+V
- `keyboard_cut` - Send Ctrl+X
- `keyboard_select_all` - Send Ctrl+A
- `keyboard_undo` - Send Ctrl+Z
- `keyboard_redo` - Send Ctrl+Y

---

#### `keyboard_release_all`

Release all currently pressed keys.

---

### Screen Capture

#### `screen_capture`

Capture a screen frame and return as base64-encoded image data.

**Parameters:**
- `display_idx` (int, default: -1): Display index (-1 for primary)
- `width` (int, default: 1280): Requested width (0 for original)
- `height` (int, default: 720): Requested height (0 for original)
- `quality` (int, default: 95): JPEG quality (0-100)
- `image_format` (str, default: "jpg"): Format - "jpg" or "png"

**Returns:** JSON with base64 data, dimensions, and metadata

---

#### `screen_capture_to_file`

Capture a screen frame and save to a file.

**Parameters:**
- `filename` (str, required): Output filename
- `display_idx` (int, default: -1): Display index (-1 for primary)
- `width` (int, default: 1280): Requested width (0 for original)
- `height` (int, default: 720): Requested height (0 for original)
- `quality` (int, default: -1): JPEG quality (-1 for default)

---

#### `screen_get_display_count`

Get the number of displays available on the remote host.

**Returns:** Number of available displays

---

### File Operations

#### `file_list_files`

List files and directories in a remote path.

**Parameters:**
- `path` (str, required): Remote directory path
- `include_hidden` (bool, default: false): Include hidden files

**Returns:** List of files with name, type, size, and modification time

---

#### `file_send_file`

Send a local file to the remote host.

**Parameters:**
- `local_path` (str, required): Local file path
- `remote_path` (str, required): Remote destination path

---

#### `file_receive_file`

Download a file from the remote host.

**Parameters:**
- `remote_path` (str, required): Remote file path
- `local_path` (str, required): Local destination path

---

#### `file_create_directory`

Create a directory on the remote host.

**Parameters:**
- `path` (str, required): Remote directory path to create

---

#### `file_remove_file`

Remove a file on the remote host.

**Parameters:**
- `path` (str, required): Remote file path to remove

---

#### `file_remove_directory`

Remove a directory on the remote host.

**Parameters:**
- `path` (str, required): Remote directory path to remove
- `recursive` (bool, default: false): Remove contents recursively

---

## Error Handling

All tools return descriptive error messages when operations fail:

- **Connection errors**: "Connection failed: [details]"
- **Authentication errors**: "Authentication failed: [details]"
- **No connection**: "Not connected to any RustDesk session"
- **File errors**: "Failed to [operation]: [details]"

## Usage Tips

1. **Always connect first**: Most tools require an active connection
2. **Use ID-based connection for production**: More reliable than IP-based
3. **Check connection status**: Use `connection_status` to verify before operations
4. **Use default screen dimensions**: 1280x720 is optimized for LLM processing
5. **Handle errors gracefully**: Check return messages for success/failure

## Example Workflow

```
1. check_peer_online(peer_id="1900048422")
2. connect_by_id(peer_id="1900048422", password="secret")
3. screen_capture() -> view current state
4. mouse_move_to(x=500, y=300)
5. mouse_left_click()
6. keyboard_type(text="Hello World")
7. keyboard_hotkey_string(keys="Ctrl+S")
8. disconnect()
```
