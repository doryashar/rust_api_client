"""RustDesk MCP Server - Model Context Protocol server for RustDesk remote desktop control.

This server exposes all RustDesk client functionality as MCP tools:
- Connection management (IP-based and ID-based)
- Mouse control (movement, clicks, scrolling)
- Keyboard input (typing, hotkeys, special keys, key sequences)
- Screen capture
- File operations (list, send, receive, create, remove)
- Peer discovery
"""

import asyncio
import json
import os
from typing import Optional

from mcp.server.fastmcp import FastMCP

from rustdesk_client import RustDeskClient, RustDeskIDClient, RendezvousClient
from rustdesk_client.address_book import AddressBook, AddressBookEntry
from rustdesk_client.protocol import MouseButton

# Get configuration from environment variables
MCP_HOST = os.getenv("MCP_HOST", "0.0.0.0")
MCP_PORT = int(os.getenv("MCP_PORT", "8000"))

# Create FastMCP server
mcp = FastMCP(
    "rustdesk",
    instructions="RustDesk remote desktop control server. Connect to remote desktops and control mouse, keyboard, capture screens, and manage files.",
    host=MCP_HOST,
    port=MCP_PORT,
)

# Global state for active connection
_active_client: Optional[RustDeskClient | RustDeskIDClient] = None
_connection_type: Optional[str] = None  # "ip" or "id"

# Global address book instance
_address_book: Optional[AddressBook] = None


def _get_address_book() -> AddressBook:
    """Get or create the global address book instance."""
    global _address_book
    if _address_book is None:
        _address_book = AddressBook()
    return _address_book


# =============================================================================
# CONNECTION MANAGEMENT TOOLS
# =============================================================================

@mcp.tool()
async def connect_by_ip(host: str, password: str, port: int = 21114) -> str:
    """Connect to a RustDesk host using IP address and password.

    Args:
        host: Host IP address or hostname (e.g., "192.168.1.100")
        password: Connection password
        port: Port number (default: 21114 for RustDesk API)

    Returns:
        Success message with connection details
    """
    global _active_client, _connection_type

    # Disconnect existing connection if any
    if _active_client is not None:
        try:
            await _active_client.close()
        except Exception:
            pass

    try:
        _active_client = await RustDeskClient.connect(
            host=host,
            password=password,
            port=port
        )
        _connection_type = "ip"

        if _active_client.is_authenticated:
            return f"Successfully connected to {host}:{port} (IP connection)"
        else:
            return f"Connected to {host}:{port} but authentication may have failed"
    except ConnectionError as e:
        return f"Connection failed: {e}"
    except PermissionError as e:
        return f"Authentication failed: {e}"
    except Exception as e:
        return f"Unexpected error: {e}"


@mcp.tool()
async def connect_by_id(
    peer_id: str,
    password: str,
    rendezvous_server: str = "rs-ny.rustdesk.com",
    port: int = 21116,
    licence_key: str = ""
) -> str:
    """Connect to a RustDesk peer using peer ID and password via rendezvous server.

    Args:
        peer_id: Target peer ID (e.g., "1900048422")
        password: Connection password
        rendezvous_server: Rendezvous server hostname (default: public RustDesk server)
        port: Rendezvous server port (default: 21116)
        licence_key: Server licence key for private servers (default: empty for public servers)

    Returns:
        Success message with connection details
    """
    global _active_client, _connection_type

    # Disconnect existing connection if any
    if _active_client is not None:
        try:
            await _active_client.close()
        except Exception:
            pass

    try:
        _active_client = await RustDeskIDClient.connect(
            peer_id=peer_id,
            password=password,
            rendezvous_server=rendezvous_server,
            rendezvous_port=port,
            licence_key=licence_key
        )
        _connection_type = "id"

        if _active_client.is_authenticated:
            return f"Successfully connected to peer {peer_id} via {rendezvous_server} (ID connection)"
        else:
            return f"Connected to peer {peer_id} but authentication may have failed"
    except ConnectionError as e:
        return f"Connection failed: {e}"
    except PermissionError as e:
        return f"Authentication failed: {e}"
    except Exception as e:
        return f"Unexpected error: {e}"


@mcp.tool()
async def disconnect() -> str:
    """Disconnect from the current RustDesk session.

    Returns:
        Confirmation message
    """
    global _active_client, _connection_type

    if _active_client is None:
        return "No active connection to disconnect"

    try:
        await _active_client.close()
        conn_type = _connection_type
        _active_client = None
        _connection_type = None
        return f"Disconnected ({conn_type} connection closed)"
    except Exception as e:
        return f"Error during disconnect: {e}"


@mcp.tool()
async def connection_status() -> str:
    """Get the current connection status.

    Returns:
        Connection status information including type and authentication state
    """
    global _active_client, _connection_type

    if _active_client is None:
        return "Not connected"

    conn_type = _connection_type or "unknown"
    connected = _active_client.is_connected
    authenticated = _active_client.is_authenticated

    return f"Connection type: {conn_type}, Connected: {connected}, Authenticated: {authenticated}"


