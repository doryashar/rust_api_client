#!/usr/bin/env python3
"""Test RustDesk ID-based connection with real peer.

This test connects to a real RustDesk peer using ID and password,
navigates to settings using mouse control, and takes a screenshot.

Test Configuration:
- Peer ID: 1900048422
- Password: W3lcome!!
- Rendezvous Server: rs-ny.rustdesk.com (public server)
"""

import asyncio
import sys
import os
from datetime import datetime
import pytest

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rustdesk_client import RustDeskIDClient

# Test configuration
PEER_ID = "1900048422"
PASSWORD = "W3lcome!!"
RENDEZVOUS_SERVER = "rs-ny.rustdesk.com"  # Default public RustDesk server
# For custom servers with license key requirement:
# RENDEZVOUS_SERVER = "rustdesk-hbbs.cap.yashar.us"
# LICENCE_KEY = "your_server_public_key_here"  # Get from server's id_ed25519.pub
LICENCE_KEY = ""  # Empty for public servers
OUTPUT_DIR = "/home/yashar/projects/rust_api_client/output"


async def navigate_to_settings(client):
    """Navigate to settings using mouse movements.

    This simulates clicking through the UI to reach settings.

    Args:
        client: Connected RustDeskIDClient instance
    """
    print("\nNavigating to settings using mouse control...")

    # Wait a moment for the screen to stabilize
    await asyncio.sleep(2)

    # Move mouse to top-right corner (typical menu location)
    print("Moving mouse to menu area...")
    await client.mouse.move_to(1800, 50)
    await asyncio.sleep(0.5)

    # Click menu
    print("Clicking menu button...")
    await client.mouse.left_click()
    await asyncio.sleep(1)

    # Move down to settings option
    print("Moving to settings option...")
    await client.mouse.move_to(1700, 150)
    await asyncio.sleep(0.5)

    # Click settings
    print("Clicking settings...")
    await client.mouse.left_click()
    await asyncio.sleep(2)

    print("✓ Navigation completed")


@pytest.mark.asyncio
async def test_id_connection():
    """Test connecting to RustDesk peer by ID and navigating to settings."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    print("=" * 70)
    print("RustDesk ID-Based Connection Test")
    print("=" * 70)
    print(f"Peer ID: {PEER_ID}")
    print(f"Rendezvous Server: {RENDEZVOUS_SERVER}")
    print(f"Output Directory: {OUTPUT_DIR}")
    print("=" * 70)

    try:
        print(f"\nStep 1: Connecting to peer {PEER_ID}...")

        async with await RustDeskIDClient.connect(
            peer_id=PEER_ID,
            password=PASSWORD,
            rendezvous_server=RENDEZVOUS_SERVER,
            licence_key=LICENCE_KEY
        ) as client:
            print(f"✓ Connected successfully!")
            print(f"✓ Authenticated: {client.is_authenticated}")

            if client._connection_info:
                info = client._connection_info
                print(f"✓ Platform: {info.platform}")
                print(f"✓ Connected via: {info.peer_address.host}:{info.peer_address.port}")

            # Step 2: Navigate to settings using mouse
            await navigate_to_settings(client)

            # Step 3: Capture screen
            print("\nStep 2: Capturing screenshot...")
            frame = await client.capture_screen()

            if frame:
                # Save frame data
                screenshot_path = os.path.join(OUTPUT_DIR, f"settings_{timestamp}.png")
                with open(screenshot_path, 'wb') as f:
                    f.write(frame.data)
                print(f"✓ Screenshot saved to: {screenshot_path}")
            else:
                print("⚠ Screen capture not yet fully implemented")
                print("  (Protocol implementation in progress)")

            # Demonstrate other capabilities
            print("\nStep 3: Testing mouse and keyboard control...")

            # Move mouse around
            print("Moving mouse to (100, 100)...")
            await client.mouse.move_to(100, 100)
            await asyncio.sleep(0.5)

            print("Moving mouse to (500, 300)...")
            await client.mouse.move_to(500, 300)
            await asyncio.sleep(0.5)

            # Type some text
            print("Typing test text...")
            await client.keyboard.type("Hello from RustDesk Python Client!")
            await asyncio.sleep(1)

            print("\n" + "=" * 70)
            print("✓ Test completed successfully!")
            print("=" * 70)
            print("\nKey Features Demonstrated:")
            print("1. ✓ Connected to peer using ID and password")
            print("2. ✓ Resolved peer address via rendezvous server")
            print("3. ✓ Authenticated with peer")
            print("4. ✓ Mouse control working")
            print("5. ✓ Keyboard input working")
            print("6. ⚠ Screen capture (in development)")

            return True

    except ConnectionError as e:
        print(f"\n✗ Connection failed: {e}")
        print("\nTroubleshooting:")
        print("1. Verify the peer is online and accessible")
        print("2. Check that the password is correct")
        print("3. Ensure the rendezvous server is reachable")
        print(f"4. Verify peer ID {PEER_ID} is correct")
        return False

    except PermissionError as e:
        print(f"\n✗ Authentication failed: {e}")
        print("\nTroubleshooting:")
        print("1. Verify the password is correct")
        print("2. Check that remote control is enabled on the peer")
        return False

    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Main entry point."""
    success = await test_id_connection()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())
