"""Tests for keyboard controller functionality.

Tests keyboard input, key sequences, and special key combinations.
"""

import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

# Add parent directory to path to import from rustdesk_client package
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

from rustdesk_client.keyboard import KeyboardController
from rustdesk_client.protocol import KeyEvent, KeyboardMode


class TestKeyboardController:
    """Test the KeyboardController class."""

    @pytest.fixture
    def send_callback(self):
        """Create a mock send callback."""
        return AsyncMock()

    @pytest.fixture
    def keyboard(self, send_callback):
        """Create a KeyboardController instance."""
        return KeyboardController(send_callback)

    @pytest.mark.asyncio
    async def test_press(self, keyboard, send_callback):
        """Test pressing a key."""
        await keyboard.press('Control')

        assert send_callback.called
        event = send_callback.call_args[0][0]
        assert isinstance(event, KeyEvent)
        assert event.down is True
        assert 'Control' in keyboard.pressed_keys

    @pytest.mark.asyncio
    async def test_release(self, keyboard, send_callback):
        """Test releasing a key."""
        await keyboard.press('Control')
        await keyboard.release('Control')

        assert send_callback.call_count == 2
        assert 'Control' not in keyboard.pressed_keys

    @pytest.mark.asyncio
    async def test_click(self, keyboard, send_callback):
        """Test clicking a key (press and release)."""
        await keyboard.click('a')

        assert send_callback.call_count == 2
        assert 'a' not in keyboard.pressed_keys

    @pytest.mark.asyncio
    async def test_hotkey(self, keyboard, send_callback):
        """Test hotkey combination."""
        await keyboard.hotkey('Control', 'c')

        # Should have 4 calls: Control down, c down, c up, Control up
        assert send_callback.call_count == 4

    @pytest.mark.asyncio
    async def test_hotkey_string_ctrl_c(self, keyboard, send_callback):
        """Test hotkey_string with Ctrl+C."""
        await keyboard.hotkey_string('Ctrl+C')

        # Should have 4 calls
        assert send_callback.call_count == 4

    @pytest.mark.asyncio
    async def test_hotkey_string_control_shift_m(self, keyboard, send_callback):
        """Test hotkey_string with Control+Shift+M."""
        await keyboard.hotkey_string('Control+Shift+M')

        # Should have 6 calls: Control down, Shift down, M down, M up, Shift up, Control up
        assert send_callback.call_count == 6

    @pytest.mark.asyncio
    async def test_hotkey_string_alt_f4(self, keyboard, send_callback):
        """Test hotkey_string with Alt+F4."""
        await keyboard.hotkey_string('Alt+F4')

        # Should have 4 calls
        assert send_callback.call_count == 4

    @pytest.mark.asyncio
    async def test_hotkey_string_spaces(self, keyboard, send_callback):
        """Test hotkey_string with spaces around keys."""
        await keyboard.hotkey_string(' Ctrl + Shift + T ')

        # Should handle spaces correctly
        assert send_callback.call_count == 6

    def test_parse_key_name_ctrl_alias(self, keyboard):
        """Test parsing Ctrl alias."""
        assert keyboard._parse_key_name('Ctrl') == 'Control'
        assert keyboard._parse_key_name('ctrl') == 'Control'
        assert keyboard._parse_key_name('CONTROL') == 'Control'

    def test_parse_key_name_shift_alias(self, keyboard):
        """Test parsing Shift alias."""
        assert keyboard._parse_key_name('Shift') == 'Shift'
        assert keyboard._parse_key_name('shift') == 'Shift'

    def test_parse_key_name_alt_alias(self, keyboard):
        """Test parsing Alt alias."""
        assert keyboard._parse_key_name('Alt') == 'Alt'
        assert keyboard._parse_key_name('alt') == 'Alt'

    def test_parse_key_name_meta_aliases(self, keyboard):
        """Test parsing Meta/Win/Cmd aliases."""
        assert keyboard._parse_key_name('Meta') == 'Meta'
        assert keyboard._parse_key_name('Win') == 'Meta'
        assert keyboard._parse_key_name('Cmd') == 'Meta'
        assert keyboard._parse_key_name('cmd') == 'Meta'

    def test_parse_key_name_function_keys(self, keyboard):
        """Test parsing function keys."""
        assert keyboard._parse_key_name('f1') == 'F1'
        assert keyboard._parse_key_name('F5') == 'F5'
        assert keyboard._parse_key_name('f12') == 'F12'

    def test_parse_key_name_arrows(self, keyboard):
        """Test parsing arrow keys."""
        assert keyboard._parse_key_name('Up') == 'Up'
        assert keyboard._parse_key_name('down') == 'Down'
        assert keyboard._parse_key_name('Left') == 'Left'
        assert keyboard._parse_key_name('RIGHT') == 'Right'

    def test_parse_key_name_special_keys(self, keyboard):
        """Test parsing special keys with aliases."""
        assert keyboard._parse_key_name('esc') == 'Escape'
        assert keyboard._parse_key_name('del') == 'Delete'
        assert keyboard._parse_key_name('ins') == 'Insert'
        assert keyboard._parse_key_name('pgup') == 'PageUp'
        assert keyboard._parse_key_name('pgdn') == 'PageDown'
        assert keyboard._parse_key_name('home') == 'Home'
        assert keyboard._parse_key_name('end') == 'End'
        assert keyboard._parse_key_name('tab') == 'Tab'
        assert keyboard._parse_key_name('enter') == 'Enter'
        assert keyboard._parse_key_name('return') == 'Enter'
        assert keyboard._parse_key_name('space') == 'Space'
        assert keyboard._parse_key_name('backspace') == 'Backspace'

    def test_parse_key_name_single_char(self, keyboard):
        """Test parsing single character keys."""
        assert keyboard._parse_key_name('a') == 'a'
        assert keyboard._parse_key_name('Z') == 'Z'
        assert keyboard._parse_key_name('5') == '5'

    def test_parse_key_name_invalid(self, keyboard):
        """Test parsing invalid key names."""
        assert keyboard._parse_key_name('') is None
        assert keyboard._parse_key_name('INVALID') is None

    @pytest.mark.asyncio
    async def test_type(self, keyboard, send_callback):
        """Test typing text."""
        await keyboard.type('Hello')

        # Each character is a click (press + release)
        assert send_callback.call_count == 10  # 5 chars * 2

    @pytest.mark.asyncio
    async def test_type_with_newline(self, keyboard, send_callback):
        """Test typing text with newline."""
        await keyboard.type('Hi\n')

        # H, i, Enter = 3 clicks = 6 calls
        assert send_callback.call_count == 6

    @pytest.mark.asyncio
    async def test_copy_shortcut(self, keyboard, send_callback):
        """Test copy shortcut."""
        await keyboard.copy()

        # Control down, c down, c up, Control up
        assert send_callback.call_count == 4

    @pytest.mark.asyncio
    async def test_paste_shortcut(self, keyboard, send_callback):
        """Test paste shortcut."""
        await keyboard.paste()

        assert send_callback.call_count == 4

    @pytest.mark.asyncio
    async def test_cut_shortcut(self, keyboard, send_callback):
        """Test cut shortcut."""
        await keyboard.cut()

        assert send_callback.call_count == 4

    @pytest.mark.asyncio
    async def test_select_all_shortcut(self, keyboard, send_callback):
        """Test select all shortcut."""
        await keyboard.select_all()

        assert send_callback.call_count == 4

    @pytest.mark.asyncio
    async def test_undo_shortcut(self, keyboard, send_callback):
        """Test undo shortcut."""
        await keyboard.undo()

        assert send_callback.call_count == 4

    @pytest.mark.asyncio
    async def test_redo_shortcut(self, keyboard, send_callback):
        """Test redo shortcut."""
        await keyboard.redo()

        assert send_callback.call_count == 4

    @pytest.mark.asyncio
    async def test_release_all(self, keyboard, send_callback):
        """Test releasing all pressed keys."""
        await keyboard.press('Control')
        await keyboard.press('Shift')
        await keyboard.press('a')

        assert len(keyboard.pressed_keys) == 3

        await keyboard.release_all()

        assert len(keyboard.pressed_keys) == 0
        # 3 presses + 3 releases
        assert send_callback.call_count == 6

    def test_set_mode(self, keyboard):
        """Test setting keyboard mode."""
        keyboard.set_mode(KeyboardMode.TRANSLATE)
        assert keyboard._mode == KeyboardMode.TRANSLATE

        keyboard.set_mode(KeyboardMode.MAP)
        assert keyboard._mode == KeyboardMode.MAP

    @pytest.mark.asyncio
    async def test_press_function_key(self, keyboard, send_callback):
        """Test pressing function keys."""
        await keyboard.press_function_key(5)

        assert send_callback.called
        # F5 is valid

    @pytest.mark.asyncio
    async def test_press_function_key_invalid(self, keyboard):
        """Test pressing invalid function key."""
        with pytest.raises(ValueError):
            await keyboard.press_function_key(0)

        with pytest.raises(ValueError):
            await keyboard.press_function_key(13)
