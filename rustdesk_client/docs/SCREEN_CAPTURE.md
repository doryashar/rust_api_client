# Screen Capture Feature

This document describes the screen capture functionality available via the RustDesk MCP server.

## Overview

The RustDesk MCP server provides two main screenshot commands:
- `screen_capture` - Captures a screenshot and returns it as base64-encoded data
- `screen_capture_to_file` - Captures a screenshot and saves it to a file

## Default Dimensions for LLM Consumption

To ensure screenshots are a manageable size for LLM processing, the default dimensions are set to **1280x720 pixels** (720p HD resolution).

### Why 1280x720?

- **Balance of quality and size**: 720p provides enough detail for most visual analysis while keeping file size reasonable
- **Fast transmission**: Smaller images transfer faster over the network
- **Efficient processing**: LLMs can process 720p images more quickly than 4K images
- **Reduced token usage**: Smaller images generate fewer tokens when processed by vision models

## Using Custom Dimensions

### Specify Custom Resolution

```python
# Capture at 1920x1080 (Full HD)
await screen_capture(width=1920, height=1080)

# Capture a smaller thumbnail (640x360)
await screen_capture(width=640, height=360)
```

### Use Original Resolution

To capture at the remote host's original resolution, set both `width` and `height` to `0`:

```python
# Capture at original resolution (may be 4K or larger)
await screen_capture(width=0, height=0)
```

## API Reference

### screen_capture

Capture a screen frame and return it as base64-encoded image data.

**Parameters:**
- `display_idx` (int, default=-1): Display index (-1 for primary, 0, 1, 2... for specific displays)
- `width` (int, default=1280): Requested width in pixels (set to 0 for original resolution)
- `height` (int, default=720): Requested height in pixels (set to 0 for original resolution)
- `quality` (int, default=95): Quality setting (0-100, applies to JPEG)
- `image_format` (str, default="jpg"): Image format - "jpg" or "png"

**Returns:**
JSON object with:
- `success` (bool): Whether the capture succeeded
- `data` (str): Base64-encoded image data
- `mime_type` (str): MIME type of the image
- `width` (int): Actual image width
- `height` (int): Actual image height
- `size_bytes` (int): Size of the image data
- `format` (str): Image format

### screen_capture_to_file

Capture a screen frame and save it to a file.

**Parameters:**
- `filename` (str): Output filename (e.g., "screenshot.png", "capture.jpg")
- `display_idx` (int, default=-1): Display index (-1 for primary, 0, 1, 2... for specific displays)
- `width` (int, default=1280): Requested width in pixels (set to 0 for original resolution)
- `height` (int, default=720): Requested height in pixels (set to 0 for original resolution)
- `quality` (int, default=-1): Quality setting (0-100, -1 for default, applies to JPEG)

**Returns:**
Confirmation message with file path

## Examples

### Basic Screenshot (Default 1280x720)

```python
import json

# Capture using default dimensions (1280x720)
result = await screen_capture()
data = json.loads(result)

if data["success"]:
    print(f"Captured {data['width']}x{data['height']} image")
    print(f"Size: {data['size_bytes']} bytes")
```

### High Quality Screenshot

```python
# Capture at 1920x1080 with maximum quality
result = await screen_capture(
    width=1920,
    height=1080,
    quality=100,
    image_format="png"
)
```

### Original Resolution

```python
# Capture at the remote display's native resolution
result = await screen_capture(width=0, height=0)
```

### Save to File

```python
# Save screenshot to file
message = await screen_capture_to_file(
    filename="my_screenshot.jpg",
    width=1920,
    height=1080,
    quality=90
)
print(message)  # "Screenshot saved to my_screenshot.jpg"
```

## Quality vs File Size

When using JPEG format, the `quality` parameter affects both visual quality and file size:

| Quality | Typical Use Case | File Size (1280x720) |
|---------|------------------|---------------------|
| 60-70 | Quick preview, bandwidth constrained | ~50-100 KB |
| 85-90 | General use, good quality | ~100-200 KB |
| 95-100 | High quality, archiving | ~200-400 KB |

## Tips for LLM Integration

1. **Use default dimensions (1280x720)** for most LLM vision tasks
2. **Use PNG format** when you need lossless quality (text recognition, diagrams)
3. **Use JPEG format** with quality 85-95 for photographs to save bandwidth
4. **Consider using smaller dimensions** (640x360) for quick analysis tasks
5. **Use original resolution (0, 0)** only when necessary - it may be too large for some models

## Connection Types

The behavior varies slightly depending on connection type:

- **IP-based connections**: Direct capture using RustDesk protocol
- **ID-based connections**: Captures via VP9 video stream decoding

Both connection types support the same dimension parameters.
