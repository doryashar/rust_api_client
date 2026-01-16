#!/usr/bin/env python3
"""Test relay connection to a peer via RustDesk relay server.

This test:
1. Connects to the rendezvous server
2. Sends PunchHoleRequest to get peer address and relay server
3. If relay server is provided, establishes relay connection
4. Verifies the relay connection is working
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

from rustdesk_client.rendezvous_client import RendezvousClient, PeerAddress


async def test_relay_connection():
    """Test relay connection to a peer."""
    # Test configuration - using public RustDesk server
    server = "rs-ny.rustdesk.com"
    port = 21116
    peer_id = "1900048422"  # Test peer ID

    print(f"Testing relay connection to peer {peer_id}")
    print(f"via rendezvous server {server}:{port}")
    print("=" * 70)

    rendezvous = RendezvousClient(
        server,
        port,
        use_tcp=True,
        licence_key="",
        auto_register=False  # Don't register - we're a client, not a host
    )

    try:
        # Step 1: Connect to rendezvous server
        print("\n[Step 1] Connecting to rendezvous server...")
        await rendezvous.connect()
        print("TCP connection established")

        # Step 2: Send PunchHoleRequest
        print(f"\n[Step 2] Requesting hole punch for peer {peer_id}...")
        peer_address = await rendezvous.punch_hole(peer_id)

        print(f"\nPunchHoleResponse received:")
        print(f"  - Peer address: {peer_address.host}:{peer_address.port}")
        print(f"  - Relay server: {peer_address.relay_server or 'None'}")
        print(f"  - Use relay: {peer_address.use_relay}")

        if not peer_address.relay_server:
            print("\nNo relay server provided - direct connection possible")
            print("Test complete (no relay needed)")
            return True

        # Step 3: Request relay connection
        print(f"\n[Step 3] Requesting relay connection via {peer_address.relay_server}...")
        relay_reader, relay_writer = await rendezvous.request_relay(
            peer_id=peer_id,
            relay_server=peer_address.relay_server,
            conn_type=0  # DEFAULT_CONN
        )

        print("\nRelay connection established!")
        print(f"  - Local address: {relay_writer.get_extra_info('sockname')}")
        print(f"  - Remote address: {relay_writer.get_extra_info('peername')}")

        # Step 4: Verify connection is active
        print("\n[Step 4] Verifying relay connection...")
        if not relay_writer.is_closing():
            print("Relay connection is active and ready for peer communication")
        else:
            print("WARNING: Relay connection appears to be closing")
            return False

        # Clean up relay connection
        relay_writer.close()
        await relay_writer.wait_closed()
        print("\nRelay connection closed")

        print("\n" + "=" * 70)
        print("RELAY CONNECTION TEST: SUCCESS")
        return True

    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

    finally:
        await rendezvous.close()
        print("\nRendezvous connection closed")


if __name__ == "__main__":
    result = asyncio.run(test_relay_connection())
    sys.exit(0 if result else 1)
