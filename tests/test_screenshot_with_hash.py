#!/usr/bin/env python3
"""Test connecting to peer 154587789 using the decrypted SHA256 hash from config."""
import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from rustdesk_client.rustdesk_id_client import RustDeskIDClient


# The decrypted SHA256 hash from ~/.config/rustdesk/peers/154587789.toml
# This is SHA256(original_password + salt)
PASSWORD_HASH_154587789 = "f888c564eafa0a614661060c2bc099fb9f242306e03e94a204b743c1ac507185"
PEER_ID = "154587789"

# Also try peer 1900048422 (Linux) which we know works
PASSWORD_HASH_1900048422 = "29990396d00bdd901bc3a3b689c95c3221d7c7306369bc409795c1b60dfa895d"
PEER_ID_1900048422 = "1900048422"

RENDEZVOUS_SERVER = "rustdesk-hbbs.cap.yashar.us"
API_KEY = "5R5byNXf4E8E4tlDxr1t+RAYvMQ+0OdulP2Ug+wepFw="

# Test with peer 154587789 (Windows)
PEER_ID = PEER_ID
PASSWORD_HASH = PASSWORD_HASH_154587789


async def main():
    print("=" * 60)
    print("Testing screenshot with pre-hashed password from config")
    print("=" * 60)
    print(f"Peer ID: {PEER_ID}")
    print(f"Password Hash: {PASSWORD_HASH}")
    print()

    client = None
    try:
        print("Connecting to peer...")
        print(f"Server: {RENDEZVOUS_SERVER}")
        client = await RustDeskIDClient.connect(
            peer_id=PEER_ID,
            password=PASSWORD_HASH,
            rendezvous_server=RENDEZVOUS_SERVER,
            licence_key=API_KEY,
        )

        print(f"Connected! Peer info:")
        if client.peer_info:
            print(f"  Username: {client.peer_info.username}")
            print(f"  Hostname: {client.peer_info.hostname}")
            print(f"  Platform: {client.peer_info.platform}")

        print("\nCapturing screenshot...")
        frame = await client.capture_keyframe(timeout=15.0)

        if frame:
            print(f"Got frame! Codec: {frame.WhichOneof('union')}")
            print(f"Frame data length: {len(frame.data)} bytes")

            # Save as JPG
            output_path = Path(__file__).parent / f"screenshot_{PEER_ID}_with_hash.jpg"

            # Decode VP9 to JPG
            from tests.test_screenshot import decode_vp9_frames_to_image
            decode_vp9_frames_to_image([frame.data], str(output_path))

            print(f"\nScreenshot saved to: {output_path}")
            print(f"File size: {output_path.stat().st_size} bytes")
        else:
            print("Failed to capture frame")

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if client:
            await client.close()
            print("\nDisconnected")


if __name__ == '__main__':
    asyncio.run(main())
