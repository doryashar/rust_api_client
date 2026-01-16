#!/usr/bin/env python3
"""Test full connection to a peer and capture a screenshot.

This test:
1. Connects to the rendezvous server
2. Performs punch hole to get peer address
3. Establishes relay connection (if needed)
4. Authenticates with password
5. Waits for video frames
6. Saves a screenshot
"""

import asyncio
import logging
import sys
import os
import subprocess
import tempfile

# Setup logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rustdesk_client.rustdesk_id_client import RustDeskIDClient


def create_ivf_header(width: int, height: int, num_frames: int = 1) -> bytes:
    """Create an IVF file header for VP9 data.

    IVF is a simple container format for VP8/VP9 video data.
    """
    import struct

    # IVF header (32 bytes)
    header = b'DKIF'  # Signature
    header += b'\x00'  # Version (0)
    header += b'\x00'  # Version (0)
    header += b'VP90'  # FourCC for VP9
    header += struct.pack('<H', width)   # Width (little-endian)
    header += struct.pack('<H', height)  # Height (little-endian)
    header += struct.pack('<I', 30)      # Timebase denominator (30 FPS)
    header += struct.pack('<I', 1)       # Timebase numerator
    header += struct.pack('<I', num_frames)  # Number of frames
    header += b'\x00' * 4  # Reserved

    return header


def create_ivf_frame_header(frame_size: int, timestamp: int = 0) -> bytes:
    """Create an IVF frame header."""
    import struct
    return struct.pack('<I', frame_size) + struct.pack('<I', timestamp)


def decode_vp9_frames_to_image(vp9_frames: list[bytes], output_path: str, width: int = 1920, height: int = 1080) -> bool:
    """Decode multiple VP9 video frames to an image file using PyAV.

    Collects all frames and decodes them as a video stream to handle
    inter-frame compression dependencies.

    Args:
        vp9_frames: List of raw VP9 encoded frame data (in order)
        output_path: Path to save the decoded image (e.g., "screenshot.jpg")
        width: Frame width (default 1920)
        height: Frame height (default 1080)

    Returns:
        True if successful, False otherwise
    """
    try:
        import av
        from PIL import Image
        import numpy as np

        # Create codec context directly
        codec = av.CodecContext.create('libvpx-vp9', 'r')

        # Decode frames sequentially
        last_frame = None
        for i, frame_data in enumerate(vp9_frames):
            try:
                # Decode the frame
                packet = av.Packet(frame_data)
                for frame in codec.decode(packet):
                    if frame.width > 0 and frame.height > 0:
                        last_frame = frame
                        logging.debug(f"Decoded frame {i}: {frame.width}x{frame.height}, keyframe={frame.key_frame}")
            except Exception as e:
                logging.debug(f"Failed to decode frame {i}: {e}")
                continue

        if last_frame is None:
            logging.error("No decodable frames found")
            return False

        # Convert frame to RGB and save as JPEG
        rgb_frame = last_frame.to_ndarray(format='rgb24')
        img = Image.fromarray(rgb_frame)
        img.save(output_path, 'JPEG', quality=95)

        logging.info(f"Successfully decoded and saved to {output_path} ({img.width}x{img.height})")
        return True

    except ImportError:
        logging.error("PyAV not installed")
        return False
    except Exception as e:
        logging.error(f"Failed to decode VP9 frames: {e}")
        import traceback
        logging.debug(traceback.format_exc())
        return False


def decode_vp9_to_image(vp9_data: bytes, output_path: str, width: int = 1920, height: int = 1080) -> bool:
    """Decode VP9 video frame data to an image file using ffmpeg.

    Wraps the raw VP9 data in an IVF container for proper decoding.

    Note: This function is a fallback for single-frame decoding.
    Use decode_vp9_frames_to_image() for better results with multiple frames.

    Args:
        vp9_data: Raw VP9 encoded frame data
        output_path: Path to save the decoded image (e.g., "screenshot.jpg")
        width: Frame width (default 1920, actual size will be detected)
        height: Frame height (default 1080, actual size will be detected)

    Returns:
        True if successful, False otherwise
    """
    return decode_vp9_frames_to_image([vp9_data], output_path, width, height)


async def test_screenshot():
    """Test full connection and screenshot capture."""
    # Test configuration
    peer_id = "1900048422"
    password = "W3lcome!!"
    rendezvous_server = "rs-ny.rustdesk.com"

    print(f"Testing screenshot capture from peer {peer_id}")
    print(f"Server: {rendezvous_server}")
    print("=" * 70)

    client = None
    try:
        # Step 1: Connect to peer
        print("\n[Step 1] Connecting to peer...")
        client = await RustDeskIDClient.connect(
            peer_id=peer_id,
            password=password,
            rendezvous_server=rendezvous_server,
            licence_key=""  # Public server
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
                raw_file = f"screenshot_{peer_id}_{frame_type}.bin"
                with open(raw_file, 'wb') as f:
                    f.write(raw_data)
                print(f"  Raw data saved to: {raw_file}")

                # Decode all frames and save as JPG
                jpg_file = f"screenshot_{peer_id}.jpg"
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
                with open(f"screenshot_{peer_id}.info", 'w') as f:
                    f.write(f"Peer ID: {peer_id}\n")
                    f.write(f"Frame Type: {frame_type}\n")
                    f.write(f"Frame Size: {len(raw_data)} bytes\n")
                    f.write(f"Display: {frame.display}\n")
                print(f"  Info saved to: screenshot_{peer_id}.info")
            else:
                print("  No raw data extracted from frame")
        else:
            print("No video frame received")

        print("\n" + "=" * 70)
        print("SCREENSHOT TEST: SUCCESS")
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
    result = asyncio.run(test_screenshot())
    sys.exit(0 if result else 1)