@mcp.tool()
async def check_peer_online(peer_id: str, rendezvous_server: str = "rs-ny.rustdesk.com", port: int = 21116) -> str:
    """Check if a RustDesk peer is online via the rendezvous server.

    Args:
        peer_id: Target peer ID to check
        rendezvous_server: Rendezvous server hostname
        port: Rendezvous server port (default: 21116)

    Returns:
        Online status of the peer
    """
    try:
        async with RendezvousClient(rendezvous_server, port) as rendezvous:
            online = await rendezvous.check_peer_online(peer_id)
            return f"Peer {peer_id} is {'online' if online else 'offline'}"
    except Exception as e:
        return f"Failed to check peer status: {e}"


# =============================================================================
# MOUSE CONTROL TOOLS
# =============================================================================

def _ensure_connected() -> bool:
    """Check if connected to a RustDesk host."""
    return _active_client is not None and _active_client.is_connected


@mcp.tool()
async def mouse_move_to(x: int, y: int) -> str:
    """Move the mouse cursor to the specified absolute position on the remote screen.

    Args:
        x: X coordinate (pixels from left)
        y: Y coordinate (pixels from top)

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.mouse.move_to(x, y)
        return f"Mouse moved to ({x}, {y})"
    except Exception as e:
        return f"Failed to move mouse: {e}"


@mcp.tool()
async def mouse_move_relative(dx: int, dy: int) -> str:
    """Move the mouse cursor relative to the current position.

    Args:
        dx: Change in X coordinate (positive = right, negative = left)
        dy: Change in Y coordinate (positive = down, negative = up)

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.mouse.move_relative(dx, dy)
        return f"Mouse moved by ({dx}, {dy})"
    except Exception as e:
        return f"Failed to move mouse: {e}"


@mcp.tool()
async def mouse_click(button: str = "left", count: int = 1) -> str:
    """Click a mouse button one or more times.

    Args:
        button: Button to click - "left", "right", "middle", "back", or "forward" (default: "left")
        count: Number of clicks (default: 1, use 2 for double-click)

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    button_map = {
        "left": MouseButton.LEFT,
        "right": MouseButton.RIGHT,
        "middle": MouseButton.MIDDLE,
        "back": MouseButton.BACK,
        "forward": MouseButton.FORWARD,
    }

    if button.lower() not in button_map:
        return f"Invalid button: {button}. Use: left, right, middle, back, or forward"

    try:
        await _active_client.mouse.click(button_map[button.lower()], count)
        return f"Clicked {button} button {count} time(s)"
    except Exception as e:
        return f"Failed to click: {e}"


@mcp.tool()
async def mouse_left_click() -> str:
    """Click the left mouse button once.

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.mouse.left_click()
        return "Left clicked"
    except Exception as e:
        return f"Failed to left click: {e}"


@mcp.tool()
async def mouse_right_click() -> str:
    """Click the right mouse button once.

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.mouse.right_click()
        return "Right clicked"
    except Exception as e:
        return f"Failed to right click: {e}"


@mcp.tool()
async def mouse_middle_click() -> str:
    """Click the middle mouse button once.

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.mouse.middle_click()
        return "Middle clicked"
    except Exception as e:
        return f"Failed to middle click: {e}"


@mcp.tool()
async def mouse_press(button: str = "left") -> str:
    """Press and hold a mouse button (without releasing).

    Args:
        button: Button to press - "left", "right", "middle", "back", or "forward" (default: "left")

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    button_map = {
        "left": MouseButton.LEFT,
        "right": MouseButton.RIGHT,
        "middle": MouseButton.MIDDLE,
        "back": MouseButton.BACK,
        "forward": MouseButton.FORWARD,
    }

    if button.lower() not in button_map:
        return f"Invalid button: {button}. Use: left, right, middle, back, or forward"

    try:
        await _active_client.mouse.press(button_map[button.lower()])
        return f"Pressed {button} button (holding)"
    except Exception as e:
        return f"Failed to press button: {e}"


@mcp.tool()
async def mouse_release(button: str = "left") -> str:
    """Release a currently pressed mouse button.

    Args:
        button: Button to release - "left", "right", "middle", "back", or "forward" (default: "left")

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    button_map = {
        "left": MouseButton.LEFT,
        "right": MouseButton.RIGHT,
        "middle": MouseButton.MIDDLE,
        "back": MouseButton.BACK,
        "forward": MouseButton.FORWARD,
    }

    if button.lower() not in button_map:
        return f"Invalid button: {button}. Use: left, right, middle, back, or forward"

    try:
        await _active_client.mouse.release(button_map[button.lower()])
        return f"Released {button} button"
    except Exception as e:
        return f"Failed to release button: {e}"


