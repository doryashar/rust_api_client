"""RustDesk protocol definitions and message types.

Based on the RustDesk source code:
https://github.com/rustdesk/rustdesk/blob/master/src/server/input_service.rs
"""

from dataclasses import dataclass, field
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
    """Control/Modifier keys as defined in RustDesk message.proto.

    These values MUST match the ControlKey enum in message_pb2.py exactly.
    The values come from the official RustDesk protobuf definitions.
    """

    UNKNOWN = 0
    ALT = 1
    BACKSPACE = 2
    CAPS_LOCK = 3
    CONTROL = 4
    DELETE = 5
    DOWN_ARROW = 6  # Was incorrectly named DOWN
    END = 7
    ESCAPE = 8
    F1 = 9
    F10 = 10
    F11 = 11
    F12 = 12
    F2 = 13
    F3 = 14
    F4 = 15
    F5 = 16
    F6 = 17
    F7 = 18
    F8 = 19
    F9 = 20
    HOME = 21
    LEFT_ARROW = 22  # Was incorrectly named LEFT
    META = 23
    OPTION = 24
    PAGE_DOWN = 25
    PAGE_UP = 26
    ENTER = 27  # Return in proto
    RIGHT_ARROW = 28  # Was incorrectly named RIGHT
    SHIFT = 29
    SPACE = 30
    TAB = 31
    UP_ARROW = 32  # Was incorrectly named UP
    NUMPAD0 = 33
    NUMPAD1 = 34
    NUMPAD2 = 35
    NUMPAD3 = 36
    NUMPAD4 = 37
    NUMPAD5 = 38
    NUMPAD6 = 39
    NUMPAD7 = 40
    NUMPAD8 = 41
    NUMPAD9 = 42
    CANCEL = 43
    CLEAR = 44
    MENU = 45
    PAUSE = 46
    KANA = 47
    HANGUL = 48
    JUNJA = 49
    FINAL = 50
    HANJA = 51
    KANJI = 52
    CONVERT = 53
    SELECT = 54
    PRINT = 55
    EXECUTE = 56
    SNAPSHOT = 57
    INSERT = 58
    HELP = 59
    SLEEP = 60
    SEPARATOR = 61
    SCROLL = 62
    NUM_LOCK = 63
    RWIN = 64
    APPS = 65
    MULTIPLY = 66
    ADD = 67
    SUBTRACT = 68
    DECIMAL = 69
    DIVIDE = 70
    EQUALS = 71
    NUMPAD_ENTER = 72
    RSHIFT = 73
    RCONTROL = 74
    RALT = 75
    VOLUME_MUTE = 76
    VOLUME_UP = 77
    VOLUME_DOWN = 78
    POWER = 79
    CTRL_ALT_DEL = 100
    LOCK_SCREEN = 101

    # Aliases for backward compatibility
    DOWN = 6  # Alias for DOWN_ARROW
    LEFT = 22  # Alias for LEFT_ARROW
    RIGHT = 28  # Alias for RIGHT_ARROW
    UP = 32  # Alias for UP_ARROW


class KeyboardMode(IntEnum):
    """Keyboard input modes as defined in RustDesk."""

    LEGACY = 0
    MAP = 1
    TRANSLATE = 2
    AUTO = 3


class ConnType(IntEnum):
    """Connection types as defined in RustDesk rendezvous.proto."""

    DEFAULT_CONN = 0
    FILE_TRANSFER = 1
    PORT_FORWARD = 2
    RDP = 3
    VIEW_CAMERA = 4
    TERMINAL = 5


class NatType(IntEnum):
    """NAT types as defined in RustDesk rendezvous.proto."""

    UNKNOWN_NAT = 0
    ASYMMETRIC = 1
    SYMMETRIC = 2


class KeyboardLayout(IntEnum):
    """Keyboard layout identifiers."""

    Unknown = 0
    English_US = 1


class ImageQuality(IntEnum):
    """Image quality levels as defined in RustDesk."""

    NOT_SET = 0
    LOW = 2
    BALANCED = 3
    BEST = 4


class FileType(IntEnum):
    """File types as defined in RustDesk message.proto."""

    DIR = 0
    DIR_LINK = 2
    DIR_DRIVE = 3
    FILE = 4
    FILE_LINK = 5


class ClipboardFormat(IntEnum):
    """Clipboard formats as defined in RustDesk message.proto."""

    TEXT = 0
    RTF = 1
    HTML = 2
    IMAGE_RGBA = 21
    IMAGE_PNG = 22
    IMAGE_SVG = 23
    SPECIAL = 31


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
    modifiers: list[ControlKey] = field(default_factory=list)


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
    modifiers: list[ControlKey] = field(default_factory=list)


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


