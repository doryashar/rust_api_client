# RustDesk MCP Server Bug Fixes

This document describes the bugs identified and fixed in the RustDesk MCP server.

## Issues Fixed

### 1. VP9 Frame Decoding Issues ("Could not decode VP9 frames")

**Root Cause:** VP9 is a streaming codec that uses inter-frame compression. The original code created a fresh codec context for each capture request and tried to decode frames individually, which fails for P-frames that depend on previous I-frames (keyframes).

**Fix:** Added a persistent `VP9Decoder` class in `mcp/server.py` that:
- Maintains decoder state across multiple screen capture requests
- Accumulates frames and properly decodes them as a stream
- Resets on disconnect to handle reconnections properly

**Files Changed:**
- `rustdesk_client/mcp/server.py` - Added `VP9Decoder` class and `_get_vp9_decoder()`, `_reset_vp9_decoder()` functions

### 2. Connection Disconnections Between Commands

**Root Cause:** No keepalive mechanism existed. TCP connections could timeout between commands, especially over relay connections.

**Fix:** Added a keepalive loop in `RustDeskIDClient` that:
- Sends `TestDelay` messages (RustDesk's heartbeat protocol) every 10 seconds
- Runs as a background task after authentication
- Is properly cancelled on disconnect

**Files Changed:**
- `rustdesk_client/rustdesk_id_client.py` - Added `_keepalive_task`, `_keepalive_interval`, and `_keepalive_loop()` method

### 3. Mouse Not Moving and Not Clicking

**Root Cause:** The mouse event mask only contained the button value, but RustDesk expects the event type to be encoded in the mask as well:
- Bit 8 (0x100): Button DOWN event
- Bit 9 (0x200): Button UP event

**Fix:** Updated `create_mouse_event()` in `protocol.py` to properly encode both button AND event type in the mask field.

**Files Changed:**
- `rustdesk_client/protocol.py` - Updated `create_mouse_event()` function

### 4. Keyboard Sending `~` Instead of Spaces

**Root Cause:** The `ControlKey` enum values in `protocol.py` did NOT match the actual RustDesk protobuf enum values. For example:
- `protocol.py` had `SPACE = 18` but RustDesk proto has `Space = 30`
- When sending Space (value 18), the server interpreted it as F8, resulting in `~`

**Fix:** Updated the entire `ControlKey` enum and `KEY_MAP` dictionary to match the official RustDesk `message.proto` definitions.

**Key Value Mappings (corrected):**
| Key | Old Value | Correct Value |
|-----|-----------|---------------|
| Space | 18 | 30 |
| Enter | 19 | 27 (Return) |
| Backspace | 20 | 2 |
| Tab | 6 | 31 |
| Escape | 17 | 8 |
| Alt | 0 | 1 |
| Control | 1 | 4 |
| Shift | 2 | 29 |

**Files Changed:**
- `rustdesk_client/protocol.py` - Updated `ControlKey` enum and `KEY_MAP` dictionary

### 5. Keyboard Enter Key Not Working

**Root Cause:** Same as issue #4 - incorrect ControlKey enum values.

**Fix:** Same as issue #4 - Enter is now correctly mapped to value 27 (Return in proto).

### 6. Scroll Wheel Not Working Properly

**Root Cause:** The scroll delta was being set to `event.wheel` after creation, but this field doesn't exist in the actual protobuf. The delta should be encoded in the mask for WHEEL events.

**Fix:** Updated `create_mouse_event()` to accept a `wheel_delta` parameter and encode it properly in the mask for WHEEL events. Also updated `MouseController.scroll()` to use this parameter with proper scaling (120 per scroll unit).

**Files Changed:**
- `rustdesk_client/protocol.py` - Added `wheel_delta` parameter to `create_mouse_event()`
- `rustdesk_client/mouse.py` - Updated `scroll()` method

## Tests Updated

The following test files were updated to match the corrected protocol values:
- `tests/test_protocol.py` - Updated ControlKey, KeyEvent, MouseEvent tests
- `tests/test_mouse.py` - Updated click and scroll tests

## How to Apply Fixes

1. The fixes are in the source code under `/home/yashar/projects/rust_api_client/`
2. Rebuild the Docker container:
   ```bash
   cd /home/yashar/projects/rust_api_client
   docker build -f Dockerfile.mcp -t rustdesk-mcp-server .
   ```
3. Restart the container:
   ```bash
   docker stop rustdesk-mcp && docker rm rustdesk-mcp
   docker run -d --name rustdesk-mcp --restart unless-stopped -p 8000:8000 rustdesk-mcp-server
   ```

## Verification

All 205 unit tests pass after the fixes:
```bash
python3 -m pytest tests/ --ignore=tests/test_integration.py --ignore=tests/test_relay_connection.py -v
```
