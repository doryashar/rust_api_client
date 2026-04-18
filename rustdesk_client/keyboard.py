"""Keyboard controller for RustDesk remote control.

Provides methods for sending keyboard events including key presses,
holds, releases, and text input.
"""

import re
from typing import Optional

from rustdesk_client.protocol import (
    KeyEvent,
    ControlKey,
    KeyboardMode,
    create_key_event,
)


class KeyboardController:
    """Controller for sending keyboard events to a RustDesk host.

    This class provides methods to control the remote keyboard through
    a connected RustDesk session.
    """

    def __init__(self, send_callback):
        """Initialize the keyboard controller.

        Args:
            send_callback: Async function to send key events to the host.
                          Should accept a KeyEvent object.
        """
        self._send = send_callback
        self._mode = KeyboardMode.MAP
        self._pressed_keys: set[str] = set()

    async def press(self, key: str) -> None:
        """Press and hold a key (without releasing).

        Args:
            key: Key name (e.g., 'a', 'Enter', 'Control', 'F1')

        Example:
            >>> await keyboard.press('Control')
            >>> await keyboard.press('a')
            >>> await keyboard.release('a')
            >>> await keyboard.release('Control')
        """
        event = create_key_event(key, down=True, mode=self._mode)
        await self._send(event)
        self._add_pressed_key(key)

    async def release(self, key: str) -> None:
        """Release a currently pressed key.

        Args:
            key: Key name (e.g., 'a', 'Enter', 'Control')

        Example:
            >>> await keyboard.release('Control')
        """
        event = create_key_event(key, down=False, mode=self._mode)
        await self._send(event)
        self._remove_pressed_key(key)

    async def click(self, key: str) -> None:
        """Press and release a key (a complete key click).

        Args:
            key: Key name (e.g., 'a', 'Enter', 'Space')

        Example:
            >>> await keyboard.click('a')  # Type 'a'
            >>> await keyboard.click('Enter')  # Press Enter
        """
        await self.press(key)
        await self.release(key)

    async def type(self, text: str, delay: float = 0.01) -> None:
        """Type a string of text.

        Args:
            text: The text to type
            delay: Optional delay between keystrokes in seconds

        Example:
            >>> await keyboard.type('Hello, World!')
            >>> await keyboard.type('Multiple lines\\nWith delay', delay=0.05)
        """
        import asyncio

        for char in text:
            if char == "\n":
                await self.click("Enter")
            elif char == "\t":
                await self.click("Tab")
            elif char == " ":
                await self.click("Space")
            elif char == "\r":
                pass  # Skip carriage return
            else:
                await self.click(char)
            if delay > 0:
                await asyncio.sleep(delay)

    async def type_char(self, char: str) -> None:
        """Type a single character.

        Args:
            char: Single character to type

        Example:
            >>> await keyboard.type_char('a')
        """
        if len(char) != 1:
            raise ValueError("char must be a single character")
        await self.click(char)

    async def hotkey(self, *keys: str) -> None:
        """Press a combination of keys (hotkey/shortcut).

        Keys are pressed in order, then released in reverse order.

        Args:
            *keys: Key names to press together

        Example:
            >>> await keyboard.hotkey('Control', 'c')  # Copy
            >>> await keyboard.hotkey('Control', 'Shift', 't')  # Reopen tab
            >>> await keyboard.hotkey('Alt', 'F4')  # Close window
        """
        # Press all keys in order
        for key in keys:
            await self.press(key)
        # Release in reverse order
        for key in reversed(keys):
            await self.release(key)

    # Key sequence aliases for parsing string sequences
    _KEY_ALIASES: dict[str, str] = {
        "ctrl": "Control",
        "control": "Control",
        "shift": "Shift",
        "alt": "Alt",
        "meta": "Meta",
        "cmd": "Meta",
        "win": "Meta",
        "option": "Alt",
        "del": "Delete",
        "esc": "Escape",
        "ins": "Insert",
        "pgup": "PageUp",
        "pgdn": "PageDown",
        "pagedown": "PageDown",
        "home": "Home",
        "end": "End",
        "tab": "Tab",
        "enter": "Enter",
        "return": "Enter",
        "space": "Space",
        "backspace": "Backspace",
        "bspc": "Backspace",
        "caps": "CapsLock",
        "numlock": "NumLock",
    }

    async def hotkey_string(self, sequence: str) -> None:
        """Press a key combination from a string format.

        Supports common keyboard shortcut formats like:
        - "Ctrl+C"
        - "Control+Shift+M"
        - "Alt+F4"
        - "Ctrl+Shift+T"
        - "Cmd+C" (Mac-style)

        Modifiers are pressed in order and released in reverse.

        Args:
            sequence: Key combination string (e.g., "Ctrl+Shift+M")

        Example:
            >>> await keyboard.hotkey_string("Ctrl+C")  # Copy
            >>> await keyboard.hotkey_string("Control+Shift+M")  # Mute in some apps
            >>> await keyboard.hotkey_string("Alt+F4")  # Close window
        """
        # Split by + and parse each key
        parts = [part.strip() for part in sequence.split("+")]
        keys: list[str] = []

        for part in parts:
            key = self._parse_key_name(part)
            if key:
                keys.append(key)

        if keys:
            await self.hotkey(*keys)

    def _parse_key_name(self, key: str) -> Optional[str]:
        """Parse a key name from various formats.

        Args:
            key: Raw key name string

        Returns:
            Normalized key name or None if invalid
        """
        if not key:
            return None

        # Convert to lowercase for case-insensitive matching
        key_lower = key.lower()

        # Check aliases first
        if key_lower in self._KEY_ALIASES:
            return self._KEY_ALIASES[key_lower]

        # Check for function keys (F1-F12)
        if re.match(r"^f\d{1,2}$", key_lower):
            return key.upper()

        # Check for arrow keys
        if key_lower in ("up", "down", "left", "right"):
            return key_lower.capitalize()

        # Single character keys
        if len(key) == 1:
            return key

        # Already a proper key name (case-insensitive check against protocol)
        from rustdesk_client.protocol import KEY_MAP

        for key_val, key_name in KEY_MAP.items():
            if key_name.lower() == key_lower:
                return key_name

        return None

    async def press_with_modifier(self, modifier: str, key: str) -> None:
        """Press a key while holding a modifier key.

        Args:
            modifier: Modifier key name (e.g., 'Control', 'Shift', 'Alt')
            key: Key to press (e.g., 'c', 'v', 's')

        Example:
            >>> await keyboard.press_with_modifier('Control', 'c')  # Copy
        """
        await self.press(modifier)
        await self.click(key)
        await self.release(modifier)

    async def press_enter(self) -> None:
        """Press the Enter key.

        Example:
            >>> await keyboard.press_enter()
        """
        await self.click("Enter")

    async def press_tab(self) -> None:
        """Press the Tab key.

        Example:
            >>> await keyboard.press_tab()
        """
        await self.click("Tab")

    async def press_escape(self) -> None:
        """Press the Escape key.

        Example:
            >>> await keyboard.press_escape()
        """
        await self.click("Escape")

    async def press_space(self) -> None:
        """Press the Space key.

        Example:
            >>> await keyboard.press_space()
        """
        await self.click("Space")

    async def press_backspace(self) -> None:
        """Press the Backspace key.

        Example:
            >>> await keyboard.press_backspace()
        """
        await self.click("Backspace")

    async def press_delete(self) -> None:
        """Press the Delete key.

        Example:
            >>> await keyboard.press_delete()
        """
        await self.click("Delete")

    async def press_home(self) -> None:
        """Press the Home key.

        Example:
            >>> await keyboard.press_home()
        """
        await self.click("Home")

    async def press_end(self) -> None:
        """Press the End key.

        Example:
            >>> await keyboard.press_end()
        """
        await self.click("End")

    async def press_page_up(self) -> None:
        """Press the Page Up key.

        Example:
            >>> await keyboard.press_page_up()
        """
        await self.click("PageUp")

    async def press_page_down(self) -> None:
        """Press the Page Down key.

        Example:
            >>> await keyboard.press_page_down()
        """
        await self.click("PageDown")

    async def arrow_up(self) -> None:
        """Press the Up arrow key.

        Example:
            >>> await keyboard.arrow_up()
        """
        await self.click("UpArrow")

    async def arrow_down(self) -> None:
        """Press the Down arrow key.

        Example:
            >>> await keyboard.arrow_down()
        """
        await self.click("DownArrow")

    async def arrow_left(self) -> None:
        """Press the Left arrow key.

        Example:
            >>> await keyboard.arrow_left()
        """
        await self.click("LeftArrow")

    async def arrow_right(self) -> None:
        """Press the Right arrow key.

        Example:
            >>> await keyboard.arrow_right()
        """
        await self.click("RightArrow")

    async def press_function_key(self, number: int) -> None:
        """Press a function key (F1-F12).

        Args:
            number: Function key number (1-12)

        Example:
            >>> await keyboard.press_function_key(5)  # Press F5
        """
        if not 1 <= number <= 12:
            raise ValueError("Function key must be between 1 and 12")
        await self.click(f"F{number}")

    async def copy(self) -> None:
        """Send the copy shortcut (Ctrl+C).

        Example:
            >>> await keyboard.copy()
        """
        await self.hotkey("Control", "c")

    async def paste(self) -> None:
        """Send the paste shortcut (Ctrl+V).

        Example:
            >>> await keyboard.paste()
        """
        await self.hotkey("Control", "v")

    async def cut(self) -> None:
        """Send the cut shortcut (Ctrl+X).

        Example:
            >>> await keyboard.cut()
        """
        await self.hotkey("Control", "x")

    async def select_all(self) -> None:
        """Send the select all shortcut (Ctrl+A).

        Example:
            >>> await keyboard.select_all()
        """
        await self.hotkey("Control", "a")

    async def undo(self) -> None:
        """Send the undo shortcut (Ctrl+Z).

        Example:
            >>> await keyboard.undo()
        """
        await self.hotkey("Control", "z")

    async def redo(self) -> None:
        """Send the redo shortcut (Ctrl+Y or Ctrl+Shift+Z).

        Example:
            >>> await keyboard.redo()
        """
        await self.hotkey("Control", "y")

    async def release_all(self) -> None:
        """Release all currently pressed keys.

        Example:
            >>> await keyboard.release_all()
        """
        for key in list(self._pressed_keys):
            await self.release(key)

    def set_mode(self, mode: KeyboardMode) -> None:
        """Set the keyboard input mode.

        Args:
            mode: Keyboard mode to use

        Example:
            >>> keyboard.set_mode(KeyboardMode.TRANSLATE)
        """
        self._mode = mode

    def _add_pressed_key(self, key: str) -> None:
        """Add a key to the pressed keys set."""
        self._pressed_keys.add(key)

    def _remove_pressed_key(self, key: str) -> None:
        """Remove a key from the pressed keys set."""
        self._pressed_keys.discard(key)

    @property
    def pressed_keys(self) -> set[str]:
        """Get the set of currently pressed keys.

        Returns:
            Set of key names

        Example:
            >>> if 'Control' in keyboard.pressed_keys:
            ...     print("Control key is pressed")
        """
        return self._pressed_keys.copy()