@mcp.tool()
async def mouse_scroll(delta: int) -> str:
    """Scroll the mouse wheel.

    Args:
        delta: Scroll amount (positive for up, negative for down)

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.mouse.scroll(delta)
        direction = "up" if delta > 0 else "down"
        return f"Scrolled {direction} by {abs(delta)}"
    except Exception as e:
        return f"Failed to scroll: {e}"


@mcp.tool()
async def mouse_scroll_up(amount: int = 1) -> str:
    """Scroll the mouse wheel up.

    Args:
        amount: Number of scroll units (default: 1)

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.mouse.scroll_up(amount)
        return f"Scrolled up {amount} unit(s)"
    except Exception as e:
        return f"Failed to scroll up: {e}"


@mcp.tool()
async def mouse_scroll_down(amount: int = 1) -> str:
    """Scroll the mouse wheel down.

    Args:
        amount: Number of scroll units (default: 1)

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.mouse.scroll_down(amount)
        return f"Scrolled down {amount} unit(s)"
    except Exception as e:
        return f"Failed to scroll down: {e}"


@mcp.tool()
async def mouse_get_position() -> str:
    """Get the current mouse cursor position.

    Returns:
        Current mouse position as (x, y) coordinates
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        x, y = _active_client.mouse.position
        return f"Mouse position: ({x}, {y})"
    except Exception as e:
        return f"Failed to get mouse position: {e}"


@mcp.tool()
async def mouse_release_all() -> str:
    """Release all currently pressed mouse buttons.

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.mouse.release_all()
        return "Released all mouse buttons"
    except Exception as e:
        return f"Failed to release all buttons: {e}"


# =============================================================================
# KEYBOARD INPUT TOOLS
# =============================================================================

@mcp.tool()
async def keyboard_type(text: str, delay: float = 0.01) -> str:
    """Type a string of text on the remote keyboard.

    Args:
        text: The text to type
        delay: Delay between keystrokes in seconds (default: 0.01)

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.type(text, delay)
        return f"Typed text: '{text}'"
    except Exception as e:
        return f"Failed to type text: {e}"


@mcp.tool()
async def keyboard_press(key: str) -> str:
    """Press and hold a key (without releasing).

    Args:
        key: Key name (e.g., 'a', 'Enter', 'Control', 'F1', 'Shift')

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.press(key)
        return f"Pressed key: {key}"
    except Exception as e:
        return f"Failed to press key: {e}"


@mcp.tool()
async def keyboard_release(key: str) -> str:
    """Release a currently pressed key.

    Args:
        key: Key name (e.g., 'a', 'Enter', 'Control', 'F1', 'Shift')

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.release(key)
        return f"Released key: {key}"
    except Exception as e:
        return f"Failed to release key: {e}"


@mcp.tool()
async def keyboard_click(key: str) -> str:
    """Press and release a key (a complete key click).

    Args:
        key: Key name (e.g., 'a', 'Enter', 'Space', 'Tab')

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.click(key)
        return f"Clicked key: {key}"
    except Exception as e:
        return f"Failed to click key: {e}"


@mcp.tool()
async def keyboard_hotkey(keys: str) -> str:
    """Press a combination of keys (hotkey/shortcut).

    Keys are pressed in order, then released in reverse order.
    Example: "Control+c" for copy, "Alt+F4" to close window

    Args:
        keys: Key combination separated by '+' (e.g., "Control+c", "Alt+Tab", "Control+Shift+t")

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        key_list = [k.strip() for k in keys.split('+')]
        await _active_client.keyboard.hotkey(*key_list)
        return f"Pressed hotkey: {keys}"
    except Exception as e:
        return f"Failed to press hotkey: {e}"


@mcp.tool()
async def keyboard_hotkey_string(sequence: str) -> str:
    """Press a key combination from a string format with smart key name parsing.

    Supports common keyboard shortcut formats with aliases.
    Examples: "Ctrl+C", "Control+Shift+M", "Alt+F4", "Cmd+C" (Mac-style)

    Supported modifier aliases:
    - Ctrl, Control -> Control
    - Shift -> Shift
    - Alt, Option -> Alt
    - Meta, Win, Cmd -> Meta

    Supported special key aliases:
    - Esc -> Escape, Del -> Delete, Ins -> Insert
    - PgUp -> PageUp, PgDn -> PageDown
    - Enter, Return -> Enter
    - Space -> Space, Tab -> Tab
    - Backspace, Bspc -> Backspace

    Args:
        sequence: Key combination string (e.g., "Ctrl+Shift+M", "Alt+F4", "Cmd+C")

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.hotkey_string(sequence)
        return f"Pressed hotkey sequence: {sequence}"
    except Exception as e:
        return f"Failed to press hotkey sequence: {e}"


@mcp.tool()
async def keyboard_press_enter() -> str:
    """Press the Enter key.

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.press_enter()
        return "Pressed Enter"
    except Exception as e:
        return f"Failed to press Enter: {e}"


@mcp.tool()
async def keyboard_press_tab() -> str:
    """Press the Tab key.

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.press_tab()
        return "Pressed Tab"
    except Exception as e:
        return f"Failed to press Tab: {e}"


@mcp.tool()
async def keyboard_press_escape() -> str:
    """Press the Escape key.

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.press_escape()
        return "Pressed Escape"
    except Exception as e:
        return f"Failed to press Escape: {e}"


