#!/usr/bin/env python3
"""Mock RustDesk server for testing the Python client.

This server implements the RustDesk WebSocket API protocol for testing purposes.
It handles authentication, mouse events, keyboard events, and screen capture requests.
"""

import asyncio
import json
import logging
from http.server import HTTPServer, SimpleHTTPRequestHandler
import socket
from threading import Thread
import websockets
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Message types
MSG_TYPE_AUTH = 1
MSG_TYPE_AUTH_RESPONSE = 2
MSG_TYPE_MOUSE = 20
MSG_TYPE_KEY = 21
MSG_TYPE_FRAME_REQUEST = 30
MSG_TYPE_FRAME_RESPONSE = 31

# Server state
class MockServerState:
    def __init__(self):
        self.mouse_x = 640
        self.mouse_y = 360
        self.mouse_pressed = set()
        self.keys_pressed = set()
        self.screen_width = 1280
        self.screen_height = 720
        self.screen_counter = 0
        self.logged_actions = []

    def log_action(self, action: str, details: dict = None):
        """Log an action for verification."""
        entry = {"action": action, "details": details or {}}
        self.logged_actions.append(entry)
        logger.info(f"Action: {action} - {details}")

state = MockServerState()


def create_test_screen(width: int = 1280, height: int = 720) -> bytes:
    """Create a test screen image with some content."""
    img = Image.new('RGB', (width, height), color='#2c3e50')
    draw = ImageDraw.Draw(img)

    # Draw some test content
    draw.rectangle([100, 100, 300, 200], fill='#e74c3c', outline='#c0392b', width=3)
    draw.rectangle([400, 150, 600, 250], fill='#3498db', outline='#2980b9', width=3)
    draw.rectangle([200, 300, 500, 400], fill='#2ecc71', outline='#27ae60', width=3)

    # Add text
    try:
        # Try to use a default font
        font = ImageFont.load_default()
    except:
        font = None

    if font:
        draw.text((50, 50), "RustDesk Test Screen", fill='white', font=font)
        draw.text((50, 70), f"Frame: {state.screen_counter}", fill='white', font=font)
        draw.text((50, 90), f"Mouse: ({state.mouse_x}, {state.mouse_y})", fill='white', font=font)

    # Draw mouse cursor position
    cursor_size = 10
    draw.ellipse([
        state.mouse_x - cursor_size,
        state.mouse_y - cursor_size,
        state.mouse_x + cursor_size,
        state.mouse_y + cursor_size
    ], outline='yellow', width=2)

    state.screen_counter += 1

    # Convert to JPEG bytes
    buffer = BytesIO()
    img.save(buffer, format='JPEG', quality=90)
    return buffer.getvalue()


