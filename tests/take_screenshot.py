#!/usr/bin/env python3
"""Take a screenshot using the RustDesk client."""

import asyncio
import sys
import os

# Add project to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from rustdesk_client import RustDeskClient


async def main():
    """Connect to RustDesk and take a screenshot."""
    output_dir = "/home/yashar/projects/rust_api_client/output"
    os.makedirs(output_dir, exist_ok=True)

    print("Connecting to RustDesk mock server...")

    async with await RustDeskClient.connect(
        host="localhost",
        password="test123",
        port=21115
    ) as client:
        print("Connected successfully!")

        # Move mouse to simulate going to settings
        print("Moving mouse to position...")
        await client.mouse.move_to(640, 360)
        await asyncio.sleep(0.2)

        await client.mouse.move_to(100, 100)
        await asyncio.sleep(0.2)

        # Take a screenshot
        print("Taking screenshot...")
        img = await client.screen.capture_as_image()

        # Save screenshot
        output_path = os.path.join(output_dir, "screenshot.png")
        img.save(output_path)
        print(f"Screenshot saved to: {output_path}")

        # Also get some info about the screenshot
        print(f"Screenshot size: {img.size[0]}x{img.size[1]}")
        print(f"Screenshot mode: {img.mode}")

        # Save a thumbnail as well
        thumb_path = os.path.join(output_dir, "screenshot_thumbnail.png")
        thumbnail = img.copy()
        thumbnail.thumbnail((320, 240))
        thumbnail.save(thumb_path)
        print(f"Thumbnail saved to: {thumb_path}")


if __name__ == "__main__":
    asyncio.run(main())
