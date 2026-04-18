"""Tests for MouseController."""

import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest

from rustdesk_client.mouse import MouseController
from rustdesk_client.protocol import (
    MouseEvent,
    MouseEventType,
    MouseButton,
)


@pytest.fixture
def mock_send():
    """Create a mock send callback."""
    return AsyncMock()


@pytest.fixture
def mouse_controller(mock_send):
    """Create a MouseController with a mock send callback."""
    return MouseController(mock_send)


class TestMouseController:
    """Tests for MouseController class."""

    @pytest.mark.asyncio
    async def test_init(self, mouse_controller, mock_send) -> None:
        """Test MouseController initialization."""
        assert mouse_controller._send == mock_send
        assert mouse_controller._current_x == 0
        assert mouse_controller._current_y == 0
        assert mouse_controller.pressed_buttons == set()

    @pytest.mark.asyncio
    async def test_move_to(self, mouse_controller, mock_send) -> None:
        """Test moving mouse to a position."""
        await mouse_controller.move_to(100, 200)

        # Check that send was called
        assert mock_send.called
        event = mock_send.call_args[0][0]
        assert isinstance(event, MouseEvent)
        assert event.x == 100
        assert event.y == 200
        assert event.event_type == MouseEventType.MOVE.value

        # Check position updated
        assert mouse_controller.position == (100, 200)

    @pytest.mark.asyncio
    async def test_move_relative(self, mouse_controller, mock_send) -> None:
        """Test moving mouse relative to current position."""
        mouse_controller._current_x = 100
        mouse_controller._current_y = 200

        await mouse_controller.move_relative(10, -5)

        # Check that send was called
        assert mock_send.called
        event = mock_send.call_args[0][0]
        assert isinstance(event, MouseEvent)
        assert event.x == 10
        assert event.y == -5
        assert event.event_type == MouseEventType.MOVE_RELATIVE.value

        # Check position updated
        assert mouse_controller.position == (110, 195)

    @pytest.mark.asyncio
    async def test_click_left(self, mouse_controller, mock_send) -> None:
        """Test left click.

        The mask encodes both button AND event type:
        - Bits 0-4: button value (1=left, 2=right, 4=middle)
        - Bit 8 (0x100): DOWN event
        - Bit 9 (0x200): UP event
        """
        await mouse_controller.click(MouseButton.LEFT)

        # Should send two events: down and up
        assert mock_send.call_count == 2

        # First call is button down: mask = 1 | 0x100 = 0x101
        event1 = mock_send.call_args_list[0][0][0]
        assert event1.event_type == MouseEventType.DOWN.value
        assert event1.mask == MouseButton.LEFT.value | 0x100

        # Second call is button up: mask = 1 | 0x200 = 0x201
        event2 = mock_send.call_args_list[1][0][0]
        assert event2.event_type == MouseEventType.UP.value
        assert event2.mask == MouseButton.LEFT.value | 0x200

    @pytest.mark.asyncio
    async def test_click_right(self, mouse_controller, mock_send) -> None:
        """Test right click."""
        await mouse_controller.right_click()

        assert mock_send.call_count == 2

        # Check button down: mask = 2 | 0x100 = 0x102
        event1 = mock_send.call_args_list[0][0][0]
        assert event1.mask == MouseButton.RIGHT.value | 0x100

    @pytest.mark.asyncio
    async def test_double_click(self, mouse_controller, mock_send) -> None:
        """Test double click."""
        await mouse_controller.click(MouseButton.LEFT, count=2)

        # Should send 4 events: down, up, down, up
        assert mock_send.call_count == 4

    @pytest.mark.asyncio
    async def test_press_and_release(self, mouse_controller, mock_send) -> None:
        """Test press and release separately."""
        await mouse_controller.press(MouseButton.LEFT)

        assert mock_send.call_count == 1
        assert MouseButton.LEFT in mouse_controller.pressed_buttons

        event1 = mock_send.call_args_list[0][0][0]
        assert event1.event_type == MouseEventType.DOWN.value

        await mouse_controller.release(MouseButton.LEFT)

        assert mock_send.call_count == 2
        assert MouseButton.LEFT not in mouse_controller.pressed_buttons

        event2 = mock_send.call_args_list[1][0][0]
        assert event2.event_type == MouseEventType.UP.value

    @pytest.mark.asyncio
    async def test_hold_left(self, mouse_controller, mock_send) -> None:
        """Test hold_left helper."""
        await mouse_controller.hold_left()

        assert mock_send.call_count == 1
        assert MouseButton.LEFT in mouse_controller.pressed_buttons

    @pytest.mark.asyncio
    async def test_hold_right(self, mouse_controller, mock_send) -> None:
        """Test hold_right helper."""
        await mouse_controller.hold_right()

        assert mock_send.call_count == 1
        assert MouseButton.RIGHT in mouse_controller.pressed_buttons

    @pytest.mark.asyncio
    async def test_release_left(self, mouse_controller, mock_send) -> None:
        """Test release_left helper."""
        mouse_controller._pressed_buttons.add(MouseButton.LEFT)

        await mouse_controller.release_left()

        assert mock_send.call_count == 1
        assert MouseButton.LEFT not in mouse_controller.pressed_buttons

    @pytest.mark.asyncio
    async def test_scroll(self, mouse_controller, mock_send) -> None:
        """Test scrolling.

        For WHEEL events, the scroll delta is encoded in the mask as a scaled value.
        The delta is scaled by 120 (standard scroll unit).
        """
        await mouse_controller.scroll(5)

        assert mock_send.called
        event = mock_send.call_args[0][0]
        assert event.event_type == MouseEventType.WHEEL.value
        # Scroll delta is scaled by 120 and encoded in mask
        assert event.mask == 5 * 120

    @pytest.mark.asyncio
    async def test_scroll_up(self, mouse_controller, mock_send) -> None:
        """Test scroll_up helper."""
        await mouse_controller.scroll_up(3)

        assert mock_send.called
        event = mock_send.call_args[0][0]
        assert event.mask == 3 * 120

    @pytest.mark.asyncio
    async def test_scroll_down(self, mouse_controller, mock_send) -> None:
        """Test scroll_down helper."""
        await mouse_controller.scroll_down(3)

        assert mock_send.called
        event = mock_send.call_args[0][0]
        # Negative delta for scroll down, scaled by 120
        # Note: 16-bit mask, so we check lower 16 bits
        expected = (-3 * 120) & 0xFFFF
        assert event.mask == expected

    @pytest.mark.asyncio
    async def test_middle_click(self, mouse_controller, mock_send) -> None:
        """Test middle click."""
        await mouse_controller.middle_click()

        assert mock_send.call_count == 2

        # Middle button down: mask = 3 | 0x100 = 0x103
        event1 = mock_send.call_args_list[0][0][0]
        assert event1.mask == MouseButton.MIDDLE.value | 0x100

    @pytest.mark.asyncio
    async def test_release_all(self, mouse_controller, mock_send) -> None:
        """Test release_all with multiple pressed buttons."""
        mouse_controller._pressed_buttons.add(MouseButton.LEFT)
        mouse_controller._pressed_buttons.add(MouseButton.RIGHT)

        await mouse_controller.release_all()

        # Should send 2 release events
        assert mock_send.call_count == 2
        assert mouse_controller.pressed_buttons == set()
