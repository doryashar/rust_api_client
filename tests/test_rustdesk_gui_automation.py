#!/usr/bin/env python3
"""Real-world test for connecting to RustDesk peer and navigating to settings using GUI automation.

This test uses PyAutoGUI to automate the RustDesk GUI client to:
1. Connect to a RustDesk peer by ID and password
2. Navigate to settings using mouse movements
3. Take a screenshot and save it

Author: Created for testing RustDesk automation
Date: 2026-01-13
"""

import subprocess
import time
import os
import sys
from datetime import datetime


def setup_test_environment():
    """Setup the test environment and activate venv."""
    import_successful = False
    try:
        # Suppress tkinter warning from mouseinfo
        import warnings
        warnings.filterwarnings('ignore')

        import pyautogui
        import mss
        from PIL import Image
        import_successful = True
    except ImportError:
        print("PyAutoGUI not found. Attempting to use venv...")
        # We need to restart with the venv python
        venv_python = "/home/yashar/projects/rust_api_client/venv/bin/python3"
        if os.path.exists(venv_python):
            print(f"Restarting with venv python: {venv_python}")
            os.execv(venv_python, [venv_python] + sys.argv)
        else:
            raise ImportError("PyAutoGUI not available and venv not found")

    if not import_successful:
        import warnings
        warnings.filterwarnings('ignore')
        import pyautogui
        import mss
        from PIL import Image

    return pyautogui, mss, Image


# Setup and imports
pyautogui, mss, Image = setup_test_environment()

# Test configuration
RUSTDESK_ID = "1900048422"
RUSTDESK_PASSWORD = "retwej"
OUTPUT_DIR = "/home/yashar/projects/rust_api_client/output"


def find_rustdesk_window():
    """Find RustDesk windows."""
    try:
        windows = pyautogui.getAllWindows()
        rustdesk_windows = [w for w in windows if 'rustdesk' in w.title.lower()]
        return rustdesk_windows
    except Exception as e:
        print(f"Warning: Could not enumerate windows: {e}")
        return []


