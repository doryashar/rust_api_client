#!/usr/bin/env python3
"""Test full rendezvous flow: Register → PunchHole."""

import asyncio
import logging
import sys
import os
import secrets

# Setup logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rustdesk_client.rendezvous_client import RendezvousClient
from rustdesk_client import rendezvous_pb2

async def test_full_flow():
    """Test complete flow like real RustDesk client."""
    server = "rustdesk-hbbs.cap.yashar.us"
    port = 21116
    peer_id = "1900048422"

    # Generate a random client ID for testing
    client_id = f"test_{secrets.token_hex(4)}"

    print(f"Testing full rendezvous flow with {server}:{port}")
    print(f"Client ID: {client_id}")
    print(f"Target Peer ID: {peer_id}")
    print("=" * 60)

    try:
        async with RendezvousClient(server, port) as rendezvous:
            print("✓ Connected to rendezvous server (UDP)")

            # Step 1: Register ourselves as a peer
            print(f"\n=== Step 1: RegisterPeer ===")
            register_req = rendezvous_pb2.RegisterPeer()
            register_req.id = client_id
            register_req.serial = 0

            msg = rendezvous_pb2.RendezvousMessage()
            msg.register_peer.CopyFrom(register_req)

            print(f"Sending RegisterPeer with ID '{client_id}'...")
            await rendezvous._send_message(msg.SerializeToString())

            try:
                response_data = await rendezvous._recv_message(timeout=5.0)
                response_msg = rendezvous_pb2.RendezvousMessage()
                response_msg.ParseFromString(response_data)

                if response_msg.HasField('register_peer_response'):
                    print(f"✓ Registered! request_pk={response_msg.register_peer_response.request_pk}")
                else:
                    print(f"✗ Unexpected response: {response_msg.WhichOneof('union')}")
            except TimeoutError:
                print(f"✗ No response to RegisterPeer")

            # Step 2: Now try PunchHoleRequest
            print(f"\n=== Step 2: PunchHoleRequest ===")
            punch_req = rendezvous_pb2.PunchHoleRequest()
            punch_req.id = peer_id
            punch_req.nat_type = rendezvous_pb2.ASYMMETRIC
            punch_req.licence_key = ""
            punch_req.conn_type = rendezvous_pb2.DEFAULT_CONN
            punch_req.version = "1.2.7"  # Recent RustDesk version
            punch_req.token = ""

            msg = rendezvous_pb2.RendezvousMessage()
            msg.punch_hole_request.CopyFrom(punch_req)

            print(f"Sending PunchHoleRequest for peer '{peer_id}'...")
            await rendezvous._send_message(msg.SerializeToString())

            try:
                response_data = await rendezvous._recv_message(timeout=10.0)
                response_msg = rendezvous_pb2.RendezvousMessage()
                response_msg.ParseFromString(response_data)

                if response_msg.HasField('punch_hole_response'):
                    phr = response_msg.punch_hole_response
                    print(f"✓ Got PunchHoleResponse!")

                    if phr.failure != 0:
                        failure_name = rendezvous_pb2.PunchHoleResponse.Failure.Name(phr.failure)
                        print(f"  ⚠ Failure: {failure_name} ({phr.failure})")

                        # Decode the possible reasons
                        if phr.failure == 0:  # ID_NOT_EXIST
                            print(f"     → Peer ID '{peer_id}' not registered on this server")
                        elif phr.failure == 2:  # OFFLINE
                            print(f"     → Peer '{peer_id}' is offline")
                        elif phr.failure == 3:  # LICENSE_MISMATCH
                            print(f"     → License key mismatch (peer may require specific key)")
                        elif phr.failure == 4:  # LICENSE_OVERUSE
                            print(f"     → License overuse")

                        return False

                    if phr.other_failure:
                        print(f"  ⚠ Other failure: {phr.other_failure}")
                        return False

                    # Success! Parse the peer address
                    if phr.socket_addr:
                        addr_bytes = phr.socket_addr
                        if len(addr_bytes) >= 6:
                            ip = ".".join(str(b) for b in addr_bytes[:4])
                            port = int.from_bytes(addr_bytes[4:6], 'big')
                            print(f"  ✓ SUCCESS! Peer address: {ip}:{port}")
                        else:
                            print(f"  Socket address (raw): {addr_bytes.hex()}")

                    if phr.relay_server:
                        print(f"  Relay server: {phr.relay_server}")

                    if phr.pk:
                        print(f"  Public key: {phr.pk.hex()[:32]}... ({len(phr.pk)} bytes)")

                    return True

            except TimeoutError:
                print(f"✗ No response to PunchHoleRequest")
                return False

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

    print("\n" + "=" * 60)
    return False

if __name__ == "__main__":
    success = asyncio.run(test_full_flow())
    sys.exit(0 if success else 1)
