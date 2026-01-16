# Screen Capture

The `ScreenCapture` class provides functionality for capturing screenshots from RustDesk remote hosts.

## Basic Usage

```python
from rustdesk_client import RustDeskClient

async with await RustDeskClient.connect(host="192.168.1.100", password="pass") as client:
    screen = client.screen
```

## Capturing Screenshots

### Capture to PIL Image

```python
from PIL import Image

# Capture the primary display as a PIL Image
img = await screen.capture_as_image()

# Save to file
img.save('screenshot.png')

# Get image properties
width, height = img.size
print(f"Image size: {width}x{height}")
```

### Capture to File

```python
# Capture and save directly to a file
await screen.capture_to_file('screenshot.png')

# Specify image format explicitly
await screen.capture_to_file('capture.jpg', image_format='JPEG')

# Specify quality for JPEG
await screen.capture_to_file('capture.jpg', quality=90)

# Capture PNG (lossless)
await screen.capture_to_file('capture.png', image_format='PNG')
```

### Capture Raw Frame

```python
# Get raw frame response
frame = await screen.capture()

# Access frame properties
print(f"Width: {frame.width}")
print(f"Height: {frame.height}")
print(f"Format: {frame.format}")
print(f"Data size: {len(frame.data)} bytes")
```

## Display Selection

### Capture Primary Display

```python
# Capture the primary display (default)
frame = await screen.capture_primary()
img = await screen.capture_as_image()
```

### Capture Specific Display

```python
# Capture specific display by index
# Display 0 is usually the first display
frame = await screen.capture(display_idx=0)
img = await screen.capture_as_image(display_idx=0)

# Capture second display
frame = await screen.capture(display_idx=1)
```

### Multi-Monitor Setup

```python
# Get number of displays
display_count = await screen.get_display_count()
print(f"Remote host has {display_count} display(s)")

# Capture each display
for i in range(display_count):
    img = await screen.capture_as_image(display_idx=i)
    img.save(f'display_{i}.png')
```

## Resolution Control

### Original Resolution

```python
# Capture at original resolution (default)
img = await screen.capture_as_image()
```

### Custom Resolution

```python
# Capture at specific resolution (scaled)
img = await screen.capture_as_image(width=1280, height=720)

# Capture as thumbnail
img = await screen.capture_as_image(width=320, height=240)
```

### Maintain Aspect Ratio

To capture at a specific width while maintaining aspect ratio:

```python
frame = await screen.capture(width=1920, height=0)
# Height will be automatically calculated
```

## Quality Settings

### JPEG Quality

```python
# Capture with JPEG quality (0-100, -1 for default)
await screen.capture_to_file('photo.jpg', quality=95)
await screen.capture_to_file('low_quality.jpg', quality=50)
```

### Quality vs Format

```python
# High quality JPEG
await screen.capture_to_file('high.jpg', quality=95)

# Lossless PNG
await screen.capture_to_file('lossless.png', image_format='PNG')
```

## Complete Examples

### Periodic Screenshots

```python
import asyncio
from datetime import datetime

async def capture_periodically(screen, interval_seconds=10, count=6):
    """Capture screenshots at regular intervals."""
    for i in range(count):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"screenshot_{timestamp}.png"

        img = await screen.capture_as_image()
        img.save(filename)

        print(f"Captured: {filename}")

        if i < count - 1:
            await asyncio.sleep(interval_seconds)
```

### Monitor Changes

```python
import asyncio
from PIL import ImageChops

async def monitor_changes(screen, interval_seconds=5):
    """Monitor screen for changes."""
    previous = await screen.capture_as_image()

    while True:
        await asyncio.sleep(interval_seconds)
        current = await screen.capture_as_image()

        # Check for differences
        diff = ImageChops.difference(previous, current)
        if diff.getbbox():
            print("Screen changed!")
            # Update reference
            previous = current
        else:
            print("No change")
```

### Screenshot Comparison

```python
from PIL import ImageChops

async def compare_screenshots(screen):
    """Capture and compare two screenshots."""
    # Capture before
    before = await screen.capture_as_image()

    # ... perform some action ...

    # Capture after
    after = await screen.capture_as_image()

    # Calculate difference
    diff = ImageChops.difference(before, after)

    # Get bounding box of changed region
    changed_region = diff.getbbox()
    if changed_region:
        left, top, right, bottom = changed_region
        print(f"Changed region: {left},{top} to {right},{bottom}")

    return diff
```

### Multi-Display Capture

```python
async def capture_all_displays(screen):
    """Capture all displays and save as separate files."""
    display_count = await screen.get_display_count()

    results = []
    for i in range(display_count):
        filename = f"display_{i}.png"
        await screen.capture_to_file(filename, display_idx=i)
        results.append(filename)

    return results
```

### Thumbnail Generation

```python
async def create_thumbnail(screen, size=(320, 240)):
    """Capture a thumbnail of the screen."""
    img = await screen.capture_as_image(width=size[0], height=size[1])
    img.thumbnail(size)
    return img
```

### Animated GIF

```python
async def create_screen_recording(screen, duration_seconds=5, fps=5):
    """Create an animated GIF of screen activity."""
    frames = []
    interval = 1.0 / fps
    total_frames = int(duration_seconds * fps)

    for _ in range(total_frames):
        img = await screen.capture_as_image()
        frames.append(img)
        await asyncio.sleep(interval)

    # Save as animated GIF
    frames[0].save(
        'recording.gif',
        save_all=True,
        append_images=frames[1:],
        duration=int(interval * 1000),
        loop=0
    )
```

## Image Format Codes

The RustDesk protocol uses format codes to identify image data:

- `1` - Raw RGB data
- `2` - Raw RGBA data
- `3` - JPEG compressed
- `4` - PNG compressed

## Utility Functions

### Frame to Image Conversion

```python
from rustdesk_client.screen import frame_to_image, frame_to_bytes

# Convert frame to PIL Image
frame = await screen.capture()
img = frame_to_image(frame)

# Convert frame to bytes
png_bytes = frame_to_bytes(frame, format='PNG')
jpeg_bytes = frame_to_bytes(frame, format='JPEG')
```

## Error Handling

```python
async def safe_capture(screen):
    """Capture with error handling."""
    try:
        img = await screen.capture_as_image()
        return img
    except Exception as e:
        print(f"Capture failed: {e}")
        return None
```

## Tips

1. **Use PNG for screenshots** - Lossless compression ensures perfect quality
2. **Use JPEG for photos** - Better compression for photographic content
3. **Limit resolution** - Lower resolutions are faster to transfer
4. **Cache screenshots** - Reuse screenshots when the screen hasn't changed
5. **Use display_idx=-1** - Capture the primary display by default
