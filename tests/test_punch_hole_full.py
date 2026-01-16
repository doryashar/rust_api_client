#!/usr/bin/env python3
"""Test PunchHoleRequest with all fields like real RustDesk client."""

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

async def test_punch_hole_full():
    """Test PunchHoleRequest with all fields populated."""
    server = "rustdesk-hbbs.cap.yashar.us"
    port = 21116
    peer_id = "1900048422"

    print(f"Testing PunchHoleRequest with full fields to {server}:{port}")
    print(f"Looking up peer: {peer_id}")
    print("=" * 60)

    try:
        async with RendezvousClient(server, port) as rendezvous:
            print("✓ Connected to rendezvous server (UDP)")

            # Create PunchHoleRequest with ALL fields like real client
            print(f"\nCreating PunchHoleRequest for peer {peer_id}...")
            request = rendezvous_pb2.PunchHoleRequest()
            request.id = peer_id
            request.nat_type = rendezvous_pb2.ASYMMETRIC  # ASYMMETRIC NAT
            request.licence_key = ""  # Empty for open source
            request.conn_type = rendezvous_pb2.DEFAULT_CONN  # DEFAULT connection type
            request.token = ""  # Usually empty for initial requests
            request.version = "1.2.0"  # RustDesk client version (example)
            # request.udp_port = 0  # Optional: our UDP port
            # request.force_relay = False  # Optional: don't force relay
            # request.upnp_port = 0  # Optional: UPnP port

            print(f"  PunchHoleRequest fields:")
            print(f"    id: '{request.id}'")
            print(f"    nat_type: {request.nat_type} (ASYMMETRIC)")
            print(f"    conn_type: {request.conn_type} (DEFAULT_CONN)")
            print(f"    version: '{request.version}'")
            print(f"    licence_key: '{request.licence_key}'")
            print(f"  Serialized: {request.SerializeToString().hex()}")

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
                    if phr.failure != 0:
                        failure_name = rendezvous_pb2.PunchHoleResponse.Failure.Name(phr.failure)
                        print(f"  ⚠ Failure: {failure_name} ({phr.failure})")
                        return False

                    if phr.other_failure:
                        print(f"  ⚠ Other failure: {phr.other_failure}")
                        return False

                    # Check for socket address
                    if phr.socket_addr:
                        # Parse socket address (IPv4 format)
                        addr_bytes = phr.socket_addr
                        if len(addr_bytes) >= 6:
                            ip = ".".join(str(b) for b in addr_bytes[:4])
                            port = int.from_bytes(addr_bytes[4:6], 'big')
                            print(f"  ✓ Peer address: {ip}:{port}")
                        else:
                            print(f"  Socket address (raw): {addr_bytes.hex()}")

                    if phr.relay_server:
                        print(f"  Relay server: {phr.relay_server}")

                    if phr.pk:
                        print(f"  Public key: {phr.pk.hex()[:32]}... ({len(phr.pk)} bytes)")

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
    asyncio.run(test_punch_hole_full())