@mcp.tool()
async def keyboard_press_space() -> str:
    """Press the Space key.

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.press_space()
        return "Pressed Space"
    except Exception as e:
        return f"Failed to press Space: {e}"


@mcp.tool()
async def keyboard_press_backspace() -> str:
    """Press the Backspace key.

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.press_backspace()
        return "Pressed Backspace"
    except Exception as e:
        return f"Failed to press Backspace: {e}"


@mcp.tool()
async def keyboard_press_delete() -> str:
    """Press the Delete key.

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.press_delete()
        return "Pressed Delete"
    except Exception as e:
        return f"Failed to press Delete: {e}"


@mcp.tool()
async def keyboard_arrow_up() -> str:
    """Press the Up arrow key.

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.arrow_up()
        return "Pressed Up arrow"
    except Exception as e:
        return f"Failed to press Up arrow: {e}"


@mcp.tool()
async def keyboard_arrow_down() -> str:
    """Press the Down arrow key.

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.arrow_down()
        return "Pressed Down arrow"
    except Exception as e:
        return f"Failed to press Down arrow: {e}"


@mcp.tool()
async def keyboard_arrow_left() -> str:
    """Press the Left arrow key.

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.arrow_left()
        return "Pressed Left arrow"
    except Exception as e:
        return f"Failed to press Left arrow: {e}"


@mcp.tool()
async def keyboard_arrow_right() -> str:
    """Press the Right arrow key.

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.arrow_right()
        return "Pressed Right arrow"
    except Exception as e:
        return f"Failed to press Right arrow: {e}"


@mcp.tool()
async def keyboard_press_function_key(number: int) -> str:
    """Press a function key (F1-F12).

    Args:
        number: Function key number (1-12)

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    if not 1 <= number <= 12:
        return "Invalid function key. Must be between 1 and 12"

    try:
        await _active_client.keyboard.press_function_key(number)
        return f"Pressed F{number}"
    except Exception as e:
        return f"Failed to press F{number}: {e}"


@mcp.tool()
async def keyboard_copy() -> str:
    """Send the copy shortcut (Ctrl+C).

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.copy()
        return "Sent copy shortcut (Ctrl+C)"
    except Exception as e:
        return f"Failed to send copy: {e}"


@mcp.tool()
async def keyboard_paste() -> str:
    """Send the paste shortcut (Ctrl+V).

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.paste()
        return "Sent paste shortcut (Ctrl+V)"
    except Exception as e:
        return f"Failed to send paste: {e}"


@mcp.tool()
async def keyboard_cut() -> str:
    """Send the cut shortcut (Ctrl+X).

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.cut()
        return "Sent cut shortcut (Ctrl+X)"
    except Exception as e:
        return f"Failed to send cut: {e}"


@mcp.tool()
async def keyboard_select_all() -> str:
    """Send the select all shortcut (Ctrl+A).

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.select_all()
        return "Sent select all shortcut (Ctrl+A)"
    except Exception as e:
        return f"Failed to send select all: {e}"


@mcp.tool()
async def keyboard_undo() -> str:
    """Send the undo shortcut (Ctrl+Z).

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.undo()
        return "Sent undo shortcut (Ctrl+Z)"
    except Exception as e:
        return f"Failed to send undo: {e}"


@mcp.tool()
async def keyboard_redo() -> str:
    """Send the redo shortcut (Ctrl+Y).

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.redo()
        return "Sent redo shortcut (Ctrl+Y)"
    except Exception as e:
        return f"Failed to send redo: {e}"


