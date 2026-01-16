#!/usr/bin/env python3
"""Test PunchHoleRequest to get peer address (this works over UDP)."""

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

async def test_punch_hole():
    """Test PunchHoleRequest to get peer address."""
    server = "rustdesk-hbbs.cap.yashar.us"  # Custom server where peer is registered
    port = 21116
    peer_id = "1900048422"

    print(f"Testing PunchHoleRequest to {server}:{port}")
    print(f"Looking up peer: {peer_id}")
    print("=" * 60)

    try:
        async with RendezvousClient(server, port) as rendezvous:
            print("✓ Connected to rendezvous server (UDP)")

            # Create PunchHoleRequest
            print(f"\nCreating PunchHoleRequest for peer {peer_id}...")
            request = rendezvous_pb2.PunchHoleRequest()
            request.id = peer_id
            request.nat_type = rendezvous_pb2.ASYMMETRIC  # Try ASYMMETRIC NAT type
            request.licence_key = ""  # Empty for open source

            print(f"  PunchHoleRequest.id = '{request.id}'")
            print(f"  PunchHoleRequest.nat_type = {request.nat_type}")
            print(f"  PunchHoleRequest serialized: {request.SerializeToString().hex()}")

            # Wrap in RendezvousMessage
            msg = rendezvous_pb2.RendezvousMessage()
            msg.punch_hole_request.CopyFrom(request)

            print(f"  RendezvousMessage serialized: {msg.SerializeToString().hex()}")
            print(f"  RendezvousMessage size: {len(msg.SerializeToString())} bytes")

            # Send request
            print(f"\nSending PunchHoleRequest...")
            await rendezvous._send_message(msg.SerializeToString())
            print("✓ Sent")

            # Try to receive response
            print(f"\nWaiting for PunchHoleResponse (15 second timeout)...")
            try:
                response_data = await rendezvous._recv_message(timeout=15.0)
                print(f"✓ Received response: {len(response_data)} bytes")
                print(f"  Raw data: {response_data.hex()}")

                # Parse response
                response_msg = rendezvous_pb2.RendezvousMessage()
                response_msg.ParseFromString(response_data)

                print(f"\nParsed RendezvousMessage:")
                print(f"  Message type: {response_msg.WhichOneof('union')}")

                if response_msg.HasField('punch_hole_response'):
                    phr = response_msg.punch_hole_response
                    print(f"\n✓ Got PunchHoleResponse!")

                    # Check for failure first
                    if phr.failure != 0:  # Check value directly instead of HasField
                        failure_name = rendezvous_pb2.PunchHoleResponse.Failure.Name(phr.failure)
                        print(f"  ⚠ Failure: {failure_name} ({phr.failure})")

                    if phr.other_failure:
                        print(f"  ⚠ Other failure: {phr.other_failure}")

                    # Check for socket address
                    if phr.socket_addr:
                        # Parse socket address (IPv4 format)
                        addr_bytes = phr.socket_addr
                        if len(addr_bytes) >= 6:
                            ip = ".".join(str(b) for b in addr_bytes[:4])
                            port = int.from_bytes(addr_bytes[4:6], 'big')
                            print(f"  ✓ Peer address: {ip}:{port}")

                    if phr.relay_server:
                        print(f"  Relay server: {phr.relay_server}")

                    return True
                else:
                    print(f"  Unexpected message type")

            except TimeoutError as e:
                print(f"✗ Timeout: {e}")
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
    asyncio.run(test_punch_hole())
