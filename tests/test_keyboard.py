"""Tests for KeyboardController."""

import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest

from rustdesk_client.keyboard import KeyboardController
from rustdesk_client.protocol import (
    KeyEvent,
    ControlKey,
    KeyboardMode,
)


@pytest.fixture
def mock_send():
    """Create a mock send callback."""
    return AsyncMock()


@pytest.fixture
def keyboard_controller(mock_send):
    """Create a KeyboardController with a mock send callback."""
    return KeyboardController(mock_send)


class TestKeyboardController:
    """Tests for KeyboardController class."""

    @pytest.mark.asyncio
    async def test_init(self, keyboard_controller, mock_send) -> None:
        """Test KeyboardController initialization."""
        assert keyboard_controller._send == mock_send
        assert keyboard_controller._mode == KeyboardMode.MAP
        assert keyboard_controller.pressed_keys == set()

    @pytest.mark.asyncio
    async def test_press_character(self, keyboard_controller, mock_send) -> None:
        """Test pressing a character key."""
        await keyboard_controller.press("a")

        assert mock_send.called
        event = mock_send.call_args[0][0]
        assert isinstance(event, KeyEvent)
        assert event.chr == ord("a")
        assert event.down is True
        assert "a" in keyboard_controller.pressed_keys

    @pytest.mark.asyncio
    async def test_press_control_key(self, keyboard_controller, mock_send) -> None:
        """Test pressing a control key."""
        await keyboard_controller.press("Enter")

        assert mock_send.called
        event = mock_send.call_args[0][0]
        assert isinstance(event, KeyEvent)
        assert event.control_key == ControlKey.ENTER
        assert event.down is True
        assert "Enter" in keyboard_controller.pressed_keys

    @pytest.mark.asyncio
    async def test_release_key(self, keyboard_controller, mock_send) -> None:
        """Test releasing a key."""
        keyboard_controller._pressed_keys.add("a")

        await keyboard_controller.release("a")

        assert mock_send.called
        event = mock_send.call_args[0][0]
        assert isinstance(event, KeyEvent)
        assert event.down is False
        assert "a" not in keyboard_controller.pressed_keys

    @pytest.mark.asyncio
    async def test_click_key(self, keyboard_controller, mock_send) -> None:
        """Test clicking a key (press and release)."""
        await keyboard_controller.click("a")

        assert mock_send.call_count == 2

        # First is press (down=True)
        event1 = mock_send.call_args_list[0][0][0]
        assert event1.down is True

        # Second is release (down=False)
        event2 = mock_send.call_args_list[1][0][0]
        assert event2.down is False

    @pytest.mark.asyncio
    async def test_click_enter(self, keyboard_controller, mock_send) -> None:
        """Test clicking Enter key."""
        await keyboard_controller.press_enter()

        assert mock_send.call_count == 2

        event1 = mock_send.call_args_list[0][0][0]
        assert event1.control_key == ControlKey.ENTER

    @pytest.mark.asyncio
    async def test_click_tab(self, keyboard_controller, mock_send) -> None:
        """Test clicking Tab key."""
        await keyboard_controller.press_tab()

        assert mock_send.call_count == 2

        event1 = mock_send.call_args_list[0][0][0]
        assert event1.control_key == ControlKey.TAB

    @pytest.mark.asyncio
    async def test_click_escape(self, keyboard_controller, mock_send) -> None:
        """Test clicking Escape key."""
        await keyboard_controller.press_escape()

        assert mock_send.call_count == 2

        event1 = mock_send.call_args_list[0][0][0]
        assert event1.control_key == ControlKey.ESCAPE

    @pytest.mark.asyncio
    async def test_click_space(self, keyboard_controller, mock_send) -> None:
        """Test clicking Space key."""
        await keyboard_controller.press_space()

        assert mock_send.call_count == 2

        event1 = mock_send.call_args_list[0][0][0]
        assert event1.control_key == ControlKey.SPACE

    @pytest.mark.asyncio
    async def test_click_backspace(self, keyboard_controller, mock_send) -> None:
        """Test clicking Backspace key."""
        await keyboard_controller.press_backspace()

        assert mock_send.call_count == 2

        event1 = mock_send.call_args_list[0][0][0]
        assert event1.control_key == ControlKey.BACKSPACE

    @pytest.mark.asyncio
    async def test_click_delete(self, keyboard_controller, mock_send) -> None:
        """Test clicking Delete key."""
        await keyboard_controller.press_delete()

        assert mock_send.call_count == 2

        event1 = mock_send.call_args_list[0][0][0]
        assert event1.control_key == ControlKey.DELETE

    @pytest.mark.asyncio
    async def test_arrow_keys(self, keyboard_controller, mock_send) -> None:
        """Test arrow key helpers."""
        await keyboard_controller.arrow_up()
        assert mock_send.call_count == 2

        mock_send.reset_mock()
        await keyboard_controller.arrow_down()
        assert mock_send.call_count == 2

        mock_send.reset_mock()
        await keyboard_controller.arrow_left()
        assert mock_send.call_count == 2

        mock_send.reset_mock()
        await keyboard_controller.arrow_right()
        assert mock_send.call_count == 2

    @pytest.mark.asyncio
    async def test_home_end(self, keyboard_controller, mock_send) -> None:
        """Test Home and End keys."""
        await keyboard_controller.press_home()
        assert mock_send.call_count == 2

        mock_send.reset_mock()
        await keyboard_controller.press_end()
        assert mock_send.call_count == 2

    @pytest.mark.asyncio
    async def test_page_up_down(self, keyboard_controller, mock_send) -> None:
        """Test Page Up and Page Down keys."""
        await keyboard_controller.press_page_up()
        assert mock_send.call_count == 2

        mock_send.reset_mock()
        await keyboard_controller.press_page_down()
        assert mock_send.call_count == 2

    @pytest.mark.asyncio
    async def test_function_key(self, keyboard_controller, mock_send) -> None:
        """Test function key helper."""
        await keyboard_controller.press_function_key(5)

        assert mock_send.call_count == 2

        event1 = mock_send.call_args_list[0][0][0]
        assert event1.control_key == ControlKey.F5

    @pytest.mark.asyncio
    async def test_function_key_invalid(self, keyboard_controller, mock_send) -> None:
        """Test function key with invalid number."""
        with pytest.raises(ValueError):
            await keyboard_controller.press_function_key(13)

    @pytest.mark.asyncio
    async def test_hotkey(self, keyboard_controller, mock_send) -> None:
        """Test hotkey combination."""
        await keyboard_controller.hotkey("Control", "c")

        # Should send: Control down, c down, c up, Control up
        assert mock_send.call_count == 4

        # Check order
        events = [call[0][0] for call in mock_send.call_args_list]
        assert events[0].control_key == ControlKey.CONTROL
        assert events[0].down is True

        assert events[1].chr == ord("c")
        assert events[1].down is True

        assert events[2].chr == ord("c")
        assert events[2].down is False

        assert events[3].control_key == ControlKey.CONTROL
        assert events[3].down is False

    @pytest.mark.asyncio
    async def test_copy_shortcut(self, keyboard_controller, mock_send) -> None:
        """Test copy shortcut."""
        await keyboard_controller.copy()

        assert mock_send.call_count == 4

    @pytest.mark.asyncio
    async def test_paste_shortcut(self, keyboard_controller, mock_send) -> None:
        """Test paste shortcut."""
        await keyboard_controller.paste()

        assert mock_send.call_count == 4

    @pytest.mark.asyncio
    async def test_cut_shortcut(self, keyboard_controller, mock_send) -> None:
        """Test cut shortcut."""
        await keyboard_controller.cut()

        assert mock_send.call_count == 4

    @pytest.mark.asyncio
    async def test_select_all_shortcut(self, keyboard_controller, mock_send) -> None:
        """Test select all shortcut."""
        await keyboard_controller.select_all()

        assert mock_send.call_count == 4

    @pytest.mark.asyncio
    async def test_undo_shortcut(self, keyboard_controller, mock_send) -> None:
        """Test undo shortcut."""
        await keyboard_controller.undo()

        assert mock_send.call_count == 4

    @pytest.mark.asyncio
    async def test_redo_shortcut(self, keyboard_controller, mock_send) -> None:
        """Test redo shortcut."""
        await keyboard_controller.redo()

        assert mock_send.call_count == 4

    @pytest.mark.asyncio
    async def test_type_text(self, keyboard_controller, mock_send) -> None:
        """Test typing text."""
        await keyboard_controller.type("abc")

        # Each character is a click (press + release)
        assert mock_send.call_count == 6

    @pytest.mark.asyncio
    async def test_type_with_newline(self, keyboard_controller, mock_send) -> None:
        """Test typing text with newline."""
        await keyboard_controller.type("ab\nc")

        # "a", "b", "Enter", "c"
        assert mock_send.call_count == 8

    @pytest.mark.asyncio
    async def test_type_char(self, keyboard_controller, mock_send) -> None:
        """Test type_char method."""
        await keyboard_controller.type_char("x")

        assert mock_send.call_count == 2

    @pytest.mark.asyncio
    async def test_type_char_invalid(self, keyboard_controller, mock_send) -> None:
        """Test type_char with invalid input."""
        with pytest.raises(ValueError):
            await keyboard_controller.type_char("abc")

    @pytest.mark.asyncio
    async def test_set_mode(self, keyboard_controller, mock_send) -> None:
        """Test setting keyboard mode."""
        keyboard_controller.set_mode(KeyboardMode.TRANSLATE)
        assert keyboard_controller._mode == KeyboardMode.TRANSLATE

    @pytest.mark.asyncio
    async def test_release_all(self, keyboard_controller, mock_send) -> None:
        """Test release_all method."""
        keyboard_controller._pressed_keys.add("Control")
        keyboard_controller._pressed_keys.add("Shift")

        await keyboard_controller.release_all()

        assert mock_send.call_count == 2
        assert keyboard_controller.pressed_keys == set()

    @pytest.mark.asyncio
    async def test_type_with_tab(self, keyboard_controller, mock_send) -> None:
        """Test typing text with tab character."""
        await keyboard_controller.type("a\tb")

        # "a", "Tab", "b" - each is press + release
        assert mock_send.call_count == 6

    @pytest.mark.asyncio
    async def test_type_with_space(self, keyboard_controller, mock_send) -> None:
        """Test typing text with space character."""
        await keyboard_controller.type("a b")

        # "a", "Space", "b"
        assert mock_send.call_count == 6

    @pytest.mark.asyncio
    async def test_type_with_carriage_return(self, keyboard_controller, mock_send) -> None:
        """Test typing text with carriage return (should be skipped)."""
        await keyboard_controller.type("a\rb")

        # "a", "b" (carriage return is skipped)
        assert mock_send.call_count == 4

    @pytest.mark.asyncio
    async def test_hotkey_string(self, keyboard_controller, mock_send) -> None:
        """Test hotkey from string."""
        await keyboard_controller.hotkey_string("Ctrl+C")

        # Control down, c down, c up, Control up
        assert mock_send.call_count == 4

    @pytest.mark.asyncio
    async def test_hotkey_string_multiple_modifiers(self, keyboard_controller, mock_send) -> None:
        """Test hotkey string with multiple modifiers."""
        await keyboard_controller.hotkey_string("Ctrl+Shift+M")

        # Control down, Shift down, M down, M up, Shift up, Control up
        assert mock_send.call_count == 6

    @pytest.mark.asyncio
    async def test_hotkey_string_empty(self, keyboard_controller, mock_send) -> None:
        """Test hotkey string with empty parts."""
        await keyboard_controller.hotkey_string("")

        # Should not send anything
        assert mock_send.call_count == 0

    @pytest.mark.asyncio
    async def test_press_with_modifier(self, keyboard_controller, mock_send) -> None:
        """Test press_with_modifier method."""
        await keyboard_controller.press_with_modifier("Control", "c")

        # Control down, c down+up, Control up
        assert mock_send.call_count == 4

    @pytest.mark.asyncio
    async def test_parse_key_name_alias(self, keyboard_controller, mock_send) -> None:
        """Test _parse_key_name with aliases."""
        # Test various aliases
        assert keyboard_controller._parse_key_name("ctrl") == "Control"
        assert keyboard_controller._parse_key_name("alt") == "Alt"
        assert keyboard_controller._parse_key_name("shift") == "Shift"
        assert keyboard_controller._parse_key_name("cmd") == "Meta"
        assert keyboard_controller._parse_key_name("esc") == "Escape"
        assert keyboard_controller._parse_key_name("del") == "Delete"

    @pytest.mark.asyncio
    async def test_parse_key_name_function_keys(self, keyboard_controller, mock_send) -> None:
        """Test _parse_key_name with function keys."""
        assert keyboard_controller._parse_key_name("f1") == "F1"
        assert keyboard_controller._parse_key_name("f12") == "F12"
        assert keyboard_controller._parse_key_name("F5") == "F5"

    @pytest.mark.asyncio
    async def test_parse_key_name_arrow_keys(self, keyboard_controller, mock_send) -> None:
        """Test _parse_key_name with arrow keys."""
        assert keyboard_controller._parse_key_name("up") == "Up"
        assert keyboard_controller._parse_key_name("down") == "Down"
        assert keyboard_controller._parse_key_name("left") == "Left"
        assert keyboard_controller._parse_key_name("right") == "Right"

    @pytest.mark.asyncio
    async def test_parse_key_name_single_char(self, keyboard_controller, mock_send) -> None:
        """Test _parse_key_name with single characters."""
        assert keyboard_controller._parse_key_name("a") == "a"
        assert keyboard_controller._parse_key_name("Z") == "Z"
        assert keyboard_controller._parse_key_name("1") == "1"

    @pytest.mark.asyncio
    async def test_parse_key_name_empty(self, keyboard_controller, mock_send) -> None:
        """Test _parse_key_name with empty string."""
        assert keyboard_controller._parse_key_name("") is None

    @pytest.mark.asyncio
    async def test_parse_key_name_proper_key_name(self, keyboard_controller, mock_send) -> None:
        """Test _parse_key_name with proper key names from KEY_MAP."""
        assert keyboard_controller._parse_key_name("Enter") == "Enter"
        assert keyboard_controller._parse_key_name("enter") == "Enter"
        assert keyboard_controller._parse_key_name("BACKSPACE") == "Backspace"