@mcp.tool()
async def keyboard_release_all() -> str:
    """Release all currently pressed keys.

    Returns:
        Confirmation message
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.keyboard.release_all()
        return "Released all keyboard keys"
    except Exception as e:
        return f"Failed to release all keys: {e}"


# =============================================================================
# SCREEN CAPTURE TOOLS
# =============================================================================

@mcp.tool()
async def screen_capture_to_file(
    filename: str,
    display_idx: int = -1,
    width: int = 1280,
    height: int = 720,
    quality: int = -1
) -> str:
    """Capture a screen frame and save it to a file.

    Args:
        filename: Output filename (e.g., "screenshot.png", "capture.jpg")
        display_idx: Display index (-1 for primary, 0, 1, 2... for specific displays)
        width: Requested width in pixels (default: 1280, set to 0 for original resolution)
        height: Requested height in pixels (default: 720, set to 0 for original resolution)
        quality: Quality setting (0-100, -1 for default, applies to JPEG)

    Returns:
        Confirmation message with file path
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        if _connection_type == "id":
            # For ID-based connections, use capture_screen and decode VP9 frames
            import os
            from PIL import Image
            import av
            import numpy as np

            # Get display dimensions from peer info if available
            capture_width = width if width > 0 else 1920
            capture_height = height if height > 0 else 1080
            if _active_client._peer_info and _active_client._peer_info.displays:
                for display in _active_client._peer_info.displays:
                    if display.width > 0 and display.height > 0:
                        capture_width = display.width
                        capture_height = display.height
                        break

            # Collect multiple frames to handle inter-frame compression
            await asyncio.sleep(2)  # Collect frames for 2 seconds
            all_frames = _active_client._video_frames

            if not all_frames:
                return "Failed to capture screen: No frames received from peer"

            # Get all VP9 frames for decoding
            all_vp9_data = []
            frame_type = None
            for f in all_frames:
                ft = f.WhichOneof('union')
                if ft:
                    frame_type = ft
                    data = _active_client.get_raw_frame_data(f)
                    if data:
                        all_vp9_data.append(data)

            if not all_vp9_data:
                return "Failed to capture screen: No decodable frames found"

            # Decode VP9 frames as a stream
            try:
                codec = av.CodecContext.create('libvpx-vp9', 'r')
                decoded_frame = None

                for i, frame_data in enumerate(all_vp9_data):
                    try:
                        packet = av.Packet(frame_data)
                        for f in codec.decode(packet):
                            if f.width > 0 and f.height > 0:
                                decoded_frame = f
                                break
                    except Exception:
                        continue

                    if decoded_frame is not None:
                        break

                if decoded_frame is None:
                    return "Failed to capture screen: Could not decode VP9 frames"

                # Convert to RGB and save
                rgb_frame = decoded_frame.to_ndarray(format='rgb24')
                img = Image.fromarray(rgb_frame)

                # Determine format from filename
                ext = os.path.splitext(filename)[1].lower()
                if ext in ['.jpg', '.jpeg']:
                    img.save(filename, 'JPEG', quality=quality if quality > 0 else 95)
                elif ext == '.png':
                    img.save(filename, 'PNG')
                else:
                    img.save(filename, 'PNG')

                return f"Screenshot saved to {filename} ({img.width}x{img.height})"
            except Exception as decode_error:
                return f"Failed to capture screen: VP9 decoding failed - {decode_error}"
        else:
            # For IP-based connections, use the screen controller
            await _active_client.screen.capture_to_file(
                filename=filename,
                display_idx=display_idx,
                width=width,
                height=height,
                quality=quality
            )
            return f"Screenshot saved to {filename}"
    except Exception as e:
        return f"Failed to capture screen: {e}"


@mcp.tool()
async def screen_capture(
    display_idx: int = -1,
    width: int = 1280,
    height: int = 720,
    quality: int = 95,
    image_format: str = "jpg"
) -> str:
    """Capture a screen frame and return it as base64-encoded image data.

    Args:
        display_idx: Display index (-1 for primary, 0, 1, 2... for specific displays)
        width: Requested width in pixels (default: 1280, set to 0 for original resolution)
        height: Requested height in pixels (default: 720, set to 0 for original resolution)
        quality: Quality setting (0-100, default: 95, applies to JPEG)
        image_format: Image format - "jpg" or "png" (default: "jpg")

    Returns:
        Base64-encoded image data with metadata (dimensions, format, size)
    """
    if not _ensure_connected():
        return json.dumps({
            "success": False,
            "error": "Not connected to any host"
        })

    import base64
    import io

    try:
        if _connection_type == "id":
            # For ID-based connections, use capture_screen and decode VP9 frames
            from PIL import Image
            import av
            import numpy as np

            # Get display dimensions from peer info if available
            capture_width = width if width > 0 else 1920
            capture_height = height if height > 0 else 1080
            if _active_client._peer_info and _active_client._peer_info.displays:
                for display in _active_client._peer_info.displays:
                    if display.width > 0 and display.height > 0:
                        capture_width = display.width
                        capture_height = display.height
                        break

            # Collect multiple frames to handle inter-frame compression
            await asyncio.sleep(2)  # Collect frames for 2 seconds
            all_frames = _active_client._video_frames

            if not all_frames:
                return json.dumps({
                    "success": False,
                    "error": "No frames received from peer"
                })

            # Get all VP9 frames for decoding
            all_vp9_data = []
            for f in all_frames:
                ft = f.WhichOneof('union')
                if ft:
                    data = _active_client.get_raw_frame_data(f)
                    if data:
                        all_vp9_data.append(data)

            if not all_vp9_data:
                return json.dumps({
                    "success": False,
                    "error": "No decodable frames found"
                })

            # Decode VP9 frames as a stream
            try:
                codec = av.CodecContext.create('libvpx-vp9', 'r')
                decoded_frame = None

                for frame_data in all_vp9_data:
                    try:
                        packet = av.Packet(frame_data)
                        for f in codec.decode(packet):
                            if f.width > 0 and f.height > 0:
                                decoded_frame = f
                                break
                    except Exception:
                        continue

                    if decoded_frame is not None:
                        break

                if decoded_frame is None:
                    return json.dumps({
                        "success": False,
                        "error": "Could not decode VP9 frames"
                    })

                # Convert to RGB
                rgb_frame = decoded_frame.to_ndarray(format='rgb24')
                img = Image.fromarray(rgb_frame)

                # Encode to bytes
                buffer = io.BytesIO()
                fmt_lower = image_format.lower()
                if fmt_lower in ['jpg', 'jpeg']:
                    img.save(buffer, format='JPEG', quality=quality)
                    mime_type = "image/jpeg"
                elif fmt_lower == 'png':
                    img.save(buffer, format='PNG')
                    mime_type = "image/png"
                else:
                    img.save(buffer, format='JPEG', quality=quality)
                    mime_type = "image/jpeg"

                image_bytes = buffer.getvalue()
                base64_data = base64.b64encode(image_bytes).decode('utf-8')

                return json.dumps({
                    "success": True,
                    "data": base64_data,
                    "mime_type": mime_type,
                    "width": img.width,
                    "height": img.height,
                    "size_bytes": len(image_bytes),
                    "format": image_format
                })

            except Exception as decode_error:
                return json.dumps({
                    "success": False,
                    "error": f"VP9 decoding failed: {decode_error}"
                })
        else:
            # For IP-based connections, capture to bytes buffer
            from PIL import Image
            import io

            # Capture to temporary buffer
            buffer = io.BytesIO()
            await _active_client.screen.capture_to_file(
                filename=buffer,
                display_idx=display_idx,
                width=width,
                height=height,
                quality=quality
            )

            # If capture_to_file doesn't support BytesIO, use temp file
            import tempfile
            import os

            with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
                tmp_path = tmp.name

            try:
                await _active_client.screen.capture_to_file(
                    filename=tmp_path,
                    display_idx=display_idx,
                    width=width,
                    height=height,
                    quality=quality
                )

                with open(tmp_path, 'rb') as f:
                    image_bytes = f.read()

                base64_data = base64.b64encode(image_bytes).decode('utf-8')

                # Get image dimensions
                img = Image.open(io.BytesIO(image_bytes))

                return json.dumps({
                    "success": True,
                    "data": base64_data,
                    "mime_type": "image/jpeg",
                    "width": img.width,
                    "height": img.height,
                    "size_bytes": len(image_bytes),
                    "format": "jpg"
                })
            finally:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)

    except Exception as e:
        return json.dumps({
            "success": False,
            "error": f"Failed to capture screen: {e}"
        })


