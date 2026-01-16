#!/usr/bin/env python3
"""Modified mock RustDesk server that captures actual VNC desktop from container."""

import asyncio
import json
import logging
import subprocess
import threading
from http.server import HTTPServer, SimpleHTTPRequestHandler
import websockets
from io import BytesIO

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
        self.logged_actions = []

    def log_action(self, action: str, details: dict = None):
        """Log an action for verification."""
        entry = {"action": action, "details": details or {}}
        self.logged_actions.append(entry)
        logger.info(f"Action: {action} - {details}")

state = MockServerState()


def capture_vnc_screen():
    """Capture the actual VNC desktop from the Docker container."""
    try:
        # Use docker exec to capture screen from container
        result = subprocess.run(
            [
                'docker', 'exec', 'rustdesk-test',
                'bash', '-c',
                'export DISPLAY=:99 && import -window root png:-'
            ],
            capture_output=True,
            timeout=5
        )

        if result.returncode == 0:
            return result.stdout
        else:
            logger.error(f"Capture failed: {result.stderr.decode()}")
            # Return a fallback image
            return create_fallback_image()
    except Exception as e:
        logger.error(f"Error capturing screen: {e}")
        return create_fallback_image()


def create_fallback_image():
    """Create a fallback test image."""
    from PIL import Image, ImageDraw
    img = Image.new('RGB', (1280, 720), color='#2c3e50')
    draw = ImageDraw.Draw(img)
    draw.rectangle([100, 100, 300, 200], fill='#e74c3c')
    draw.rectangle([400, 150, 600, 250], fill='#3498db')
    buffer = BytesIO()
    img.save(buffer, format='JPEG', quality=90)
    return buffer.getvalue()


def send_mouse_to_container(x: int, y: int, button: int, event_type: int):
    """Send mouse event to the VNC container using xdotool."""
    try:
        cmd = ['docker', 'exec', 'rustdesk-test', 'bash', '-c',
               f'export DISPLAY=:99 && xdotool mousemove {x} {y}']

        if event_type == 1:  # DOWN
            if button == 1:
                cmd[-1] += ' click 1'
            elif button == 2:
                cmd[-1] += ' click 3'
            elif button == 3:
                cmd[-1] += ' click 2'
        elif event_type == 0:  # MOVE
            pass  # Already set mousemove

        subprocess.run(cmd, capture_output=True, timeout=2)
    except Exception as e:
        logger.error(f"Error sending mouse: {e}")


def send_key_to_container(key: str):
    """Send key event to the VNC container using xdotool."""
    try:
        subprocess.run([
            'docker', 'exec', 'rustdesk-test', 'bash', '-c',
            f'export DISPLAY=:99 && xdotool key {key}'
        ], capture_output=True, timeout=2)
    except Exception as e:
        logger.error(f"Error sending key: {e}")


async def handle_message(message: dict) -> dict:
    """Handle an incoming message from the client."""
    msg_type = message.get('type')
    msg_id = message.get('id', 0)

    if msg_type == MSG_TYPE_AUTH:
        password = message.get('password', '')
        success = password == 'test123'
        state.log_action('AUTH', {'success': success})
        return {
            'type': MSG_TYPE_AUTH_RESPONSE,
            'id': msg_id,
            'success': success,
            'message': 'Authentication successful' if success else 'Authentication failed'
        }

    elif msg_type == MSG_TYPE_MOUSE:
        x = message.get('x', 0)
        y = message.get('y', 0)
        event_type = message.get('event_type', 0)
        mask = message.get('mask', 0)

        state.mouse_x = x
        state.mouse_y = y

        # Send to actual container
        send_mouse_to_container(x, y, mask, event_type)

        action_map = {
            0: 'MOVE',
            1: 'DOWN',
            2: 'UP',
            3: 'WHEEL',
            4: 'TRACKPAD',
            8: 'MOVE_RELATIVE'
        }
        action = action_map.get(event_type, f'UNKNOWN({event_type})')
        state.log_action('MOUSE', {'action': action, 'x': x, 'y': y, 'mask': mask})
        return None

    elif msg_type == MSG_TYPE_KEY:
        mode = message.get('mode', 0)
        chr_val = message.get('chr', 0)
        code = message.get('code', 0)
        down = message.get('down', False)

        # Map common keys to xdotool keys
        key_map = {
            0: 'Alt',
            1: 'Control',
            2: 'Shift',
            17: 'Escape',
            18: 'space',
            19: 'Return',
            20: 'Backspace',
        }

        key_name = None
        if chr_val and chr_val < 128:
            key_name = chr(chr_val)
        elif code in key_map:
            key_name = key_map[code]

        if key_name and down:
            send_key_to_container(key_name)

        state.log_action('KEY', {'key': key_name or f'code:{code}', 'down': down})
        return None

    elif msg_type == MSG_TYPE_FRAME_REQUEST:
        display_idx = message.get('display_idx', -1)
        width = message.get('width', 0)
        height = message.get('height', 0)
        quality = message.get('quality', -1)

        screen_w = width if width > 0 else state.screen_width
        screen_h = height if height > 0 else state.screen_height

        state.log_action('FRAME_REQUEST', {
            'display_idx': display_idx,
            'width': screen_w,
            'height': screen_h,
            'quality': quality
        })

        # Capture actual VNC screen
        screen_data = capture_vnc_screen()

        return {
            'type': MSG_TYPE_FRAME_RESPONSE,
            'id': msg_id,
            'data': screen_data.hex(),
            'width': screen_w,
            'height': screen_h,
            'format': 3  # JPEG
        }

    return None


async def handle_client(websocket):
    """Handle a WebSocket client connection."""
    logger.info(f"New client connected from {websocket.remote_address}")

    try:
        async for message in websocket:
            try:
                data = json.loads(message)
                logger.info(f"Received: {data.get('type')} - {data.get('id')}")
                response = await handle_message(data)
                if response:
                    await websocket.send(json.dumps(response))
            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON: {e}")
            except Exception as e:
                logger.error(f"Error handling message: {e}")
    except websockets.exceptions.ConnectionClosed:
        logger.info("Client disconnected")
    except Exception as e:
        logger.error(f"Connection error: {e}")


async def start_websocket_server(port: int = 21116):
    """Start the WebSocket server."""
    logger.info(f"Starting Mock RustDesk WebSocket server on port {port}")
    async with websockets.serve(handle_client, "0.0.0.0", port):
        logger.info(f"Server listening on ws://0.0.0.0:{port}")
        await asyncio.Future()


def run_health_check_server(port: int = 8081):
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
    ws_port = int(sys.argv[1]) if len(sys.argv) > 1 else 21116

    # Start health check server in a separate thread
    health_thread = Thread(target=run_health_check_server, args=(8081,), daemon=True)
    health_thread.start()

    # Start WebSocket server
    try:
        asyncio.run(start_websocket_server(ws_port))
    except KeyboardInterrupt:
        logger.info("Server stopped")
