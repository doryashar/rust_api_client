"""RustDesk Python Client - A Python client for RustDesk remote control.

This library allows you to connect to RustDesk hosts and perform remote control operations
including mouse control, keyboard input, and screen capture.

Two connection methods are supported:
1. Direct connection via IP address (RustDeskClient) - for testing with mock servers
2. ID-based connection (RustDeskIDClient) - for connecting to real RustDesk peers using ID and password
"""

# Import RustDeskClient conditionally (requires websockets)
try:
    from rustdesk_client.client import RustDeskClient
except ImportError:
    RustDeskClient = None  # websockets not available
from rustdesk_client.rustdesk_id_client import RustDeskIDClient
from rustdesk_client.rendezvous_client import RendezvousClient
from rustdesk_client.credentials import CredentialsManager, ClientCredentials
from rustdesk_client.address_book import AddressBook, AddressBookEntry
from rustdesk_client.mouse import MouseController
from rustdesk_client.keyboard import KeyboardController
from rustdesk_client.screen import ScreenCapture
from rustdesk_client.protocol import (
    MouseEventType,
    MouseButton,
    ControlKey,
    KeyboardMode,
    MouseEvent,
    KeyEvent,
)

__version__ = "0.2.0"
__all__ = [
    "RustDeskClient",
    "RustDeskIDClient",
    "RendezvousClient",
    "CredentialsManager",
    "ClientCredentials",
    "AddressBook",
    "AddressBookEntry",
    "MouseController",
    "KeyboardController",
    "ScreenCapture",
    "MouseEventType",
    "MouseButton",
    "ControlKey",
    "KeyboardMode",
    "MouseEvent",
    "KeyEvent",
]
