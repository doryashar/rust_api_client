# Keyboard Input

The `KeyboardController` class provides comprehensive keyboard control functionality for RustDesk remote hosts.

## Basic Usage

```python
from rustdesk_client import RustDeskClient

async with await RustDeskClient.connect(host="192.168.1.100", password="pass") as client:
    keyboard = client.keyboard
```

## Basic Key Input

### Single Keystrokes

```python
# Press and release a key
await keyboard.click('a')
await keyboard.click('Enter')
await keyboard.click('Space')
await keyboard.click('Escape')
```

### Press and Hold

Press and hold a key (for chorded combinations):

```python
# Hold down a key
await keyboard.press('Control')
# ... perform other actions
# Release the key
await keyboard.release('Control')
```

## Typing Text

### Type a String

```python
# Type plain text
await keyboard.type('Hello, World!')

# Type with delay between keystrokes
await keyboard.type('Slow typing', delay=0.1)
```

### Type Special Characters

```python
# Type newline (Enter key)
await keyboard.type('Line 1\nLine 2\nLine 3')

# Type tab character
await keyboard.type('Field1\tField2\tField3')
```

### Type Single Character

```python
# Type a single character
await keyboard.type_char('x')
```

## Special Keys

### Common Special Keys

```python
# Enter/Return
await keyboard.press_enter()

# Tab
await keyboard.press_tab()

# Escape
await keyboard.press_escape()

# Space bar
await keyboard.press_space()

# Backspace
await keyboard.press_backspace()

# Delete
await keyboard.press_delete()
```

### Navigation Keys

```python
# Arrow keys
await keyboard.arrow_up()
await keyboard.arrow_down()
await keyboard.arrow_left()
await keyboard.arrow_right()

# Home/End
await keyboard.press_home()
await keyboard.press_end()

# Page Up/Down
await keyboard.press_page_up()
await keyboard.press_page_down()
```

### Function Keys

```python
# Press F1-F12
await keyboard.press_function_key(5)  # Press F5
await keyboard.press_function_key(11)  # Press F11

# Direct click method
await keyboard.click('F1')
await keyboard.click('F12')
```

## Hotkeys and Combinations

### Basic Hotkeys

```python
# Ctrl+C (Copy)
await keyboard.hotkey('Control', 'c')

# Ctrl+V (Paste)
await keyboard.hotkey('Control', 'v')

# Ctrl+X (Cut)
await keyboard.hotkey('Control', 'x')

# Ctrl+A (Select All)
await keyboard.hotkey('Control', 'a')
```

### Advanced Hotkeys

```python
# Ctrl+Shift+T (Reopen closed tab)
await keyboard.hotkey('Control', 'Shift', 't')

# Alt+F4 (Close window)
await keyboard.hotkey('Alt', 'F4')

# Ctrl+Z (Undo)
await keyboard.hotkey('Control', 'z')

# Ctrl+Y (Redo)
await keyboard.hotkey('Control', 'y')
```

### Manual Combination

```python
# Press a key while holding a modifier
await keyboard.press_with_modifier('Control', 'c')

# Manual control
await keyboard.press('Control')
await keyboard.click('c')
await keyboard.release('Control')
```

## Built-in Shortcuts

Convenience methods for common shortcuts:

```python
# Copy
await keyboard.copy()

# Paste
await keyboard.paste()

# Cut
await keyboard.cut()

# Select All
await keyboard.select_all()

# Undo
await keyboard.undo()

# Redo
await keyboard.redo()
```

## Key Names

### Alphanumeric Characters

Directly use character names:

```python
await keyboard.click('a')  # Lowercase letters
await keyboard.click('A')  # Uppercase letters
await keyboard.click('1')  # Numbers
await keyboard.type('Hello123')
```

### Control Keys

Available control key names:

- `Alt`
- `Control` (or `Ctrl`)
- `Shift`
- `Meta` (Windows/Command key)
- `CapsLock`
- `NumLock`
- `Tab`
- `Up`, `Down`, `Left`, `Right` (Arrow keys)
- `PageUp`, `PageDown`
- `Home`, `End`
- `Insert`, `Delete`
- `Escape`
- `Space`
- `Enter`
- `Backspace`
- `F1` through `F12`

## Complete Examples

### Form Filling

```python
async def fill_form(keyboard):
    # Fill out a form
    await keyboard.type('John Doe')
    await keyboard.press_tab()
    await keyboard.type('john.doe@example.com')
    await keyboard.press_tab()
    await keyboard.type('password123')
    await keyboard.press_enter()
```

### Text Editor Operations

```python
async def edit_text(keyboard):
    # Select all
    await keyboard.select_all()

    # Copy selection
    await keyboard.copy()

    # Paste elsewhere
    await keyboard.press_tab()  # Move to another field
    await keyboard.paste()

    # Undo last action
    await keyboard.undo()
```

### Search and Replace

```python
async def search_and_replace(keyboard):
    # Open search (Ctrl+F)
    await keyboard.hotkey('Control', 'f')

    # Type search term
    await keyboard.type('search term')

    # Find next (Enter)
    await keyboard.press_enter()

    # Replace (Ctrl+H)
    await keyboard.hotkey('Control', 'h')
    await keyboard.type('replacement')
    await keyboard.press_enter()
```

### Keyboard Macros

```python
async def delete_word(keyboard):
    """Delete word to the left of cursor."""
    await keyboard.hotkey('Control', 'Backspace')

async def select_word(keyboard):
    """Select current word."""
    await keyboard.hotkey('Control', 'Shift', 'Right')

async def select_line(keyboard):
    """Select current line."""
    await keyboard.hotkey('Control', 'Shift', 'End')

async def save_file(keyboard):
    """Save file (Ctrl+S)."""
    await keyboard.hotkey('Control', 's')
```

## Checking Key State

```python
# Get currently pressed keys
pressed = keyboard.pressed_keys
if 'Control' in pressed:
    print("Control key is pressed")
```

## Release All Keys

```python
# Release all currently pressed keys (emergency reset)
await keyboard.release_all()
```

## Keyboard Modes

The keyboard controller supports different input modes:

```python
from rustdesk_client.protocol import KeyboardMode

# Set keyboard mode
keyboard.set_mode(KeyboardMode.MAP)        # Map by position (default)
keyboard.set_mode(KeyboardMode.LEGACY)     # Legacy mode
keyboard.set_mode(KeyboardMode.TRANSLATE)  # Translate layout
```

### Mode Differences

- **LEGACY**: Original keyboard input mode
- **MAP**: Maps keys by physical position (default, recommended)
- **TRANSLATE**: Translates to remote keyboard layout
