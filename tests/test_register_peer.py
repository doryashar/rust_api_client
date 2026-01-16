#!/usr/bin/env python3
"""Test RegisterPeer to verify basic UDP is working."""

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
from rustdesk_client import rendezvous_pb2

async def test_register_peer():
    """Test RegisterPeer (simplest message that should get a response)."""
    server = "rs-ny.rustdesk.com"
    port = 21116

    print(f"Testing RegisterPeer to {server}:{port}")
    print("=" * 60)

    try:
        async with RendezvousClient(server, port) as rendezvous:
            print("✓ Connected to rendezvous server (UDP)")

            # Create RegisterPeer with a test ID
            print(f"\nCreating RegisterPeer...")
            request = rendezvous_pb2.RegisterPeer()
            request.id = "test123"
            request.serial = 0

            print(f"  RegisterPeer.id = '{request.id}'")
            print(f"  RegisterPeer serialized: {request.SerializeToString().hex()}")

            # Wrap in RendezvousMessage
            msg = rendezvous_pb2.RendezvousMessage()
            msg.register_peer.CopyFrom(request)

            print(f"  RendezvousMessage serialized: {msg.SerializeToString().hex()}")
            print(f"  RendezvousMessage size: {len(msg.SerializeToString())} bytes")

            # Send request
            print(f"\nSending RegisterPeer...")
            await rendezvous._send_message(msg.SerializeToString())
            print("✓ Sent")

            # Try to receive response
            print(f"\nWaiting for RegisterPeerResponse (10 second timeout)...")
            try:
                response_data = await rendezvous._recv_message(timeout=10.0)
                print(f"✓ Received response: {len(response_data)} bytes")
                print(f"  Raw data: {response_data.hex()}")

                # Parse response
                response_msg = rendezvous_pb2.RendezvousMessage()
                response_msg.ParseFromString(response_data)

                print(f"\nParsed RendezvousMessage:")
                print(f"  Message type: {response_msg.WhichOneof('union')}")

                if response_msg.HasField('register_peer_response'):
                    rpr = response_msg.register_peer_response
                    print(f"  ✓ Got RegisterPeerResponse!")
                    print(f"    request_pk: {rpr.request_pk}")
                    return True

            except TimeoutError as e:
                print(f"✗ Timeout: {e}")
                return False

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

    print("\n" + "=" * 60)
    return True

if __name__ == "__main__":
    asyncio.run(test_register_peer())
