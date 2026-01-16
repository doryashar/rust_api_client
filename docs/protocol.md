# Protocol Implementation

This document describes the RustDesk protocol implementation in the Python client.

## Overview

RustDesk uses a custom binary protocol with protobuf serialization for communication between clients and servers. The protocol is not standard VNC or RDP, but a purpose-built protocol for remote desktop control.

## Protocol Components

### Architecture

```
+------------+     +------------+     +------------+
|   Client   | <-- |   Relay    | <-- |   Server   |
| (Python)   |     |   (hbbr)   |     | (RustDesk) |
+------------+     +------------+     +------------+
       ^                                      ^
       |                                      |
       +--------------+                       |
                      |                       v
                +------------+         +------------+
                |  Rendezvous|         |   Host     |
                |   (hbbs)   |         |  Machine   |
                +------------+         +------------+
```

### Default Ports

- **21114** - API server (WebSocket)
- **21116** - Rendezvous/ID server (hbbs)
- **21117** - Relay server (hbbr)

## Message Types

### Authentication (Type 1-2)

#### Auth Request (Type 1)

```python
{
    "type": 1,
    "id": message_id,
    "password": "connection_password"
}
```

#### Auth Response (Type 2)

```python
{
    "type": 2,
    "id": message_id,
    "success": True,
    "message": "Authentication successful"
}
```

### Mouse Events (Type 20)

```python
{
    "type": 20,
    "id": message_id,
    "mask": button_mask,      # Button combination
    "x": x_coordinate,
    "y": y_coordinate,
    "event_type": event_type,
    "alt": False,
    "control": False,
    "shift": False,
    "command": False,
    "wheel": 0               # Scroll delta
}
```

### Keyboard Events (Type 21)

```python
{
    "type": 21,
    "id": message_id,
    "mode": keyboard_mode,   # 0=Legacy, 1=Map, 2=Translate
    "chr": character_code,   # Unicode character
    "code": key_code,        # Key code
    "control_key": key_id,   # Control key ID (if applicable)
    "down": True             # True=press, False=release
}
```

### Frame Request (Type 30)

```python
{
    "type": 30,
    "id": message_id,
    "display_idx": -1,       # -1=primary, 0,1,2...=specific display
    "width": 0,              # 0=original resolution
    "height": 0,             # 0=original resolution
    "quality": -1            # -1=default, 0-100=quality setting
}
```

### Frame Response (Type 31)

```python
{
    "type": 31,
    "id": message_id,
    "data": "hex_encoded_image_data",
    "width": 1920,
    "height": 1080,
    "format": 3              # 1=RGB, 2=RGBA, 3=JPEG, 4=PNG
}
```

## Mouse Event Types

| Type | Value | Description |
|------|-------|-------------|
| MOVE | 0 | Absolute movement |
| DOWN | 1 | Button press |
| UP | 2 | Button release |
| WHEEL | 3 | Mouse wheel scroll |
| TRACKPAD | 4 | Trackpad scroll |
| MOVE_RELATIVE | 8 | Relative movement |

## Mouse Buttons

| Button | Value | Description |
|--------|-------|-------------|
| LEFT | 1 | Left mouse button |
| RIGHT | 2 | Right mouse button |
| MIDDLE | 3 | Middle button / wheel |
| BACK | 4 | Back thumb button |
| FORWARD | 5 | Forward thumb button |

## Control Keys

| Key | Value | Description |
|-----|-------|-------------|
| Alt | 0 | Alt key |
| Control | 1 | Control key |
| Shift | 2 | Shift key |
| Meta | 3 | Windows/Command key |
| CapsLock | 4 | Caps Lock |
| NumLock | 5 | Num Lock |
| Tab | 6 | Tab key |
| Up | 7 | Up arrow |
| Down | 8 | Down arrow |
| Left | 9 | Left arrow |
| Right | 10 | Right arrow |
| PageUp | 11 | Page Up |
| PageDown | 12 | Page Down |
| Home | 13 | Home |
| End | 14 | End |
| Insert | 15 | Insert |
| Delete | 16 | Delete |
| Escape | 17 | Escape |
| Space | 18 | Space bar |
| Enter | 19 | Enter key |
| Backspace | 20 | Backspace |
| F1-F12 | 21-32 | Function keys |

## Keyboard Modes

| Mode | Value | Description |
|------|-------|-------------|
| LEGACY | 0 | Original keyboard mode |
| MAP | 1 | Map by physical position (default) |
| TRANSLATE | 2 | Translate to remote layout |

## Image Formats

| Format | Value | Description |
|--------|-------|-------------|
| RGB | 1 | Raw 24-bit RGB data |
| RGBA | 2 | Raw 32-bit RGBA data |
| JPEG | 3 | JPEG compressed |
| PNG | 4 | PNG compressed |

## Constants

```python
INVALID_CURSOR_POS: int = -(2**31)  # i32::MIN
INVALID_DISPLAY_IDX: int = -1
KEY_CHAR_START: int = 9999
```

## Protocol Flow

### Connection Sequence

1. **WebSocket Connection**
   ```
   Client → ws://host:21114/api
   ```

2. **Authentication**
   ```
   Client → Auth Request → Server
   Client ← Auth Response ← Server
   ```

3. **Control Loop**
   ```
   Client → Mouse/Key Events → Server
   Client → Frame Request → Server
   Client ← Frame Response ← Server
   ```

## Reference Implementation

This Python client is based on the RustDesk source code:

- **Main Repository**: https://github.com/rustdesk/rustdesk
- **Input Service**: https://github.com/rustdesk/rustdesk/blob/master/src/server/input_service.rs
- **Protocol Buffers**: Located in `libs/protos/` (in the RustDesk repo)

### Key Source Files

- `src/server/input_service.rs` - Mouse and keyboard input handling
- `src/server/video_service.rs` - Screen capture implementation
- `libs/protobuf/src/` - Protocol message definitions
- `libs/hbb_common/src/` - Common utilities and protocol handling

### External Libraries Used by RustDesk

- **enigo** - Cross-platform mouse/keyboard simulation
- **rdev** - Raw input event listening
- **scrap** - Screen capture library

## Security Considerations

### Encryption

RustDesk uses **ed25519** public-key encryption for authentication:
- Each host has a public/private key pair
- Password is encrypted with the host's public key
- All communication is encrypted

### Authentication

1. Client obtains host's public key
2. Client encrypts password with host's public key
3. Server decrypts and verifies password
4. Session established

## Notes

- The protocol is **not VNC or RDP** compatible
- WebSocket is used for the API connection
- Direct P2P connections are attempted first, with relay fallback
- The relay server (hbbr) is used when direct connection fails
- The rendezvous server (hbbs) helps establish connections
