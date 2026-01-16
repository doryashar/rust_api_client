# RustDesk ID-Based Connection

This document explains how to connect to a RustDesk peer using its ID and password, rather than a direct IP address.

## Overview

The Python RustDesk client now supports two connection methods:

1. **Direct IP Connection** (`RustDeskClient`) - For testing with mock servers
2. **ID-Based Connection** (`RustDeskIDClient`) - For connecting to real RustDesk peers using ID and password

## How ID-Based Connection Works

### Connection Flow

1. **Rendezvous Server Resolution**
   - Client connects to the rendezvous server (hbbs)
   - **Important:** `OnlineRequest` must be sent via TCP, not UDP
     - Option 1: TCP port 21115 (NAT test port) - direct, no encryption
     - Option 2: TCP port 21116 (main port) - requires KeyExchange encryption
   - Sends `OnlineRequest` with the target peer ID
   - Receives `OnlineResponse` indicating if peer is online

2. **NAT Traversal (Hole Punching)**
   - Client sends `PunchHoleRequest` with peer ID
   - Server responds with `PunchHoleResponse` containing:
     - Peer's IP address and port
     - Relay server address (if direct connection fails)

3. **Direct Connection or Relay**
   - Client attempts direct TCP connection to peer
   - If direct connection fails, falls back to relay server

4. **Authentication**
   - Client sends `LoginRequest` with password
   - Server responds with `LoginResponse`
   - If successful, session is established

5. **Remote Control**
   - Send mouse events via `MouseEvent` messages
   - Send keyboard events via `KeyEvent` messages
   - Receive video frames via `VideoFrame` messages

## Usage

### Basic Example

```python
import asyncio
from rustdesk_client import RustDeskIDClient

async def main():
    # Connect using peer ID and password
    async with await RustDeskIDClient.connect(
        peer_id="1900048422",
        password="retwej",
        rendezvous_server="rustdesk-hbbs.relaydomain.com",
        licence_key=""  # Empty for public servers, or server's public key for private servers
    ) as client:
        # Move mouse
        await client.mouse.move_to(500, 300)

        # Click
        await client.mouse.left_click()

        # Type text
        await client.keyboard.type("Hello, World!")

        # Capture screen
        frame = await client.capture_screen()

asyncio.run(main())
```

### Configuration

#### Using Custom Rendezvous Server

```python
client = await RustDeskIDClient.connect(
    peer_id="YOUR_PEER_ID",
    password="YOUR_PASSWORD",
    rendezvous_server="your-server.com",  # Custom server
    rendezvous_port=21116,  # Default port
    licence_key="YOUR_SERVER_PUBLIC_KEY"  # Required if server uses license key
)
```

**Getting the License Key:**
If your custom server requires a license key, get it from the server:
```bash
# On your RustDesk server machine
cat ~/id_ed25519.pub
# Or check the server's configuration directory
```

You can find your rendezvous server configuration in `~/.config/rustdesk/RustDesk2.toml`:

```toml
rendezvous_server = 'rustdesk-hbbs.relaydomain.com:21116'
```

#### Using Public RustDesk Servers

If you don't specify a rendezvous server, the client uses the default public RustDesk servers:

```python
client = await RustDeskIDClient.connect(
    peer_id="YOUR_PEER_ID",
    password="YOUR_PASSWORD",
    licence_key=""  # Empty string for public servers (no authentication required)
    # Uses rs-ny.rustdesk.com by default
)
```

## Protocol Implementation

### Protobuf Messages

The client uses protobuf messages defined in:
- `message.proto` - Peer-to-peer communication messages
- `rendezvous.proto` - Rendezvous server protocol messages

Key message types:

#### Rendezvous Protocol
- `OnlineRequest` / `OnlineResponse` - Check peer online status
- `PunchHoleRequest` / `PunchHoleResponse` - NAT traversal
- `RegisterPeer` / `RegisterPeerResponse` - Peer registration

#### Peer Protocol
- `LoginRequest` / `LoginResponse` - Authentication
- `MouseEvent` - Mouse control
- `KeyEvent` - Keyboard input
- `VideoFrame` - Screen capture frames

### Message Format

All messages use this format:
```
[4 bytes: length (big-endian)] [N bytes: protobuf message]
```

## Mouse Control

The `MouseController` provides full mouse control:

```python
# Move mouse
await client.mouse.move_to(x=500, y=300)
await client.mouse.move_relative(dx=10, dy=20)

# Click
await client.mouse.left_click()
await client.mouse.right_click()
await client.mouse.middle_click()
await client.mouse.click(MouseButton.LEFT, count=2)  # Double click

# Press and hold
await client.mouse.hold_left()
await client.mouse.move_to(700, 400)  # Drag
await client.mouse.release_left()

# Scroll
await client.mouse.scroll_up(5)
await client.mouse.scroll_down(3)

# Get current position
x, y = client.mouse.position
```

## Keyboard Control

