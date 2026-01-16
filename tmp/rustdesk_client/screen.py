"""Screen capture module for RustDesk remote control.

Provides functionality for capturing screenshots from the remote host.
"""

from io import BytesIO
from typing import Optional

from PIL import Image

from rustdesk_client.protocol import FrameRequest, FrameResponse, INVALID_DISPLAY_IDX


class ScreenCapture:
    """Controller for capturing screenshots from a RustDesk host.

    This class provides methods to capture the remote screen through
    a connected RustDesk session.
    """

    def __init__(self, send_callback):
        """Initialize the screen capture controller.

        Args:
            send_callback: Async function to send frame requests to the host.
                          Should accept a FrameRequest object and return
                          a FrameResponse.
        """
        self._send = send_callback

    async def capture(
        self,
        display_idx: int = INVALID_DISPLAY_IDX,
        width: int = 0,
        height: int = 0,
        quality: int = -1,
    ) -> FrameResponse:
        """Capture a frame from the remote display.

        Args:
            display_idx: Display index (-1 for primary, 0, 1, 2... for specific displays)
            width: Requested width (0 for original resolution)
            height: Requested height (0 for original resolution)
            quality: Quality setting (0-100, -1 for default, applies to compressed formats)

        Returns:
            FrameResponse containing the captured image data

        Example:
            >>> frame = await screen.capture()
            >>> frame = await screen.capture(display_idx=0, width=1920, height=1080)
        """
        request = FrameRequest(
            display_idx=display_idx,
            width=width,
            height=height,
            quality=quality,
        )
        return await self._send(request)

    async def capture_as_image(
        self,
        display_idx: int = INVALID_DISPLAY_IDX,
        width: int = 0,
        height: int = 0,
        quality: int = -1,
    ) -> Image.Image:
        """Capture a frame and return it as a PIL Image.

        Args:
            display_idx: Display index (-1 for primary, 0, 1, 2... for specific displays)
            width: Requested width (0 for original resolution)
            height: Requested height (0 for original resolution)
            quality: Quality setting (0-100, -1 for default)

        Returns:
            PIL Image object

        Example:
            >>> from PIL import Image
            >>> img = await screen.capture_as_image()
            >>> img.save("screenshot.png")
        """
        frame = await self.capture(display_idx, width, height, quality)
        return frame_to_image(frame)

    async def capture_to_file(
        self,
        filename: str,
        display_idx: int = INVALID_DISPLAY_IDX,
        width: int = 0,
        height: int = 0,
        quality: int = -1,
        image_format: Optional[str] = None,
    ) -> None:
        """Capture a frame and save it to a file.

        Args:
            filename: Output filename (e.g., "screenshot.png", "capture.jpg")
            display_idx: Display index (-1 for primary, 0, 1, 2... for specific displays)
            width: Requested width (0 for original resolution)
            height: Requested height (0 for original resolution)
            quality: Quality setting (0-100, -1 for default)
            image_format: Image format (auto-detected from filename if not specified)

        Example:
            >>> await screen.capture_to_file("screenshot.png")
            >>> await screen.capture_to_file("capture.jpg", quality=90)
        """
        frame = await self.capture(display_idx, width, height, quality)
        image = frame_to_image(frame)

        save_kwargs = {}
        if image_format:
            save_kwargs["format"] = image_format
        if quality > 0 and image_format and image_format.upper() in ("JPEG", "JPG"):
            save_kwargs["quality"] = quality

        image.save(filename, **save_kwargs)

    async def capture_primary(self) -> FrameResponse:
        """Capture the primary display.

        Returns:
            FrameResponse containing the captured image data

        Example:
            >>> frame = await screen.capture_primary()
        """
        return await self.capture(display_idx=INVALID_DISPLAY_IDX)

    async def get_display_count(self) -> int:
        """Get the number of displays available on the remote host.

        Note: This requires the server to support display enumeration.

        Returns:
            Number of available displays

        Example:
            >>> count = await screen.get_display_count()
            >>> print(f"Remote host has {count} display(s)")
        """
        # Try to capture from display 0 to check if it exists
        try:
            await self.capture(display_idx=0, width=1, height=1)
            # If successful, try display 1 to count them
            count = 1
            while True:
                try:
                    await self.capture(display_idx=count, width=1, height=1)
                    count += 1
                except Exception:
                    break
            return count
        except Exception:
            # Display 0 failed, assume single display
            return 1


def frame_to_image(frame: FrameResponse) -> Image.Image:
    """Convert a FrameResponse to a PIL Image.

    Args:
        frame: FrameResponse object

    Returns:
        PIL Image object

    Raises:
        ValueError: If the frame format is not supported
    """
    # Format codes based on RustDesk's scrap library
    # 1 = RGB, 2 = RGBA, 3 = JPEG, 4 = PNG, etc.
    format_code = frame.format

    if format_code == 3:
        # JPEG format - direct decode
        return Image.open(BytesIO(frame.data))
    elif format_code == 4:
        # PNG format - direct decode
        return Image.open(BytesIO(frame.data))
    elif format_code == 1:
        # Raw RGB
        size = (frame.width, frame.height)
        return Image.frombytes("RGB", size, frame.data)
    elif format_code == 2:
        # Raw RGBA
        size = (frame.width, frame.height)
        return Image.frombytes("RGBA", size, frame.data)
    else:
        raise ValueError(f"Unsupported frame format: {format_code}")


def frame_to_bytes(frame: FrameResponse, format: str = "PNG") -> bytes:
    """Convert a FrameResponse to image bytes in the specified format.

    Args:
        frame: FrameResponse object
        format: Image format (PNG, JPEG, etc.)

    Returns:
        Image data as bytes

    Example:
        >>> frame = await screen.capture()
        >>> png_bytes = frame_to_bytes(frame, "PNG")
        >>> with open("screenshot.png", "wb") as f:
        ...     f.write(png_bytes)
    """
    image = frame_to_image(frame)
    buffer = BytesIO()
    image.save(buffer, format=format)
    return buffer.getvalue()
