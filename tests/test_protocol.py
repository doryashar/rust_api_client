"""Tests for RustDesk protocol definitions."""

import pytest

from rustdesk_client.protocol import (
    MouseEventType,
    MouseButton,
    ControlKey,
    KeyboardMode,
    MouseEvent,
    KeyEvent,
    create_mouse_event,
    create_key_event,
    INVALID_CURSOR_POS,
    INVALID_DISPLAY_IDX,
    KEY_CHAR_START,
)


class TestMouseEventType:
    """Tests for MouseEventType enum."""

    def test_mouse_event_type_values(self) -> None:
        """Test that mouse event types have correct values."""
        assert MouseEventType.MOVE == 0
        assert MouseEventType.DOWN == 1
        assert MouseEventType.UP == 2
        assert MouseEventType.WHEEL == 3
        assert MouseEventType.TRACKPAD == 4
        assert MouseEventType.MOVE_RELATIVE == 8


class TestMouseButton:
    """Tests for MouseButton enum."""

    def test_mouse_button_values(self) -> None:
        """Test that mouse button values are correct."""
        assert MouseButton.LEFT == 1
        assert MouseButton.RIGHT == 2
        assert MouseButton.MIDDLE == 3
        assert MouseButton.BACK == 4
        assert MouseButton.FORWARD == 5


class TestControlKey:
    """Tests for ControlKey enum."""

    def test_control_key_values(self) -> None:
        """Test that control key values match RustDesk message.proto.

        These values MUST match the ControlKey enum in the official RustDesk
        protobuf definitions (message.proto).
        """
        # Core modifier keys
        assert ControlKey.ALT == 1
        assert ControlKey.CONTROL == 4
        assert ControlKey.SHIFT == 29
        assert ControlKey.META == 23

        # Common keys
        assert ControlKey.ESCAPE == 8
        assert ControlKey.ENTER == 27  # Return in proto
        assert ControlKey.SPACE == 30
        assert ControlKey.TAB == 31
        assert ControlKey.BACKSPACE == 2

        # Arrow keys
        assert ControlKey.UP == 32
        assert ControlKey.DOWN == 6
        assert ControlKey.LEFT == 22
        assert ControlKey.RIGHT == 28

        # Function keys
        assert ControlKey.F1 == 9
        assert ControlKey.F12 == 12


class TestKeyboardMode:
    """Tests for KeyboardMode enum."""

    def test_keyboard_mode_values(self) -> None:
        """Test that keyboard mode values are correct."""
        assert KeyboardMode.LEGACY == 0
        assert KeyboardMode.MAP == 1
        assert KeyboardMode.TRANSLATE == 2


class TestConstants:
    """Tests for protocol constants."""

    def test_invalid_cursor_pos(self) -> None:
        """Test INVALID_CURSOR_POS constant."""
        assert INVALID_CURSOR_POS == -(2**31)

    def test_invalid_display_idx(self) -> None:
        """Test INVALID_DISPLAY_IDX constant."""
        assert INVALID_DISPLAY_IDX == -1

    def test_key_char_start(self) -> None:
        """Test KEY_CHAR_START constant."""
        assert KEY_CHAR_START == 9999


class TestMouseEvent:
    """Tests for MouseEvent class."""

    def test_create_mouse_event(self) -> None:
        """Test creating a mouse event."""
        event = create_mouse_event(100, 200, MouseEventType.MOVE)
        assert event.x == 100
        assert event.y == 200
        assert event.event_type == 0
        assert event.mask == 0

    def test_create_mouse_event_with_button(self) -> None:
        """Test creating a mouse event with a button.

        The mask encodes both button AND event type:
        - Bits 0-4: button value (1=left, 2=right, 4=middle)
        - Bit 8 (0x100): DOWN event
        - Bit 9 (0x200): UP event
        """
        event = create_mouse_event(
            100, 200, MouseEventType.DOWN, MouseButton.LEFT
        )
        # mask = button (1) | DOWN flag (0x100) = 0x101 = 257
        assert event.mask == 0x101
        assert event.event_type == 1

        # Test UP event
        event_up = create_mouse_event(
            100, 200, MouseEventType.UP, MouseButton.LEFT
        )
        # mask = button (1) | UP flag (0x200) = 0x201 = 513
        assert event_up.mask == 0x201
        assert event_up.event_type == 2

    def test_mouse_event_modifiers(self) -> None:
        """Test mouse event with modifier keys."""
        event = MouseEvent(
            mask=1,
            x=100,
            y=200,
            event_type=0,
            alt=True,
            control=True,
            shift=False,
            command=False,
        )
        assert event.alt is True
        assert event.control is True
        assert event.shift is False
        assert event.command is False


class TestKeyEvent:
    """Tests for KeyEvent class."""

    def test_create_key_event_character(self) -> None:
        """Test creating a key event for a regular character."""
        event = create_key_event("a", down=True)
        assert event.chr == ord("a")
        assert event.down is True
        assert event.control_key is None

    def test_create_key_event_control_key(self) -> None:
        """Test creating a key event for a control key."""
        event = create_key_event("Enter", down=True)
        assert event.control_key == ControlKey.ENTER
        assert event.code == 27  # ENTER is 27 in RustDesk proto (Return)
        assert event.down is True

        # Test Space key
        space_event = create_key_event("Space", down=True)
        assert space_event.control_key == ControlKey.SPACE
        assert space_event.code == 30  # SPACE is 30 in RustDesk proto

    def test_create_key_event_mode(self) -> None:
        """Test creating a key event with specific mode."""
        event = create_key_event("a", down=True, mode=KeyboardMode.TRANSLATE)
        assert event.mode == KeyboardMode.TRANSLATE

    def test_key_event_modifier_states(self) -> None:
        """Test key event with modifier states."""
        event = KeyEvent(
            mode=KeyboardMode.MAP,
            chr=ord("a"),
            code=ord("a"),
            down=True,
            caps_lock=True,
            num_lock=False,
        )
        assert event.caps_lock is True
        assert event.num_lock is False


class TestKeyMap:
    """Tests for KEY_MAP dictionary."""

    def test_key_map_contains_common_keys(self) -> None:
        """Test that KEY_MAP contains common keys with correct values."""
        from rustdesk_client.protocol import KEY_MAP

        # Keys with their correct RustDesk proto values
        assert 1 in KEY_MAP and KEY_MAP[1] == "Alt"
        assert 4 in KEY_MAP and KEY_MAP[4] == "Control"
        assert 29 in KEY_MAP and KEY_MAP[29] == "Shift"
        assert 8 in KEY_MAP and KEY_MAP[8] == "Escape"
        assert 27 in KEY_MAP and KEY_MAP[27] == "Enter"
        assert 30 in KEY_MAP and KEY_MAP[30] == "Space"
        assert 31 in KEY_MAP and KEY_MAP[31] == "Tab"
        assert 2 in KEY_MAP and KEY_MAP[2] == "Backspace"
