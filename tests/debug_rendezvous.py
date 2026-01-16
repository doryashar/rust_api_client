#!/usr/bin/env python3
"""Debug script to test rendezvous server connection."""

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

from rustdesk_client.rendezvous_client import RendezvousClient

async def test_rendezvous():
    """Test basic rendezvous server connection."""
    server = "rustdesk-hbbs.cap.yashar.us"
    port = 21116
    peer_id = "1900048422"

    print(f"Testing connection to {server}:{port}")
    print(f"Looking up peer: {peer_id}")
    print("=" * 60)

    try:
        async with RendezvousClient(server, port) as rendezvous:
            print("✓ Connected to rendezvous server")

            # Test 1: Check if peer is online
            print(f"\nTest 1: Checking if peer {peer_id} is online...")
            online = await rendezvous.check_peer_online(peer_id)
            print(f"Peer online status: {online}")

            if online:
                # Test 2: Punch hole
                print(f"\nTest 2: Requesting peer address...")
                peer_addr = await rendezvous.punch_hole(peer_id)
                print(f"✓ Got peer address: {peer_addr.host}:{peer_addr.port}")
                print(f"  Use relay: {peer_addr.use_relay}")
                if peer_addr.relay_server:
                    print(f"  Relay server: {peer_addr.relay_server}")
            else:
                print("⚠ Peer is not online, skipping punch hole test")

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

    print("\n" + "=" * 60)
    print("✓ Test completed")
    return True

if __name__ == "__main__":
    asyncio.run(test_rendezvous())
