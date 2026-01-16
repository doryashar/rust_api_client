# RustDesk Python Client

A Python client for controlling RustDesk remote desktop hosts. This library allows you to connect to RustDesk hosts and perform remote control operations including mouse control, keyboard input, and screen capture.

## Features

- **ID-Based Connection**: Connect to peers using RustDesk ID and password (like the official client)
- **Mouse Control**: Move, click, hold, release, and scroll
- **Keyboard Input**: Send keystrokes, type text, and use hotkeys
- **Screen Capture**: Capture screenshots from remote displays
- **Async API**: Built on asyncio for efficient concurrent operations
- **Rendezvous Protocol**: Full support for NAT traversal and peer resolution

## Installation

```bash
pip install rustdesk-client
```

Or install from source:

```bash
git clone https://github.com/yourusername/rustdesk-client.git
cd rustdesk-client
pip install -e .
```

## Quick Start

### Connect by Peer ID (Recommended)

```python
import asyncio
from rustdesk_client import RustDeskIDClient

async def main():
    # Connect to a RustDesk peer using ID and password
    async with await RustDeskIDClient.connect(
        peer_id="1900048422",
        password="your_password",
        rendezvous_server="rustdesk-hbbs.cap.yashar.us"  # Or use default public servers
    ) as client:
        # Move mouse
        await client.mouse.move_to(500, 300)

        # Click
        await client.mouse.left_click()

        # Type text
        await client.keyboard.type("Hello, World!")

        # Capture screen (in development)
        frame = await client.capture_screen()

asyncio.run(main())
```

### Connect by Direct IP (For Testing)

```python
import asyncio
from rustdesk_client import RustDeskClient

async def main():
    # Connect to a RustDesk host by IP address
    async with await RustDeskClient.connect(
        host="192.168.1.100",
        password="your_password"
    ) as client:
        # Take a screenshot
        img = await client.screen.capture_as_image()
        img.save("screenshot.png")

        # Move mouse
        await client.mouse.move_to(500, 300)

        # Click
        await client.mouse.left_click()

        # Type text
        await client.keyboard.type("Hello, World!")

asyncio.run(main())
```

## Documentation

Full documentation is available in the [docs](./docs) directory:

- [ID-Based Connection](./docs/id_based_connection.md) - Connect using peer ID and password (**NEW!**)
- [LICENSE_MISMATCH Research](./docs/LICENSE_MISMATCH_research.md) - Understanding and fixing LICENSE_MISMATCH errors
- [Mouse Control](./docs/mouse_control.md) - Detailed mouse control documentation
- [Keyboard Input](./docs/keyboard_input.md) - Detailed keyboard input documentation
- [Screen Capture](./docs/screen_capture.md) - Detailed screen capture documentation
- [Protocol](./docs/protocol.md) - Protocol implementation details

## Development

### Running Tests

```bash
pytest tests/
```

### Code Formatting

```bash
black rustdesk_client/ tests/
```

### Type Checking

```bash
mypy rustdesk_client/
```

## Protocol Information

This client is based on the RustDesk protocol as documented in their source code:
- [RustDesk Repository](https://github.com/rustdesk/rustdesk)
- [Input Service Source](https://github.com/rustdesk/rustdesk/blob/master/src/server/input_service.rs)

## License

This project is licensed under the MIT License.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Support

For issues and questions, please open an issue on GitHub.
