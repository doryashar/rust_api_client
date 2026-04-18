"""Mouse controller for RustDesk remote control.

Provides methods for controlling the remote mouse including movement,
clicking, holding, releasing, and scrolling.
"""

from typing import Optional

from rustdesk_client.protocol import (
    MouseEvent,
    MouseEventType,
    MouseButton,
    create_mouse_event,
)


class MouseController:
    """Controller for sending mouse events to a RustDesk host.

    This class provides methods to control the remote mouse through
    a connected RustDesk session.
    """

    def __init__(self, send_callback):
        """Initialize the mouse controller.

        Args:
            send_callback: Async function to send mouse events to the host.
                          Should accept a MouseEvent object.
        """
        self._send = send_callback
        self._current_x = 0
        self._current_y = 0
        self._pressed_buttons: set[MouseButton] = set()

    async def move_to(self, x: int, y: int) -> None:
        """Move the mouse to the specified position.

        Args:
            x: X coordinate on the remote screen
            y: Y coordinate on the remote screen

        Example:
            >>> await mouse.move_to(100, 200)
        """
        event = create_mouse_event(x, y, MouseEventType.MOVE)
        await self._send(event)
        self._current_x = x
        self._current_y = y

    async def move_relative(self, dx: int, dy: int) -> None:
        """Move the mouse relative to the current position.

        Args:
            dx: Change in X coordinate
            dy: Change in Y coordinate

        Example:
            >>> await mouse.move_relative(10, 5)  # Move 10 pixels right, 5 down
        """
        event = create_mouse_event(dx, dy, MouseEventType.MOVE_RELATIVE)
        await self._send(event)
        self._current_x += dx
        self._current_y += dy

    async def click(
        self, button: MouseButton = MouseButton.LEFT, count: int = 1
    ) -> None:
        """Click a mouse button one or more times.

        Args:
            button: The mouse button to click (default: LEFT)
            count: Number of clicks (default: 1)

        Example:
            >>> await mouse.click()  # Left click once
            >>> await mouse.click(MouseButton.RIGHT)  # Right click
            >>> await mouse.click(MouseButton.LEFT, 2)  # Double click
        """
        for _ in range(count):
            await self._press_button(button)
            await self._release_button(button)

    async def press(self, button: MouseButton = MouseButton.LEFT) -> None:
        """Press and hold a mouse button (without releasing).

        Args:
            button: The mouse button to press (default: LEFT)

        Example:
            >>> await mouse.press(MouseButton.LEFT)
            >>> # Mouse is now held down...
            >>> await mouse.release(MouseButton.LEFT)
        """
        await self._press_button(button)
        self._pressed_buttons.add(button)

    async def release(self, button: MouseButton = MouseButton.LEFT) -> None:
        """Release a currently pressed mouse button.

        Args:
            button: The mouse button to release (default: LEFT)

        Example:
            >>> await mouse.release(MouseButton.LEFT)
        """
        await self._release_button(button)
        self._pressed_buttons.discard(button)

    async def _press_button(self, button: MouseButton) -> None:
        """Send a button down event.

        Args:
            button: The mouse button to press
        """
        event = create_mouse_event(
            self._current_x, self._current_y, MouseEventType.DOWN, button
        )
        await self._send(event)

    async def _release_button(self, button: MouseButton) -> None:
        """Send a button up event.

        Args:
            button: The mouse button to release
        """
        event = create_mouse_event(
            self._current_x, self._current_y, MouseEventType.UP, button
        )
        await self._send(event)

    async def left_click(self) -> None:
        """Click the left mouse button.

        Example:
            >>> await mouse.left_click()
        """
        await self.click(MouseButton.LEFT)

    async def right_click(self) -> None:
        """Click the right mouse button.

        Example:
            >>> await mouse.right_click()
        """
        await self.click(MouseButton.RIGHT)

    async def middle_click(self) -> None:
        """Click the middle mouse button.

        Example:
            >>> await mouse.middle_click()
        """
        await self.click(MouseButton.MIDDLE)

    async def hold_left(self) -> None:
        """Hold down the left mouse button.

        Example:
            >>> await mouse.hold_left()
        """
        await self.press(MouseButton.LEFT)

    async def release_left(self) -> None:
        """Release the left mouse button.

        Example:
            >>> await mouse.release_left()
        """
        await self.release(MouseButton.LEFT)

    async def hold_right(self) -> None:
        """Hold down the right mouse button.

        Example:
            >>> await mouse.hold_right()
        """
        await self.press(MouseButton.RIGHT)

    async def release_right(self) -> None:
        """Release the right mouse button.

        Example:
            >>> await mouse.release_right()
        """
        await self.release(MouseButton.RIGHT)

    async def scroll(self, delta: int) -> None:
        """Scroll the mouse wheel.

        Args:
            delta: Scroll amount (positive for up, negative for down)

        Example:
            >>> await mouse.scroll(5)   # Scroll up
            >>> await mouse.scroll(-3)  # Scroll down
        """
        # Scale the delta for better scroll sensitivity
        # RustDesk expects values around 120 per scroll unit
        scaled_delta = delta * 120
        event = create_mouse_event(
            self._current_x, self._current_y, MouseEventType.WHEEL,
            wheel_delta=scaled_delta
        )
        await self._send(event)

    async def scroll_up(self, amount: int = 1) -> None:
        """Scroll up.

        Args:
            amount: Number of scroll units

        Example:
            >>> await mouse.scroll_up(3)
        """
        await self.scroll(amount)

    async def scroll_down(self, amount: int = 1) -> None:
        """Scroll down.

        Args:
            amount: Number of scroll units

        Example:
            >>> await mouse.scroll_down(3)
        """
        await self.scroll(-amount)

    @property
    def position(self) -> tuple[int, int]:
        """Get the current mouse position.

        Returns:
            Tuple of (x, y) coordinates

        Example:
            >>> x, y = mouse.position
        """
        return (self._current_x, self._current_y)

    @property
    def pressed_buttons(self) -> set[MouseButton]:
        """Get the set of currently pressed buttons.

        Returns:
            Set of MouseButton values

        Example:
            >>> if MouseButton.LEFT in mouse.pressed_buttons:
            ...     print("Left button is pressed")
        """
        return self._pressed_buttons.copy()

    async def release_all(self) -> None:
        """Release all currently pressed buttons.

        Example:
            >>> await mouse.release_all()
        """
        for button in list(self._pressed_buttons):
            await self.release(button)