async def handle_message(message: dict) -> dict:
    """Handle an incoming message from the client."""

    msg_type = message.get('type')
    msg_id = message.get('id', 0)

    if msg_type == MSG_TYPE_AUTH:
        # Handle authentication
        password = message.get('password', '')
        success = password == 'test123'  # Test password

        state.log_action('AUTH', {'success': success})

        return {
            'type': MSG_TYPE_AUTH_RESPONSE,
            'id': msg_id,
            'success': success,
            'message': 'Authentication successful' if success else 'Authentication failed'
        }

    elif msg_type == MSG_TYPE_MOUSE:
        # Handle mouse event
        x = message.get('x', 0)
        y = message.get('y', 0)
        event_type = message.get('event_type', 0)
        mask = message.get('mask', 0)

        # Update state
        state.mouse_x = x
        state.mouse_y = y

        action_map = {
            0: 'MOVE',
            1: 'DOWN',
            2: 'UP',
            3: 'WHEEL',
            4: 'TRACKPAD',
            8: 'MOVE_RELATIVE'
        }

        action = action_map.get(event_type, f'UNKNOWN({event_type})')

        if event_type == 1:  # DOWN
            state.mouse_pressed.add(mask)
        elif event_type == 2:  # UP
            state.mouse_pressed.discard(mask)

        state.log_action('MOUSE', {
            'action': action,
            'x': x,
            'y': y,
            'mask': mask,
            'pressed': list(state.mouse_pressed)
        })

        return None  # No response needed for mouse events

    elif msg_type == MSG_TYPE_KEY:
        # Handle keyboard event
        mode = message.get('mode', 0)
        chr_val = message.get('chr', 0)
        code = message.get('code', 0)
        down = message.get('down', False)
        control_key = message.get('control_key')

        key_name = chr(chr_val) if chr_val and chr_val < 128 else f'code:{code}'

        state.log_action('KEY', {
            'mode': mode,
            'key': key_name,
            'control_key': control_key,
            'down': down
        })

        return None  # No response needed for keyboard events

    elif msg_type == MSG_TYPE_FRAME_REQUEST:
        # Handle screen capture request
        display_idx = message.get('display_idx', -1)
        width = message.get('width', 0)
        height = message.get('height', 0)
        quality = message.get('quality', -1)

        # Use requested resolution or default
        screen_w = width if width > 0 else state.screen_width
        screen_h = height if height > 0 else state.screen_height

        state.log_action('FRAME_REQUEST', {
            'display_idx': display_idx,
            'width': screen_w,
            'height': screen_h,
            'quality': quality
        })

        # Create test screen
        screen_data = create_test_screen(screen_w, screen_h)

        return {
            'type': MSG_TYPE_FRAME_RESPONSE,
            'id': msg_id,
            'data': screen_data.hex(),
            'width': screen_w,
            'height': screen_h,
            'format': 3  # JPEG
        }

    else:
        logger.warning(f"Unknown message type: {msg_type}")
        return None


async def handle_client(websocket):
    """Handle a WebSocket client connection."""
    logger.info(f"New client connected from {websocket.remote_address}")
    authenticated = False

    try:
        async for message in websocket:
            try:
                data = json.loads(message)
                logger.info(f"Received: {data.get('type')} - {data.get('id')}")

                response = await handle_message(data)

                if response:
                    await websocket.send(json.dumps(response))
                    logger.info(f"Sent response: {response.get('type')}")

            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON: {e}")
            except Exception as e:
                logger.error(f"Error handling message: {e}")

    except websockets.exceptions.ConnectionClosed:
        logger.info("Client disconnected")
    except Exception as e:
        logger.error(f"Connection error: {e}")


async def start_websocket_server(port: int = 21114):
    """Start the WebSocket server."""
    logger.info(f"Starting Mock RustDesk WebSocket server on port {port}")

    async with websockets.serve(handle_client, "0.0.0.0", port):
        logger.info(f"Server listening on ws://0.0.0.0:{port}")
        await asyncio.Future()  # Run forever


def run_health_check_server(port: int = 8080):
    """Run a simple HTTP health check server."""
    class HealthCheckHandler(SimpleHTTPRequestHandler):
        def do_GET(self):
            if self.path == '/health':
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                response = {
                    'status': 'ok',
                    'logged_actions': len(state.logged_actions),
                    'mouse_position': {'x': state.mouse_x, 'y': state.mouse_y}
                }
                self.wfile.write(json.dumps(response).encode())
            elif self.path == '/actions':
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(state.logged_actions).encode())
            else:
                self.send_response(200)
                self.send_header('Content-type', 'text/plain')
                self.end_headers()
                self.wfile.write(b"Mock RustDesk Server is running!")

    server = HTTPServer(('0.0.0.0', port), HealthCheckHandler)
    logger.info(f"Health check server running on http://0.0.0.0:{port}")
    server.serve_forever()


if __name__ == '__main__':
    import sys

    # Get port from command line or use default
    ws_port = int(sys.argv[1]) if len(sys.argv) > 1 else 21115

    # Start health check server in a separate thread
    health_thread = Thread(target=run_health_check_server, args=(8080,), daemon=True)
    health_thread.start()

    # Start WebSocket server
    try:
        asyncio.run(start_websocket_server(ws_port))
    except KeyboardInterrupt:
        logger.info("Server stopped")