@mcp.tool()
async def screen_get_display_count() -> str:
    """Get the number of displays available on the remote host.

    Returns:
        Number of available displays
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        if _connection_type == "id":
            # For ID-based connections, get display count from peer info
            if _active_client._peer_info and _active_client._peer_info.displays:
                count = len(_active_client._peer_info.displays)
                return f"Remote host has {count} display(s)"
            else:
                return "Remote host has 1 display (default)"
        else:
            # For IP-based connections, use the screen controller
            count = await _active_client.screen.get_display_count()
            return f"Remote host has {count} display(s)"
    except Exception as e:
        return f"Failed to get display count: {e}"


# =============================================================================
# FILE OPERATIONS TOOLS
# =============================================================================

@mcp.tool()
async def file_list_files(path: str = "/", include_hidden: bool = False) -> str:
    """List files and directories in a remote path.

    Args:
        path: Remote path to list (default: "/")
        include_hidden: Whether to include hidden files (default: False)

    Returns:
        JSON string with file entries or error message
    """
    if not _ensure_connected():
        return json.dumps({"success": False, "error": "Not connected to any host"})

    try:
        entries = await _active_client.file.list_files(path, include_hidden)

        result = {
            "success": True,
            "path": path,
            "count": len(entries),
            "entries": [
                {
                    "name": e.name,
                    "type": "directory" if e.is_directory else "file",
                    "size": e.size,
                    "hidden": e.is_hidden,
                    "modified_time": e.modified_time,
                }
                for e in entries
            ]
        }
        return json.dumps(result)
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})


@mcp.tool()
async def file_send_file(local_path: str, remote_path: str) -> str:
    """Send a local file to the remote host.

    Args:
        local_path: Local file path to send
        remote_path: Remote destination path

    Returns:
        Confirmation message or error
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.file.send_file(local_path, remote_path)
        return f"File sent successfully: {local_path} -> {remote_path}"
    except FileNotFoundError as e:
        return f"Local file not found: {e}"
    except Exception as e:
        return f"Failed to send file: {e}"


@mcp.tool()
async def file_receive_file(remote_path: str, local_path: str) -> str:
    """Receive a file from the remote host.

    Args:
        remote_path: Remote file path to receive
        local_path: Local destination path

    Returns:
        Confirmation message or error
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.file.receive_file(remote_path, local_path)
        return f"File received successfully: {remote_path} -> {local_path}"
    except Exception as e:
        return f"Failed to receive file: {e}"


@mcp.tool()
async def file_create_directory(path: str) -> str:
    """Create a directory on the remote host.

    Args:
        path: Remote directory path to create

    Returns:
        Confirmation message or error
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.file.create_directory(path)
        return f"Directory created: {path}"
    except Exception as e:
        return f"Failed to create directory: {e}"