# Key mappings based on RustDesk message.proto ControlKey enum
# These values MUST match the ControlKey enum in message_pb2.py
KEY_MAP: dict[int, str] = {
    0: "Unknown",
    1: "Alt",
    2: "Backspace",
    3: "CapsLock",
    4: "Control",
    5: "Delete",
    6: "DownArrow",
    7: "End",
    8: "Escape",
    9: "F1",
    10: "F10",
    11: "F11",
    12: "F12",
    13: "F2",
    14: "F3",
    15: "F4",
    16: "F5",
    17: "F6",
    18: "F7",
    19: "F8",
    20: "F9",
    21: "Home",
    22: "LeftArrow",
    23: "Meta",
    24: "Option",
    25: "PageDown",
    26: "PageUp",
    27: "Enter",
    28: "RightArrow",
    29: "Shift",
    30: "Space",
    31: "Tab",
    32: "UpArrow",
    33: "Numpad0",
    34: "Numpad1",
    35: "Numpad2",
    36: "Numpad3",
    37: "Numpad4",
    38: "Numpad5",
    39: "Numpad6",
    40: "Numpad7",
    41: "Numpad8",
    42: "Numpad9",
    43: "Cancel",
    44: "Clear",
    45: "Menu",
    46: "Pause",
    47: "Kana",
    48: "Hangul",
    49: "Junja",
    50: "Final",
    51: "Hanja",
    52: "Kanji",
    53: "Convert",
    54: "Select",
    55: "Print",
    56: "Execute",
    57: "Snapshot",
    58: "Insert",
    59: "Help",
    60: "Sleep",
    61: "Separator",
    62: "Scroll",
    63: "NumLock",
    64: "RWin",
    65: "Apps",
    66: "Multiply",
    67: "Add",
    68: "Subtract",
    69: "Decimal",
    70: "Divide",
    71: "Equals",
    72: "NumpadEnter",
    73: "RShift",
    74: "RControl",
    75: "RAlt",
    76: "VolumeMute",
    77: "VolumeUp",
    78: "VolumeDown",
    79: "Power",
    100: "CtrlAltDel",
    101: "LockScreen",
}

# Reverse mapping for lookup by name
KEY_NAME_TO_CODE: dict[str, int] = {v.lower(): k for k, v in KEY_MAP.items()}
# Add common aliases
KEY_NAME_TO_CODE["down"] = 6
KEY_NAME_TO_CODE["left"] = 22
KEY_NAME_TO_CODE["right"] = 28
KEY_NAME_TO_CODE["up"] = 32
KEY_NAME_TO_CODE["return"] = 27
KEY_NAME_TO_CODE["ctrl"] = 4
KEY_NAME_TO_CODE["esc"] = 8


def create_mouse_event(
    x: int,
    y: int,
    event_type: MouseEventType,
    button: Optional[MouseButton] = None,
    wheel_delta: int = 0,
) -> MouseEvent:
    """Create a mouse event with the given parameters.

    The mask field in RustDesk encodes both the button AND the event type:
    - Bits 0-4: Button being pressed (1=left, 2=right, 4=middle, 8=back, 16=forward)
    - Bit 8 (0x100): Button DOWN event
    - Bit 9 (0x200): Button UP event
    - Wheel events: delta is sent as signed value in mask upper bits

    Args:
        x: X coordinate
        y: Y coordinate
        event_type: Type of mouse event
        button: Mouse button (optional, for DOWN/UP events)
        wheel_delta: Wheel scroll delta (positive=up, negative=down)

    Returns:
        MouseEvent object
    """
    # Start with button value in lower bits
    button_bits = button.value if button else 0

    # Encode event type in higher bits
    if event_type == MouseEventType.DOWN:
        mask = button_bits | 0x100  # Bit 8 for down
    elif event_type == MouseEventType.UP:
        mask = button_bits | 0x200  # Bit 9 for up
    elif event_type == MouseEventType.WHEEL:
        # For wheel events, delta is encoded in the mask
        # RustDesk uses signed delta: positive=up, negative=down
        mask = wheel_delta & 0xFFFF  # 16-bit signed value
    elif event_type == MouseEventType.TRACKPAD:
        mask = wheel_delta & 0xFFFF
    else:
        # MOVE or MOVE_RELATIVE: just position, no button info needed
        mask = 0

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
        if (
            key_name.lower() == key.lower()
            or key_name.lower() == key.replace("_", "").lower()
        ):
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
