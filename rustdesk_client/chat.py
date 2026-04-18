"""Chat messaging controller for RustDesk remote chat operations.

Provides methods for sending and receiving chat messages
between the client and a remote RustDesk host.
"""

import asyncio
from dataclasses import dataclass, field
from typing import Optional, Callable
from datetime import datetime


import logging

logger = logging.getLogger(__name__)


@dataclass
class ChatMessage:
    """Represents a chat message.

    Attributes:
        text: Chat message text content
        timestamp: When the message was sent/received
        is_from_self: True if message is from self (local client)
    """

    text: str
    timestamp: datetime = field(default_factory=datetime.now)
    is_from_self: bool = False

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "timestamp": self.timestamp.isoformat(),
            "is_from_self": self.is_from_self,
        }


class ChatController:
    """Controller for chat messaging on a RustDesk host.

    This class provides methods to send, receive chat messages
    between the client and a remote RustDesk host.
    """

    MSG_TYPE_MISC = 19
    MSG_TYPE_CHAT = 4

    MSG_TYPE_MISC_CHAT = "chat_message"

    def __init__(
        self,
        send_callback: Callable,
        wait_for_response: Callable,
    ):
        """Initialize the chat controller.

        Args:
            send_callback: Async function to send misc messages.
                          Should accept a message dictionary.
            wait_for_response: Async function to wait for responses.
                             Should accept a message ID and timeout.
        """
        self._send = send_callback
        self._wait = wait_for_response
        self._messages: list[ChatMessage] = []
        self._on_message_received: Optional[Callable[[ChatMessage], None]] = None

    def set_on_message_callback(self, callback: Callable[[ChatMessage], None]) -> None:
        """Set callback for received messages.

        Args:
            callback: Function to call when a message is received
        """
        self._on_message_received = callback

    async def send_message(self, text: str) -> None:
        """Send a chat message to the remote host.

        Args:
            text: Chat message text to send

        Example:
            >>> await chat.send_message("Hello from Python client!")
        """
        message = {
            "type": self.MSG_TYPE_MISC,
            "id": 0,
            "misc": {
                "chat_message": {
                    "text": text,
                },
            },
        }
        await self._send(message)
        chat_msg = ChatMessage(text=text, is_from_self=True)
        self._messages.append(chat_msg)
        logger.info(f"Sent chat message: {text}")

    async def get_messages(self, limit: int = 100) -> list[ChatMessage]:
        """Get all received chat messages.

        Args:
            limit: Maximum number of messages to return (default: 100)

        Returns:
            List of ChatMessage objects

        Example:
            >>> messages = await chat.get_messages()
            >>> for msg in messages:
            ...     print(f"[{msg.timestamp}] {msg.text}")
        """
        return self._messages[-limit:]

    async def wait_for_message(self, timeout: float = 30.0) -> Optional[ChatMessage]:
        """Wait for a new chat message from the remote host.

        Args:
            timeout: Maximum time to wait (seconds)

        Returns:
            ChatMessage if received, None if timeout

        Example:
            >>> msg = await chat.wait_for_message(timeout=10)
            >>> if msg:
            ...     print(f"Received: {msg.text}")
        """
        start_time = asyncio.get_event_loop().time()
        while (asyncio.get_event_loop().time() - start_time) < timeout:
            await asyncio.sleep(0.1)
            if self._messages:
                return self._messages[-1]
        return None

    def clear_messages(self) -> None:
        """Clear all stored chat messages.

        Example:
            >>> chat.clear_messages()
        """
        self._messages.clear()

    def handle_incoming_message(self, text: str) -> None:
        """Handle an incoming chat message from the remote host.

        This method should be called by the message handler
        when a chat message is received.

        Args:
            text: Chat message text received
        """
        chat_msg = ChatMessage(text=text, is_from_self=False)
        self._messages.append(chat_msg)
        if self._on_message_received:
            self._on_message_received(chat_msg)
        logger.info(f"Received chat message: {text}")


# Module-level logger
import logging

logger = logging.getLogger(__name__)