def launch_rustdesk():
    """Launch RustDesk if not already running."""
    print("Checking for running RustDesk instances...")

    # Check if RustDesk is already running
    result = subprocess.run(
        ["ps", "aux"],
        capture_output=True,
        text=True
    )

    if "rustdesk" in result.stdout:
        print("✓ RustDesk is already running")
        return True

    print("Launching RustDesk...")
    try:
        subprocess.Popen(
            ["rustdesk"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        time.sleep(3)  # Wait for RustDesk to start
        print("✓ RustDesk launched")
        return True
    except Exception as e:
        print(f"✗ Failed to launch RustDesk: {e}")
        return False


def connect_to_peer():
    """Connect to the RustDesk peer using GUI automation."""
    print(f"\nConnecting to peer {RUSTDESK_ID}...")

    # Set up failsafe
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.5

    # Get screen size
    screen_width, screen_height = pyautogui.size()
    print(f"Screen resolution: {screen_width}x{screen_height}")

    # Click on the ID input field (usually in the center-top area)
    # Adjust these coordinates based on your screen size and RustDesk layout
    id_field_x = screen_width // 2
    id_field_y = screen_height // 4

    print(f"Clicking on ID field at approximately ({id_field_x}, {id_field_y})...")
    pyautogui.click(id_field_x, id_field_y)
    time.sleep(0.5)

    # Clear any existing text
    pyautogui.hotkey('ctrl', 'a')
    time.sleep(0.2)

    # Type the peer ID
    print(f"Typing peer ID: {RUSTDESK_ID}")
    pyautogui.typewrite(RUSTDESK_ID, interval=0.1)
    time.sleep(0.5)

    # Press Tab to move to password field (or click Connect)
    print("Pressing Tab...")
    pyautogui.press('tab')
    time.sleep(0.5)

    # Press Enter or click Connect button
    print("Pressing Enter to connect...")
    pyautogui.press('enter')
    time.sleep(2)

    # If password prompt appears, enter password
    print(f"Typing password: {RUSTDESK_PASSWORD}")
    pyautogui.typewrite(RUSTDESK_PASSWORD, interval=0.1)
    time.sleep(0.5)
    pyautogui.press('enter')

    # Wait for connection to establish
    print("Waiting for connection to establish (10 seconds)...")
    time.sleep(10)

    print("✓ Connection attempt completed")
    return True


def navigate_to_settings():
    """Navigate to settings using mouse movements."""
    print("\nNavigating to settings...")

    pyautogui.PAUSE = 1.0

    # Get screen size
    screen_width, screen_height = pyautogui.size()

    # Strategy 1: Try clicking hamburger menu (top-right corner)
    print("Looking for menu button in top-right corner...")
    menu_x = screen_width - 100
    menu_y = 50

    print(f"Moving mouse to ({menu_x}, {menu_y})...")
    pyautogui.moveTo(menu_x, menu_y, duration=0.5)
    time.sleep(0.5)

    print("Clicking menu button...")
    pyautogui.click()
    time.sleep(1)

    # Strategy 2: Look for settings icon/text (usually appears after menu click)
    # Try moving down to find settings option
    print("Looking for settings option...")
    settings_y = menu_y + 150

    pyautogui.moveTo(menu_x, settings_y, duration=0.5)
    time.sleep(0.5)

    print("Clicking settings option...")
    pyautogui.click()
    time.sleep(2)

    # Alternative: Try keyboard shortcut if available
    # Some RustDesk versions support Ctrl+Comma for settings
    print("Trying keyboard shortcut (Ctrl+,)...")
    pyautogui.hotkey('ctrl', ',')
    time.sleep(1)

    print("✓ Navigation attempt completed")
    return True


def take_screenshot():
    """Take a screenshot and save it to the output directory."""
    print("\nTaking screenshot...")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Take screenshot using mss (faster and more reliable)
    with mss.mss() as sct:
        # Capture all monitors
        monitor = sct.monitors[0]  # All monitors
        screenshot = sct.grab(monitor)

        # Convert to PIL Image
        img = Image.frombytes('RGB', screenshot.size, screenshot.bgra, 'raw', 'BGRX')

        # Save full screenshot
        screenshot_path = os.path.join(OUTPUT_DIR, f"rustdesk_settings_{timestamp}.png")
        img.save(screenshot_path)
        print(f"✓ Screenshot saved to: {screenshot_path}")

        # Also save a thumbnail
        thumbnail_path = os.path.join(OUTPUT_DIR, f"rustdesk_settings_thumb_{timestamp}.png")
        thumbnail = img.copy()
        thumbnail.thumbnail((640, 480))
        thumbnail.save(thumbnail_path)
        print(f"✓ Thumbnail saved to: {thumbnail_path}")

        # Print screenshot info
        print(f"\nScreenshot details:")
        print(f"  Size: {img.size[0]}x{img.size[1]}")
        print(f"  Mode: {img.mode}")
        print(f"  Format: PNG")

        return screenshot_path


def main():
    """Main test function."""
    print("=" * 70)
    print("RustDesk GUI Automation Test - Connect to Peer and Navigate to Settings")
    print("=" * 70)
    print(f"Target Peer ID: {RUSTDESK_ID}")
    print(f"Output Directory: {OUTPUT_DIR}")
    print("=" * 70)
    print("\nIMPORTANT NOTES:")
    print("- Move your mouse to any corner to trigger PyAutoGUI's FAILSAFE")
    print("- This test will control your mouse and keyboard")
    print("- Make sure RustDesk window is visible")
    print("- Coordinates may need adjustment based on your screen layout")
    print("=" * 70)

    try:
        # Step 1: Launch RustDesk
        if not launch_rustdesk():
            print("\n✗ Failed to launch RustDesk")
            return False

        # Give user time to prepare
        print("\nStarting automation in 3 seconds...")
        for i in range(3, 0, -1):
            print(f"{i}...")
            time.sleep(1)

        # Step 2: Connect to peer
        connect_to_peer()

        # Step 3: Navigate to settings
        navigate_to_settings()

        # Step 4: Take screenshot
        screenshot_path = take_screenshot()

        print("\n" + "=" * 70)
        print("✓ Test completed successfully!")
        print("=" * 70)
        print(f"\nScreenshot saved to: {screenshot_path}")
        print("\nPlease manually verify:")
        print("1. The RustDesk connection was established")
        print("2. Settings screen is visible in the screenshot")
        print("3. The screenshot shows the expected content")

        return True

    except KeyboardInterrupt:
        print("\n\n✗ Test interrupted by user")
        return False
    except Exception as e:
        print(f"\n\n✗ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
