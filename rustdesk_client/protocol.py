"""RustDesk protocol definitions and message types.

Based on the RustDesk source code:
https://github.com/rustdesk/rustdesk/blob/master/src/server/input_service.rs
"""

from dataclasses import dataclass
from enum import IntEnum
from typing import Optional


class MouseEventType(IntEnum):
    """Mouse event types as defined in RustDesk input_service.rs."""

    MOVE = 0
    DOWN = 1
    UP = 2
    WHEEL = 3
    TRACKPAD = 4
    MOVE_RELATIVE = 8


class MouseButton(IntEnum):
    """Mouse button identifiers as defined in RustDesk input_service.rs."""

    LEFT = 1
    RIGHT = 2
    MIDDLE = 3  # Called "WHEEL" in RustDesk but represents middle button
    BACK = 4
    FORWARD = 5


class ControlKey(IntEnum):
    """Control/Modifier keys as defined in RustDesk."""

    ALT = 0
    CONTROL = 1
    SHIFT = 2
    META = 3
    CAPS_LOCK = 4
    NUM_LOCK = 5
    TAB = 6
    UP = 7
    DOWN = 8
    LEFT = 9
    RIGHT = 10
    PAGE_UP = 11
    PAGE_DOWN = 12
    HOME = 13
    END = 14
    INSERT = 15
    DELETE = 16
    ESCAPE = 17
    SPACE = 18
    ENTER = 19
    BACKSPACE = 20
    F1 = 21
    F2 = 22
    F3 = 23
    F4 = 24
    F5 = 25
    F6 = 26
    F7 = 27
    F8 = 28
    F9 = 29
    F10 = 30
    F11 = 31
    F12 = 32


class KeyboardMode(IntEnum):
    """Keyboard input modes as defined in RustDesk."""

    LEGACY = 0
    MAP = 1
    TRANSLATE = 2


class KeyboardLayout(IntEnum):
    """Keyboard layout identifiers."""

    Unknown = 0
    English_US = 1


# Constants from RustDesk source
INVALID_CURSOR_POS: int = -(2**31)  # i32::MIN in Rust
INVALID_DISPLAY_IDX: int = -1
KEY_CHAR_START: int = 9999


@dataclass
class MouseEvent:
    """Mouse event message for RustDesk protocol."""

    mask: int  # Button mask (combination of MouseButton values)
    x: int  # X coordinate
    y: int  # Y coordinate
    event_type: int  # MouseEventType
    alt: bool = False
    control: bool = False
    shift: bool = False
    command: bool = False
    wheel: int = 0  # Wheel delta for WHEEL/TRACKPAD events


@dataclass
class KeyEvent:
    """Keyboard event message for RustDesk protocol."""

    mode: KeyboardMode
    chr: int  # Character code
    code: int  # Key code
    control_key: Optional[ControlKey] = None
    down: bool = True
    press: bool = False
    caps_lock: bool = False
    num_lock: bool = False


@dataclass
class FrameRequest:
    """Screen capture frame request."""

    display_idx: int = INVALID_DISPLAY_IDX  # -1 for primary display
    width: int = 0  # 0 for original resolution
    height: int = 0  # 0 for original resolution
    quality: int = -1  # -1 for default quality


@dataclass
class FrameResponse:
    """Screen capture frame response."""

    data: bytes
    width: int
    height: int
    format: int  # 1=RGB, 2=RGBA, 3=JPEG, etc.


# Key mappings based on RustDesk input_service.rs
KEY_MAP: dict[int, str] = {
    # Control keys
    0: "Alt",
    1: "Control",
    2: "Shift",
    3: "Meta",
    4: "CapsLock",
    5: "NumLock",
    6: "Tab",
    7: "Up",
    8: "Down",
    9: "Left",
    10: "Right",
    11: "PageUp",
    12: "PageDown",
    13: "Home",
    14: "End",
    15: "Insert",
    16: "Delete",
    17: "Escape",
    18: "Space",
    19: "Enter",
    20: "Backspace",
    21: "F1",
    22: "F2",
    23: "F3",
    24: "F4",
    25: "F5",
    26: "F6",
    27: "F7",
    28: "F8",
    29: "F9",
    30: "F10",
    31: "F11",
    32: "F12",
}


def create_mouse_event(
    x: int, y: int, event_type: MouseEventType, button: Optional[MouseButton] = None
) -> MouseEvent:
    """Create a mouse event with the given parameters.

    Args:
        x: X coordinate
        y: Y coordinate
        event_type: Type of mouse event
        button: Mouse button (optional, for DOWN/UP events)

    Returns:
        MouseEvent object
    """
    mask = button.value if button else 0
    return MouseEvent(
        mask=mask,
        x=x,
        y=y,
        event_type=event_type.value,
    )


def create_key_event(
    key: str,
    down: bool = True,
    mode: KeyboardMode = KeyboardMode.MAP,
) -> KeyEvent:
    """Create a key event for the given key.

    Args:
        key: Key name or character
        down: True for key down, False for key up
        mode: Keyboard mode to use

    Returns:
        KeyEvent object
    """
    # Check if it's a control key
    control_key = None
    code = 0
    chr_val = 0

    for key_val, key_name in KEY_MAP.items():
        if key_name.lower() == key.lower() or key_name.lower() == key.replace("_", "").lower():
            control_key = ControlKey(key_val)
            code = key_val
            break

    if control_key is None:
        # Regular character
        chr_val = ord(key[0]) if len(key) == 1 else 0
        code = chr_val if chr_val > 0 else 0

    return KeyEvent(
        mode=mode,
        chr=chr_val,
        code=code,
        control_key=control_key,
        down=down,
    )
