#!/usr/bin/env python3
"""Detailed debug script to test rendezvous server connection."""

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

async def test_rendezvous_detailed():
    """Test rendezvous server with detailed logging."""
    server = "rs-ny.rustdesk.com"  # Default public RustDesk server
    port = 21116
    peer_id = "1900048422"

    print(f"Testing connection to {server}:{port}")
    print(f"Looking up peer: {peer_id}")
    print("=" * 60)

    try:
        async with RendezvousClient(server, port) as rendezvous:
            print("✓ Connected to rendezvous server (UDP)")

            # Create OnlineRequest manually
            print(f"\nCreating OnlineRequest for peer {peer_id}...")
            request = rendezvous_pb2.OnlineRequest()
            request.id = peer_id

            print(f"  OnlineRequest.id = '{request.id}'")
            print(f"  OnlineRequest serialized: {request.SerializeToString().hex()}")

            # Wrap in RendezvousMessage
            msg = rendezvous_pb2.RendezvousMessage()
            msg.online_request.CopyFrom(request)

            print(f"  RendezvousMessage serialized: {msg.SerializeToString().hex()}")
            print(f"  RendezvousMessage size: {len(msg.SerializeToString())} bytes")

            # Send request
            print(f"\nSending OnlineRequest...")
            await rendezvous._send_message(msg.SerializeToString())
            print("✓ Sent")

            # Try to receive response with longer timeout
            print(f"\nWaiting for response (15 second timeout)...")
            try:
                response_data = await rendezvous._recv_message(timeout=15.0)
                print(f"✓ Received response: {len(response_data)} bytes")
                print(f"  Raw data: {response_data.hex()}")

                # Parse response
                response_msg = rendezvous_pb2.RendezvousMessage()
                response_msg.ParseFromString(response_data)

                print(f"\nParsed RendezvousMessage:")
                print(f"  Has online_response: {response_msg.HasField('online_response')}")

                if response_msg.HasField('online_response'):
                    print(f"  States: {response_msg.online_response.states.hex()}")
                    online = len(response_msg.online_response.states) > 0
                    print(f"  Peer online: {online}")
                else:
                    print(f"  Message type: {response_msg.WhichOneof('union')}")

            except TimeoutError as e:
                print(f"✗ Timeout: {e}")
                print("\nPossible issues:")
                print("1. Server doesn't recognize the peer ID")
                print("2. Message format is incorrect")
                print("3. Server requires additional fields")
                print("4. Firewall blocking UDP responses")
                return False

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

    print("\n" + "=" * 60)
    print("✓ Test completed")
    return True

if __name__ == "__main__":
    asyncio.run(test_rendezvous_detailed())
