# Mouse Control

The `MouseController` class provides comprehensive mouse control functionality for RustDesk remote hosts.

## Basic Usage

```python
from rustdesk_client import RustDeskClient

async with await RustDeskClient.connect(host="192.168.1.100", password="pass") as client:
    mouse = client.mouse
```

## Movement

### Absolute Positioning

Move the mouse to an absolute position on the remote screen:

```python
# Move to coordinates (500, 300)
await mouse.move_to(500, 300)

# Get current position
x, y = mouse.position
print(f"Mouse at: {x}, {y}")
```

### Relative Movement

Move the mouse relative to its current position:

```python
# Move 10 pixels right, 5 pixels down
await mouse.move_relative(10, 5)

# Move 20 pixels left, 10 pixels up
await mouse.move_relative(-20, -10)
```

## Clicking

### Single Click

```python
# Left click (default)
await mouse.click()

# Right click
await mouse.click(MouseButton.RIGHT)

# Middle click
await mouse.click(MouseButton.MIDDLE)

# Convenience methods
await mouse.left_click()
await mouse.right_click()
await mouse.middle_click()
```

### Double Click

```python
# Double click left button
await mouse.click(MouseButton.LEFT, count=2)

# Triple click
await mouse.click(MouseButton.LEFT, count=3)
```

## Press and Hold

Press and hold a mouse button (for dragging):

```python
# Hold left button down
await mouse.press(MouseButton.LEFT)
# ... perform dragging operations
# Release the button
await mouse.release(MouseButton.LEFT)

# Convenience methods
await mouse.hold_left()
await mouse.release_left()
await mouse.hold_right()
await mouse.release_right()
```

## Scrolling

### Basic Scrolling

```python
# Scroll up
await mouse.scroll(5)

# Scroll down (negative values)
await mouse.scroll(-3)

# Convenience methods
await mouse.scroll_up(5)
await mouse.scroll_down(3)
```

## Dragging Example

```python
async def drag_rectangle(mouse):
    # Start at top-left corner
    await mouse.move_to(100, 100)

    # Hold left button
    await mouse.hold_left()

    # Drag to bottom-right corner
    await mouse.move_to(300, 200)

    # Release button
    await mouse.release_left()
```

## Advanced Usage

### Checking Button State

```python
# Get currently pressed buttons
pressed = mouse.pressed_buttons
if MouseButton.LEFT in pressed:
    print("Left button is pressed")

# Check position
x, y = mouse.position
```

### Release All Buttons

```python
# Release all currently pressed buttons
await mouse.release_all()
```

## Button Constants

Available mouse buttons:

- `MouseButton.LEFT` (1) - Left mouse button
- `MouseButton.RIGHT` (2) - Right mouse button
- `MouseButton.MIDDLE` (3) - Middle mouse button / wheel
- `MouseButton.BACK` (4) - Back button (thumb button)
- `MouseButton.FORWARD` (5) - Forward button (thumb button)

## Complete Example

```python
import asyncio
from rustdesk_client import RustDeskClient, MouseButton

async def draw_circle(mouse):
    import math

    center_x, center_y = 500, 300
    radius = 100
    steps = 36

    # Move to start position
    start_x = center_x + radius
    start_y = center_y
    await mouse.move_to(start_x, start_y)

    # Hold button to draw
    await mouse.hold_left()

    for i in range(1, steps + 1):
        angle = 2 * math.pi * i / steps
        x = int(center_x + radius * math.cos(angle))
        y = int(center_y + radius * math.sin(angle))
        await mouse.move_to(x, y)

    # Release button
    await mouse.release_left()

async def main():
    async with await RustDeskClient.connect(
        host="192.168.1.100",
        password="password"
    ) as client:
        await draw_circle(client.mouse)

asyncio.run(main())
```
