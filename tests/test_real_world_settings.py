#!/usr/bin/env python3
"""Real-world test for navigating to settings and taking a screenshot.

This test connects to an actual RustDesk server (not a mock), navigates to
settings using mouse control, and captures a screenshot.
"""

import asyncio
import sys
import os
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rustdesk_client import RustDeskClient


# RustDesk connection configuration
# Note: RustDesk ID needs to be resolved to an actual host IP
RUSTDESK_ID = "1900048422"
RUSTDESK_PASSWORD = "retwej"

# For direct connection, you may need to specify the host IP
# If connecting through RustDesk relay, additional configuration is needed
# For now, attempting common RustDesk ports
RUSTDESK_HOST = "localhost"  # Change this to the actual host IP or hostname
RUSTDESK_PORT = 21114  # Default RustDesk API port


async def navigate_to_settings(client):
    """Navigate to settings using mouse movements.

    This simulates a user clicking through the UI to reach settings.
    The exact coordinates will depend on the RustDesk UI layout.

    Args:
        client: Connected RustDeskClient instance
    """
    print("Navigating to settings...")

    # Wait a moment for the screen to stabilize
    await asyncio.sleep(1)

    # Take initial screenshot to see what we're working with
    print("Taking initial screenshot...")
    img = await client.screen.capture_as_image()
    print(f"Screen resolution: {img.size[0]}x{img.size[1]}")

    # Typical RustDesk settings location:
    # Usually in top-right corner or accessible via menu
    # These coordinates are approximate and may need adjustment

    # Option 1: Click on hamburger menu (often top-right)
    print("Clicking on menu area (top-right corner)...")
    menu_x = img.size[0] - 50  # 50 pixels from right edge
    menu_y = 30  # 30 pixels from top

    await client.mouse.move_to(menu_x, menu_y)
    await asyncio.sleep(0.5)
    await client.mouse.left_click()
    await asyncio.sleep(0.5)

    # Option 2: Click on settings icon (usually appears after menu click)
    # Settings is often in a dropdown menu
    print("Looking for settings option...")
    settings_x = menu_x - 100
    settings_y = menu_y + 100

    await client.mouse.move_to(settings_x, settings_y)
    await asyncio.sleep(0.5)
    await client.mouse.left_click()
    await asyncio.sleep(1)

    print("Should be at settings now (or close to it)")


async def test_real_world_settings_navigation():
    """Test connecting to real RustDesk server and navigating to settings."""
    output_dir = "/home/yashar/projects/rust_api_client/output"
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    print("=" * 60)
    print("Real-World RustDesk Settings Navigation Test")
    print("=" * 60)
    print(f"RustDesk ID: {RUSTDESK_ID}")
    print(f"Host: {RUSTDESK_HOST}")
    print(f"Port: {RUSTDESK_PORT}")
    print(f"Output directory: {output_dir}")
    print("=" * 60)

    try:
        print(f"\nConnecting to RustDesk server at {RUSTDESK_HOST}:{RUSTDESK_PORT}...")

        async with await RustDeskClient.connect(
            host=RUSTDESK_HOST,
            password=RUSTDESK_PASSWORD,
            port=RUSTDESK_PORT,
            timeout=10.0
        ) as client:
            print("✓ Connected successfully!")
            print(f"✓ Authenticated: {client.is_authenticated}")

            # Navigate to settings using mouse
            await navigate_to_settings(client)

            # Take screenshot after navigation
            print("\nTaking final screenshot...")
            screenshot = await client.screen.capture_as_image()

            # Save screenshot
            screenshot_path = os.path.join(
                output_dir,
                f"settings_screenshot_{timestamp}.png"
            )
            screenshot.save(screenshot_path)
            print(f"✓ Screenshot saved to: {screenshot_path}")

            # Also save a thumbnail
            thumbnail_path = os.path.join(
                output_dir,
                f"settings_thumbnail_{timestamp}.png"
            )
            thumbnail = screenshot.copy()
            thumbnail.thumbnail((320, 240))
            thumbnail.save(thumbnail_path)
            print(f"✓ Thumbnail saved to: {thumbnail_path}")

            # Print screenshot info
            print(f"\nScreenshot details:")
            print(f"  Size: {screenshot.size[0]}x{screenshot.size[1]}")
            print(f"  Mode: {screenshot.mode}")
            print(f"  Format: PNG")

            print("\n" + "=" * 60)
            print("Test completed successfully!")
            print("=" * 60)

            return True

    except ConnectionError as e:
        print(f"\n✗ Connection failed: {e}")
        print("\nTroubleshooting:")
        print("1. Verify the RustDesk server is running and accessible")
        print("2. Check that the host IP/hostname is correct")
        print(f"3. Ensure port {RUSTDESK_PORT} is open and accessible")
        print("4. Verify the password is correct")
        print("\nFor RustDesk ID-based connections:")
        print("- You may need to configure relay server settings")
        print("- Or use the direct IP address of the target machine")
        return False

    except PermissionError as e:
        print(f"\n✗ Authentication failed: {e}")
        print("\nTroubleshooting:")
        print("1. Verify the password is correct")
        print("2. Check that remote control is enabled on the host")
        return False

    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Main entry point for the test."""
    success = await test_real_world_settings_navigation()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    # Configuration note
    print("\n" + "!" * 60)
    print("CONFIGURATION REQUIRED:")
    print(f"Please update RUSTDESK_HOST in this file to the actual")
    print(f"IP address or hostname of the RustDesk server with ID {RUSTDESK_ID}")
    print("!" * 60 + "\n")

    # Run the test
    asyncio.run(main())
