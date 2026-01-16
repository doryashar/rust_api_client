# Keyboard Key Sequences

The RustDesk client supports sending keyboard shortcuts and key sequences through the `KeyboardController`.

## Hotkey String Format

The `hotkey_string()` method allows you to send keyboard combinations using a simple string format:

```python
await client.keyboard.hotkey_string("Ctrl+C")
await client.keyboard.hotkey_string("Control+Shift+M")
await client.keyboard.hotkey_string("Alt+F4")
```

### Supported Modifiers

| Alias | Mapped To |
|-------|-----------|
| `Ctrl`, `Control`, `ctrl`, `control` | `Control` |
| `Shift`, `shift` | `Shift` |
| `Alt`, `alt`, `Option` | `Alt` |
| `Meta`, `Meta`, `Win`, `Cmd`, `cmd` | `Meta` |

### Supported Special Keys

| Alias | Mapped To |
|-------|-----------|
| `Esc`, `esc` | `Escape` |
| `Del`, `del` | `Delete` |
| `Ins`, `Ins` | `Insert` |
| `PgUp`, `pgup` | `PageUp` |
| `PgDn`, `pgdn`, `pagedown` | `PageDown` |
| `Home`, `home` | `Home` |
| `End`, `end` | `End` |
| `Tab`, `tab` | `Tab` |
| `Enter`, `enter`, `Return`, `return` | `Enter` |
| `Space`, `space` | `Space` |
| `Backspace`, `backspace`, `bspc` | `Backspace` |

### Function Keys

Function keys are supported as `F1` through `F12` (case-insensitive):

```python
await client.keyboard.hotkey_string("Ctrl+F5")  # Refresh
await client.keyboard.hotkey_string("F11")      # Fullscreen
```

### Arrow Keys

```python
await client.keyboard.hotkey_string("Shift+Up")    # Select up
await client.keyboard.hotkey_string("Ctrl+Right") # Next word
```

## Examples

### Common Shortcuts

```python
# Copy
await client.keyboard.hotkey_string("Ctrl+C")

# Paste
await client.keyboard.hotkey_string("Ctrl+V")

# Cut
await client.keyboard.hotkey_string("Ctrl+X")

# Select All
await client.keyboard.hotkey_string("Ctrl+A")

# Save
await client.keyboard.hotkey_string("Ctrl+S")

# Undo
await client.keyboard.hotkey_string("Ctrl+Z")

# Redo
await client.keyboard.hotkey_string("Ctrl+Y")
```

### Application-Specific Shortcuts

```python
# Close window
await client.keyboard.hotkey_string("Alt+F4")

# Switch tabs
await client.keyboard.hotkey_string("Ctrl+Tab")

# Reopen closed tab
await client.keyboard.hotkey_string("Ctrl+Shift+T")

# Find
await client.keyboard.hotkey_string("Ctrl+F")

# Toggle mute (some applications)
await client.keyboard.hotkey_string("Ctrl+Shift+M")
```

### Platform-Specific Notes

On macOS, you can use `Cmd` as an alias for `Meta`:

```python
# Mac-style shortcut
await client.keyboard.hotkey_string("Cmd+C")  # Same as Meta+C
```

## Traditional API

You can also use the positional arguments API:

```python
await client.keyboard.hotkey('Control', 'c')
await client.keyboard.hotkey('Control', 'Shift', 'm')
```

Both methods produce the same result. Use `hotkey_string()` when you have a string representation of the shortcut, and `hotkey()` when you have the key names as separate arguments.
