#!/usr/bin/env python3
"""Integration tests for RustDesk Python client.

These tests connect to a running mock RustDesk server and test all functionality.
"""

import asyncio
import pytest
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rustdesk_client import RustDeskClient
from rustdesk_client.protocol import MouseEventType, MouseButton, KeyboardMode

# Test server configuration
TEST_HOST = "localhost"
TEST_PORT = 21115
TEST_PASSWORD = "test123"
TIMEOUT = 5


class TestConnection:
    """Test connection functionality."""

    @pytest.mark.asyncio
    async def test_connect_and_authenticate(self):
        """Test connecting and authenticating to the server."""
        client = await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        )

        assert client.is_connected
        assert client.is_authenticated

        await client.close()

    @pytest.mark.asyncio
    async def test_wrong_password(self):
        """Test connection with wrong password."""
        with pytest.raises(ConnectionError, match="Authentication failed"):
            await RustDeskClient.connect(
                host=TEST_HOST,
                password="wrongpassword",
                port=TEST_PORT,
                timeout=TIMEOUT
            )

    @pytest.mark.asyncio
    async def test_context_manager(self):
        """Test using client as async context manager."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            assert client.is_connected
            assert client.is_authenticated

        # Connection should be closed after exiting context
        assert not client.is_connected


class TestMouseControl:
    """Test mouse control functionality."""

    @pytest.mark.asyncio
    async def test_mouse_move_to(self):
        """Test moving mouse to absolute position."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.mouse.move_to(500, 300)
            assert client.mouse.position == (500, 300)

    @pytest.mark.asyncio
    async def test_mouse_move_relative(self):
        """Test moving mouse relatively."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.mouse.move_to(100, 100)
            await client.mouse.move_relative(50, -25)
            assert client.mouse.position == (150, 75)

    @pytest.mark.asyncio
    async def test_left_click(self):
        """Test left click."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.mouse.left_click()
            # No button should be pressed after a click
            assert MouseButton.LEFT not in client.mouse.pressed_buttons

    @pytest.mark.asyncio
    async def test_right_click(self):
        """Test right click."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.mouse.right_click()

    @pytest.mark.asyncio
    async def test_middle_click(self):
        """Test middle click."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.mouse.middle_click()

    @pytest.mark.asyncio
    async def test_double_click(self):
        """Test double click."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.mouse.click(MouseButton.LEFT, count=2)

    @pytest.mark.asyncio
    async def test_press_and_hold(self):
        """Test press and hold mouse button."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.mouse.hold_left()
            assert MouseButton.LEFT in client.mouse.pressed_buttons

            await client.mouse.release_left()
            assert MouseButton.LEFT not in client.mouse.pressed_buttons

    @pytest.mark.asyncio
    async def test_scroll(self):
        """Test mouse scrolling."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.mouse.scroll_up(5)
            await client.mouse.scroll_down(3)

    @pytest.mark.asyncio
    async def test_release_all(self):
        """Test releasing all pressed buttons."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            # Press multiple buttons
            await client.mouse.hold_left()
            await client.mouse.hold_right()

            assert len(client.mouse.pressed_buttons) == 2

            # Release all
            await client.mouse.release_all()
            assert len(client.mouse.pressed_buttons) == 0