The `KeyboardController` provides full keyboard input:

```python
# Type text
await client.keyboard.type("Hello, World!")

# Special keys
await client.keyboard.press_enter()
await client.keyboard.press_tab()
await client.keyboard.press_escape()
await client.keyboard.press_backspace()

# Arrow keys
await client.keyboard.arrow_up()
await client.keyboard.arrow_down()
await client.keyboard.arrow_left()
await client.keyboard.arrow_right()

# Function keys
await client.keyboard.press_function_key(5)  # F5

# Hotkeys
await client.keyboard.hotkey('Control', 'c')  # Ctrl+C
await client.keyboard.copy()
await client.keyboard.paste()
await client.keyboard.cut()
await client.keyboard.select_all()
```

## Screen Capture

Screen capture functionality is currently in development:

```python
# Capture screen (returns VideoFrame)
frame = await client.capture_screen()

if frame:
    # frame.data contains the image data
    # frame.width and frame.height are the dimensions
    with open('screenshot.png', 'wb') as f:
        f.write(frame.data)
```

## Architecture

### Component Overview

```
┌─────────────────────┐
│  RustDeskIDClient   │  Main client class
└──────────┬──────────┘
           │
           ├───────┐
           │       │
┌──────────▼──┐ ┌──▼───────────────┐
│ Rendezvous  │ │ Peer Connection  │
│   Client    │ │  (Direct/Relay)  │
└─────────────┘ └──────────────────┘
           │
           ├───────┬───────────┬────────────┐
           │       │           │            │
   ┌───────▼──┐ ┌──▼──────┐ ┌─▼─────────┐ ┌▼──────────┐
   │  Mouse   │ │Keyboard │ │  Screen   │ │ Message   │
   │Controller│ │Controller│ │ Capture   │ │ Handler   │
   └──────────┘ └─────────┘ └───────────┘ └───────────┘
```

### Class Responsibilities

- **RustDeskIDClient**: Main entry point, connection management
- **RendezvousClient**: Communicates with rendezvous server for peer resolution
- **MouseController**: Sends mouse events to peer
- **KeyboardController**: Sends keyboard events to peer
- **Message Handler**: Processes incoming messages from peer

## Troubleshooting

### Connection Issues

**Problem**: `ConnectionError: Peer X is not online`

- Verify the peer ID is correct
- Check that the peer is running RustDesk and online
- Ensure the peer has remote access enabled

**Problem**: `PermissionError: Authentication failed`

- Verify the password is correct
- Check that the peer allows unattended access
- Ensure the password hasn't changed

**Problem**: `ConnectionError: Failed to connect to rendezvous server`

- Check your internet connection
- Verify the rendezvous server address is correct
- Ensure port 21116 is not blocked by firewall

### Protocol Issues

**Problem**: `IncompleteReadError: 0 bytes read`

- The rendezvous server closed the connection
- This may indicate:
  - Incorrect protocol format
  - Server maintenance
  - Network issues

**Problem**: Messages not being received

- Check that the message handler task is running
- Verify the protobuf message format is correct
- Enable debug logging: `logging.basicConfig(level=logging.DEBUG)`

## Current Limitations

1. **Screen Capture**: Partially implemented, video frame decoding in progress
2. **Relay Connection**: Not yet implemented, direct connections only
3. **File Transfer**: Not implemented
4. **Clipboard Sync**: Not implemented
5. **Audio**: Not implemented
6. **OnlineRequest via UDP**: OnlineRequest is not supported over UDP (see Protocol Investigation below)

## Protocol Investigation

For detailed information about the RustDesk UDP/TCP protocol, see [RustDesk UDP Protocol Investigation](./rustdesk_udp_protocol_investigation.md).

Key findings:
- `OnlineRequest` messages are NOT handled over UDP
- Must use TCP to port 21115 (NAT test port) or port 21116 (main port with encryption)
- The server's `handle_udp` function only processes specific message types
- OnlineRequest is handled exclusively by `handle_listener2` on the NAT test port

## Testing

Run the ID-based connection test:

```bash
python tests/test_id_connection.py
```

This test:
1. Connects to peer using ID and password
2. Navigates UI using mouse control
3. Types text using keyboard
4. Attempts to capture screenshot

## References

- [RustDesk GitHub](https://github.com/rustdesk/rustdesk)
- [RustDesk Protocol](https://github.com/rustdesk/rustdesk/wiki/How-does-RustDesk-work%3F)
- [Rendezvous Protocol](https://en.wikipedia.org/wiki/Rendezvous_protocol)
- [Self-Hosting Documentation](https://rustdesk.com/docs/en/self-host/)

Sources:
- [RustDesk Self-host Documentation](https://rustdesk.com/docs/en/self-host/)
- [RustDesk FAQ](https://github.com/rustdesk/rustdesk/wiki/FAQ)
- [RustDesk Server Documentation](https://rustdesk.com/docs/en/self-host/rustdesk-server-oss/)