@mcp.tool()
async def file_remove_file(path: str) -> str:
    """Remove a file from the remote host.

    Args:
        path: Remote file path to remove

    Returns:
        Confirmation message or error
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.file.remove_file(path)
        return f"File removed: {path}"
    except Exception as e:
        return f"Failed to remove file: {e}"


@mcp.tool()
async def file_remove_directory(path: str, recursive: bool = False) -> str:
    """Remove a directory from the remote host.

    Args:
        path: Remote directory path to remove
        recursive: Whether to remove recursively (default: False)

    Returns:
        Confirmation message or error
    """
    if not _ensure_connected():
        return "Not connected to any host"

    try:
        await _active_client.file.remove_directory(path, recursive)
        mode = "recursively" if recursive else ""
        return f"Directory removed {mode}: {path}"
    except Exception as e:
        return f"Failed to remove directory: {e}"


# =============================================================================
# ADDRESS BOOK MANAGEMENT TOOLS
# =============================================================================

@mcp.tool()
async def addressbook_add_entry(
    name: str,
    connection_type: str,
    address: str,
    port: int = 21114,
    password: str = "",
    phone_number: str = "",
    email: str = "",
    notes: str = "",
    tags: str = ""
) -> str:
    """Add a new entry to the address book.

    Args:
        name: Friendly name for the connection
        connection_type: Type of connection - 'ip' or 'id'
        address: IP address or RustDesk ID
        port: Port number (default: 21114 for IP connections)
        password: Connection password (optional)
        phone_number: Phone number (optional)
        email: Email address (optional)
        notes: Additional notes (optional)
        tags: Comma-separated tags (optional, e.g., "work,office")

    Returns:
        Confirmation message or error
    """
    try:
        book = _get_address_book()

        tag_list = [t.strip() for t in tags.split(",")] if tags else []

        entry = AddressBookEntry(
            name=name,
            connection_type=connection_type,
            address=address,
            port=port,
            password=password if password else None,
            phone_number=phone_number if phone_number else None,
            email=email if email else None,
            notes=notes if notes else None,
            tags=tag_list
        )

        book.add_entry(entry)
        return f"Added entry '{name}' to address book"
    except ValueError as e:
        return f"Failed to add entry: {e}"
    except Exception as e:
        return f"Error adding entry: {e}"


@mcp.tool()
async def addressbook_get_entry(name: str) -> str:
    """Get an entry from the address book by name.

    Args:
        name: Name of the entry to retrieve

    Returns:
        JSON string with entry details or error message
    """
    try:
        book = _get_address_book()
        entry = book.get_entry(name)

        if entry is None:
            return json.dumps({"success": False, "error": f"Entry '{name}' not found"})

        return json.dumps({
            "success": True,
            "entry": {
                "name": entry.name,
                "connection_type": entry.connection_type,
                "address": entry.address,
                "port": entry.port,
                "has_password": entry.password is not None,
                "phone_number": entry.phone_number,
                "email": entry.email,
                "notes": entry.notes,
                "tags": entry.tags,
                "created_at": entry.created_at,
                "updated_at": entry.updated_at
            }
        })
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})


@mcp.tool()
async def addressbook_update_entry(
    name: str,
    address: str = "",
    port: int = 0,
    password: str = "",
    phone_number: str = "",
    email: str = "",
    notes: str = "",
    tags: str = ""
) -> str:
    """Update an existing address book entry.

    Args:
        name: Name of the entry to update
        address: New IP address or RustDesk ID (optional)
        port: New port number (optional, 0 to keep unchanged)
        password: New password (optional)
        phone_number: New phone number (optional)
        email: New email address (optional)
        notes: New notes (optional)
        tags: New comma-separated tags (optional)

    Returns:
        Confirmation message or error
    """
    try:
        book = _get_address_book()

        update_fields = {}
        if address:
            update_fields['address'] = address
        if port > 0:
            update_fields['port'] = port
        if password:
            update_fields['password'] = password
        if phone_number:
            update_fields['phone_number'] = phone_number
        if email:
            update_fields['email'] = email
        if notes:
            update_fields['notes'] = notes
        if tags:
            update_fields['tags'] = [t.strip() for t in tags.split(",")]

        if not update_fields:
            return "No fields specified to update"

        book.update_entry(name, **update_fields)
        return f"Updated entry '{name}'"
    except KeyError as e:
        return f"Entry not found: {e}"
    except Exception as e:
        return f"Failed to update entry: {e}"


@mcp.tool()
async def addressbook_delete_entry(name: str) -> str:
    """Delete an entry from the address book.

    Args:
        name: Name of the entry to delete

    Returns:
        Confirmation message or error
    """
    try:
        book = _get_address_book()
        book.delete_entry(name)
        return f"Deleted entry '{name}' from address book"
    except KeyError as e:
        return f"Entry not found: {e}"
    except Exception as e:
        return f"Failed to delete entry: {e}"


@mcp.tool()
async def addressbook_list_entries(connection_type: str = "", tags: str = "") -> str:
    """List all entries in the address book, optionally filtered.

    Args:
        connection_type: Filter by connection type - 'ip' or 'id' (optional)
        tags: Filter by comma-separated tags (optional, e.g., "work,office")

    Returns:
        JSON string with list of entries
    """
    try:
        book = _get_address_book()

        tag_list = [t.strip() for t in tags.split(",")] if tags else None
        conn_type = connection_type if connection_type else None

        entries = book.list_entries(connection_type=conn_type, tags=tag_list)

        return json.dumps({
            "success": True,
            "count": len(entries),
            "entries": [
                {
                    "name": e.name,
                    "connection_type": e.connection_type,
                    "address": e.address,
                    "port": e.port,
                    "has_password": e.password is not None,
                    "phone_number": e.phone_number,
                    "email": e.email,
                    "tags": e.tags,
                    "created_at": e.created_at
                }
                for e in entries
            ]
        })
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})


@mcp.tool()
async def addressbook_search_entries(query: str) -> str:
    """Search entries by name, address, phone number, or email.

    Args:
        query: Search query (case-insensitive)

    Returns:
        JSON string with matching entries
    """
    try:
        book = _get_address_book()
        entries = book.search_entries(query)

        return json.dumps({
            "success": True,
            "count": len(entries),
            "query": query,
            "entries": [
                {
                    "name": e.name,
                    "connection_type": e.connection_type,
                    "address": e.address,
                    "port": e.port,
                    "phone_number": e.phone_number,
                    "email": e.email,
                    "tags": e.tags
                }
                for e in entries
            ]
        })
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})


@mcp.tool()
async def addressbook_connect(
    name: str,
    rendezvous_server: str = "",
    rendezvous_port: int = 21116,
    licence_key: str = ""
) -> str:
    """Connect to a RustDesk host using an address book entry.

    This tool automatically determines the connection type (IP or ID) based on the entry
    and establishes the connection using the stored credentials.

    Args:
        name: Name of the address book entry to connect to
        rendezvous_server: Rendezvous server for ID connections (optional, uses default if not provided)
        rendezvous_port: Rendezvous server port (default: 21116)
        licence_key: Server licence key for private servers (default: empty)

    Returns:
        Success message with connection details or error
    """
    global _active_client, _connection_type

    try:
        book = _get_address_book()
        entry = book.get_entry(name)

        if entry is None:
            return f"Entry '{name}' not found in address book"

        # Disconnect existing connection if any
        if _active_client is not None:
            try:
                await _active_client.close()
            except Exception:
                pass

        if entry.connection_type == 'ip':
            if entry.password is None:
                return f"Entry '{name}' has no password configured"

            _active_client = await RustDeskClient.connect_from_address_book(name, book)
            _connection_type = "ip"

            if _active_client.is_authenticated:
                return f"Successfully connected to '{name}' ({entry.address}:{entry.port}) via address book (IP connection)"
            else:
                return f"Connected to '{name}' but authentication may have failed"

        elif entry.connection_type == 'id':
            if entry.password is None:
                return f"Entry '{name}' has no password configured"

            _active_client = await RustDeskIDClient.connect_from_address_book(
                name,
                book,
                rendezvous_server=rendezvous_server if rendezvous_server else None,
                rendezvous_port=rendezvous_port,
                licence_key=licence_key
            )
            _connection_type = "id"

            if _active_client.is_authenticated:
                return f"Successfully connected to '{name}' (ID: {entry.address}) via address book (ID connection)"
            else:
                return f"Connected to '{name}' but authentication may have failed"

        else:
            return f"Unknown connection type: {entry.connection_type}"

    except KeyError as e:
        return f"Entry not found: {e}"
    except ValueError as e:
        return f"Invalid entry configuration: {e}"
    except ConnectionError as e:
        return f"Connection failed: {e}"
    except PermissionError as e:
        return f"Authentication failed: {e}"
    except Exception as e:
        return f"Unexpected error: {e}"


@mcp.tool()
async def addressbook_export(filename: str) -> str:
    """Export the address book to a JSON file.

    Args:
        filename: Path to export file (e.g., "addressbook_backup.json")

    Returns:
        Confirmation message or error
    """
    try:
        from pathlib import Path

        book = _get_address_book()
        book.export_to_file(Path(filename))
        return f"Exported address book to {filename} ({len(book)} entries)"
    except Exception as e:
        return f"Failed to export address book: {e}"


@mcp.tool()
async def addressbook_import(filename: str, overwrite: bool = False) -> str:
    """Import entries from a JSON file into the address book.

    Args:
        filename: Path to import file
        overwrite: Whether to overwrite existing entries with same names (default: False)

    Returns:
        Confirmation message with number of entries imported
    """
    try:
        from pathlib import Path

        book = _get_address_book()
        count = book.import_from_file(Path(filename), overwrite=overwrite)
        return f"Imported {count} entries from {filename}"
    except FileNotFoundError:
        return f"File not found: {filename}"
    except Exception as e:
        return f"Failed to import address book: {e}"


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

def main():
    """Run the MCP server."""
    # Use SSE transport for HTTP-based communication (default for Docker deployments)
    # Can be overridden with MCP_TRANSPORT environment variable
    import os
    transport = os.getenv("MCP_TRANSPORT", "sse")
    mcp.run(transport=transport)


if __name__ == "__main__":
    main()