class TestKeyboardInput:
    """Test keyboard input functionality."""

    @pytest.mark.asyncio
    async def test_type_character(self):
        """Test typing a character."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.keyboard.type_char('a')
            await client.keyboard.type_char('Z')

    @pytest.mark.asyncio
    async def test_type_text(self):
        """Test typing text."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.keyboard.type("Hello, World!")

    @pytest.mark.asyncio
    async def test_press_enter(self):
        """Test pressing Enter key."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.keyboard.press_enter()

    @pytest.mark.asyncio
    async def test_press_tab(self):
        """Test pressing Tab key."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.keyboard.press_tab()

    @pytest.mark.asyncio
    async def test_press_escape(self):
        """Test pressing Escape key."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.keyboard.press_escape()

    @pytest.mark.asyncio
    async def test_press_space(self):
        """Test pressing Space key."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.keyboard.press_space()

    @pytest.mark.asyncio
    async def test_press_backspace(self):
        """Test pressing Backspace key."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.keyboard.press_backspace()

    @pytest.mark.asyncio
    async def test_arrow_keys(self):
        """Test arrow keys."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.keyboard.arrow_up()
            await client.keyboard.arrow_down()
            await client.keyboard.arrow_left()
            await client.keyboard.arrow_right()

    @pytest.mark.asyncio
    async def test_function_keys(self):
        """Test function keys."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.keyboard.press_function_key(5)
            await client.keyboard.press_function_key(12)

    @pytest.mark.asyncio
    async def test_hotkey(self):
        """Test hotkey combinations."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.keyboard.hotkey('Control', 'c')
            await client.keyboard.hotkey('Control', 'v')

    @pytest.mark.asyncio
    async def test_copy_shortcut(self):
        """Test copy shortcut."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.keyboard.copy()

    @pytest.mark.asyncio
    async def test_paste_shortcut(self):
        """Test paste shortcut."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.keyboard.paste()

    @pytest.mark.asyncio
    async def test_cut_shortcut(self):
        """Test cut shortcut."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.keyboard.cut()

    @pytest.mark.asyncio
    async def test_select_all_shortcut(self):
        """Test select all shortcut."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.keyboard.select_all()

    @pytest.mark.asyncio
    async def test_type_with_newline(self):
        """Test typing text with newlines."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.keyboard.type("Line 1\nLine 2\nLine 3")

    @pytest.mark.asyncio
    async def test_type_with_delay(self):
        """Test typing text with delay."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            await client.keyboard.type("Slow", delay=0.01)


class TestScreenCapture:
    """Test screen capture functionality."""

    @pytest.mark.asyncio
    async def test_capture_frame(self):
        """Test capturing a screen frame."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            frame = await client.screen.capture()
            assert frame.width > 0
            assert frame.height > 0
            assert len(frame.data) > 0

    @pytest.mark.asyncio
    async def test_capture_as_image(self):
        """Test capturing screen as PIL Image."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            img = await client.screen.capture_as_image()
            assert img.size[0] > 0
            assert img.size[1] > 0
            assert img.mode == 'RGB'

    @pytest.mark.asyncio
    async def test_capture_with_resolution(self):
        """Test capturing with specific resolution."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            img = await client.screen.capture_as_image(width=640, height=480)
            assert img.size == (640, 480)

    @pytest.mark.asyncio
    async def test_capture_thumbnail(self):
        """Test capturing thumbnail."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            img = await client.screen.capture_as_image(width=320, height=240)
            assert img.size == (320, 240)

    @pytest.mark.asyncio
    async def test_capture_primary_display(self):
        """Test capturing primary display."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            frame = await client.screen.capture_primary()
            assert frame.width > 0


class TestCombinedOperations:
    """Test combined operations."""

    @pytest.mark.asyncio
    async def test_draw_rectangle(self):
        """Test drawing a rectangle with mouse."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            # Move to start position
            await client.mouse.move_to(100, 100)

            # Hold left button
            await client.mouse.hold_left()

            # Drag to end position
            await client.mouse.move_to(300, 200)

            # Release button
            await client.mouse.release_left()

    @pytest.mark.asyncio
    async def test_form_filling(self):
        """Test filling a form with keyboard."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            # Type name
            await client.keyboard.type("John Doe")
            await client.keyboard.press_tab()

            # Type email
            await client.keyboard.type("john@example.com")
            await client.keyboard.press_tab()

            # Type password
            await client.keyboard.type("password123")
            await client.keyboard.press_enter()

    @pytest.mark.asyncio
    async def test_screenshot_and_click(self):
        """Test taking screenshot and clicking."""
        async with await RustDeskClient.connect(
            host=TEST_HOST,
            password=TEST_PASSWORD,
            port=TEST_PORT,
            timeout=TIMEOUT
        ) as client:
            # Take screenshot
            img = await client.screen.capture_as_image()

            # Click somewhere
            await client.mouse.move_to(100, 100)
            await client.mouse.left_click()


if __name__ == '__main__':
    # Run tests
    pytest.main([__file__, '-v', '-s'])
