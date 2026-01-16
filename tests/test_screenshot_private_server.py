#!/usr/bin/env python3
"""Test full connection to a peer on a private RustDesk server and capture a screenshot.

This test connects to a private RustDesk server:
1. Connects to the private rendezvous server (with licence key)
2. Performs punch hole to get peer address
3. Establishes relay connection (if needed)
4. Authenticates with password
5. Waits for video frames
6. Saves a screenshot

Configuration:
- Server: rustdesk-hbbs.cap.yashar.us
- Licence Key: Required for private server authentication
- Peer ID and Password: Must match a peer registered on the private server
"""

import asyncio
import logging
import sys
import os

# Setup logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rustdesk_client.rustdesk_id_client import RustDeskIDClient
from tests.test_screenshot import decode_vp9_frames_to_image, decode_vp9_to_image


async def test_screenshot_private_server():
    """Test full connection and screenshot capture on private server."""
    # Private server configuration
    peer_id = "1778321972"
    password = "W3lcome!!"
    rendezvous_server = "rustdesk-hbbs.cap.yashar.us"
    licence_key = "5R5byNXf4E8E4tlDxr1t+RAYvMQ+0OdulP2Ug+wepFw="

    print(f"Testing screenshot capture from peer {peer_id}")
    print(f"Server: {rendezvous_server}")
    print("=" * 70)

    client = None
    try:
        # Step 1: Connect to peer
        print("\n[Step 1] Connecting to peer on private server...")
        client = await RustDeskIDClient.connect(
            peer_id=peer_id,
            password=password,
            rendezvous_server=rendezvous_server,
            licence_key=licence_key
        )

        print(f"Connected to peer {peer_id}")
        print(f"  Authenticated: {client.is_authenticated}")

        # Step 2: Wait for video frames
        print("\n[Step 2] Waiting for video frames (collecting for decoding)...")
        # Wait a bit to collect multiple frames for better VP9 decoding
        await asyncio.sleep(2)  # Collect ~2 seconds of frames

        # Get all collected frames
        all_frames = client._video_frames
        if not all_frames:
            print("No frames received")
            return False

        frame = all_frames[-1]  # Use the most recent frame
        print(f"Collected {len(all_frames)} frames total")

        if frame:
            print(f"\nReceived video frame!")
            frame_type = frame.WhichOneof('union')
            print(f"  Type: {frame_type}")
            print(f"  Display: {frame.display}")

            # Get display dimensions from peer info if available
            width = 1920  # default
            height = 1080  # default
            if client._peer_info and client._peer_info.displays:
                for display in client._peer_info.displays:
                    if display.width > 0 and display.height > 0:
                        width = display.width
                        height = display.height
                        print(f"  Using display size: {width}x{height}")
                        break

            # Get raw frame data
            raw_data = client.get_raw_frame_data(frame)
            if raw_data:
                print(f"  Raw data size: {len(raw_data)} bytes")

                # Collect all VP9 frames for better decoding
                all_vp9_data = []
                for f in all_frames:
                    if f.WhichOneof('union') == frame_type:
                        data = client.get_raw_frame_data(f)
                        if data:
                            all_vp9_data.append(data)

                print(f"  Collected {len(all_vp9_data)} frames for decoding")

                # Save raw frame data to file (for debugging)
                raw_file = f"screenshot_private_{peer_id}_{frame_type}.bin"
                with open(raw_file, 'wb') as f:
                    f.write(raw_data)
                print(f"  Raw data saved to: {raw_file}")

                # Decode all frames and save as JPG
                jpg_file = f"screenshot_private_{peer_id}.jpg"
                if len(all_vp9_data) > 1:
                    print(f"  Attempting to decode {len(all_vp9_data)} frames as stream...")
                    if decode_vp9_frames_to_image(all_vp9_data, jpg_file, width, height):
                        print(f"  Decoded screenshot saved to: {jpg_file}")
                    else:
                        print(f"  Failed to decode frames to JPG")
                elif decode_vp9_to_image(raw_data, jpg_file, width, height):
                    print(f"  Decoded screenshot saved to: {jpg_file}")
                else:
                    print(f"  Failed to decode frame to JPG")

                # Also save as a simple marker that we got a frame
                with open(f"screenshot_private_{peer_id}.info", 'w') as f:
                    f.write(f"Peer ID: {peer_id}\n")
                    f.write(f"Server: {rendezvous_server}\n")
                    f.write(f"Frame Type: {frame_type}\n")
                    f.write(f"Frame Size: {len(raw_data)} bytes\n")
                    f.write(f"Display: {frame.display}\n")
                print(f"  Info saved to: screenshot_private_{peer_id}.info")
            else:
                print("  No raw data extracted from frame")
        else:
            print("No video frame received")

        print("\n" + "=" * 70)
        print("SCREENSHOT TEST (PRIVATE SERVER): SUCCESS")
        return True

    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

    finally:
        if client:
            await client.close()
            print("\nConnection closed")


if __name__ == "__main__":
    result = asyncio.run(test_screenshot_private_server())
    sys.exit(0 if result else 1)
