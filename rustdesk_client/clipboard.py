"""Clipboard controller for RustDesk remote clipboard operations.

Provides methods for getting and setting clipboard content
on a remote RustDesk host.
"""

import asyncio
from typing import Optional, Callable
from dataclasses import dataclass

from rustdesk_client.protocol import ClipboardFormat


@dataclass
class ClipboardContent:
    """Represents clipboard content.

    Attributes:
        format: Clipboard format (Text, RTF, HTML, Image, etc.)
        content: Raw clipboard content as bytes
        width: Width for image formats
        height: Height for image formats
        special_name: Special format name for SPECIAL format
    """

    format: ClipboardFormat
    content: bytes
    width: int = 0
    height: int = 0
    special_name: str = ""


class ClipboardController:
    """Controller for clipboard operations on a RustDesk host.

    This class provides methods to get and set clipboard content
    on the remote host through a connected RustDesk session.
    """

    MSG_TYPE_CLIPBOARD = 16
    MSG_TYPE_MULTI_CLIPBOARD = 28

    def __init__(
        self,
        send_callback: Callable,
        wait_for_response: Callable,
    ):
        """Initialize the clipboard controller.

        Args:
            send_callback: Async function to send clipboard messages.
                          Should accept a message dictionary.
            wait_for_response: Async function to wait for responses.
                             Should accept a message ID and timeout.
        """
        self._send = send_callback
        self._wait = wait_for_response
        self._clipboard_content: Optional[ClipboardContent] = None

    async def get_clipboard(self, timeout: float = 10.0) -> Optional[ClipboardContent]:
        """Get the current clipboard content from the remote host.

        Note: This is typically initiated by the remote host
        sending clipboard data when content changes.

        Args:
            timeout: Maximum time to wait for clipboard content (seconds)

        Returns:
            ClipboardContent if available, None otherwise
        """
        start_time = asyncio.get_event_loop().time()
        while (asyncio.get_event_loop().time() - start_time) < timeout:
            if self._clipboard_content is not None:
                return self._clipboard_content
            await asyncio.sleep(0.1)
        return None

    async def set_clipboard_text(self, text: str) -> None:
        """Set text content on the remote clipboard.

        Args:
            text: Text to copy to the remote clipboard

        Example:
            >>> await clipboard.set_clipboard_text("Hello, World!")
        """
        content_bytes = text.encode("utf-8")
        message = {
            "type": self.MSG_TYPE_CLIPBOARD,
            "id": 0,
            "clipboard": {
                "compress": False,
                "content": content_bytes,
                "format": ClipboardFormat.TEXT.value,
            },
        }
        await self._send(message)

    async def set_clipboard_image(
        self,
        image_data: bytes,
        width: int,
        height: int,
        format: ClipboardFormat = ClipboardFormat.IMAGE_PNG,
    ) -> None:
        """Set image content on the remote clipboard.

        Args:
            image_data: Raw image data (PNG or RGBA)
            width: Image width
            height: Image height
            format: Image format (default: PNG)

        Example:
            >>> # Set PNG image
            >>> with open("screenshot.png", "rb") as f:
            ...     await clipboard.set_clipboard_image(f.read(), 1920, 1080)
        """
        message = {
            "type": self.MSG_TYPE_CLIPBOARD,
            "id": 0,
            "clipboard": {
                "compress": False,
                "content": image_data,
                "width": width,
                "height": height,
                "format": format.value,
            },
        }
        await self._send(message)

    async def set_multi_clipboard(
        self,
        items: list[ClipboardContent],
    ) -> None:
        """Set multiple clipboard formats at once.

        Args:
            items: List of ClipboardContent items

        Example:
            >>> text_content = ClipboardContent(
            ...     format=ClipboardFormat.TEXT,
            ...     content=b"Hello".encode('utf-8'),
            ... )
            >>> image_content = ClipboardContent(
            ...     format=ClipboardFormat.IMAGE_PNG,
            ...     content=image_bytes,
            ...     width=100,
            ...     height=100,
            ... )
            >>> await clipboard.set_multi_clipboard([text_content, image_content])
        """
        clipboards = []
        for item in items:
            clipboards.append(
                {
                    "compress": False,
                    "content": item.content,
                    "width": item.width,
                    "height": item.height,
                    "format": item.format.value,
                    "special_name": item.special_name,
                }
            )

        message = {
            "type": self.MSG_TYPE_MULTI_CLIPBOARD,
            "id": 0,
            "multi_clipboards": {
                "clipboards": clipboards,
            },
        }
        await self._send(message)

    def _handle_clipboard_message(self, message: dict) -> None:
        """Handle incoming clipboard message from remote host.

        Args:
            message: Clipboard message dictionary
        """
        if "clipboard" in message:
            cb = message["clipboard"]
            self._clipboard_content = ClipboardContent(
                format=ClipboardFormat(cb.get("format", ClipboardFormat.TEXT)),
                content=cb.get("content", b""),
                width=cb.get("width", 0),
                height=cb.get("height", 0),
                special_name=cb.get("special_name", ""),
            )
