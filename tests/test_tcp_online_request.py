#!/usr/bin/env python3
"""Test TCP-based OnlineRequest to rendezvous server.

This test verifies that OnlineRequest must be sent over TCP to port 21115
(main port - 1), not over UDP to port 21116.
"""

import asyncio
import logging
import sys
import os
import struct

# Setup logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rustdesk_client import rendezvous_pb2

async def send_tcp_length_prefixed(writer: asyncio.StreamWriter, data: bytes) -> None:
    """Send data with 4-byte big-endian length prefix."""
    length = struct.pack('>I', len(data))
    writer.write(length + data)
    await writer.drain()

async def recv_tcp_length_prefixed(reader: asyncio.StreamReader) -> bytes:
    """Receive data with 4-byte big-endian length prefix."""
    length_data = await reader.readexactly(4)
    length = struct.unpack('>I', length_data)[0]
    return await reader.readexactly(length)

async def test_tcp_online_request():
    """Test OnlineRequest over TCP on port 21115."""
    server = "rustdesk-hbbs.cap.yashar.us"
    tcp_port = 21115  # NAT test port (main port - 1)
    peer_id = "1900048422"

    print(f"Testing TCP OnlineRequest to {server}:{tcp_port}")
    print(f"Looking up peer: {peer_id}")
    print("=" * 60)

    try:
        # Connect via TCP
        print(f"\nConnecting to TCP port {tcp_port}...")
        reader, writer = await asyncio.open_connection(server, tcp_port)
        print("✓ TCP connection established")

        # Create OnlineRequest
        print(f"\nCreating OnlineRequest for peer {peer_id}...")
        request = rendezvous_pb2.OnlineRequest()
        request.id = peer_id

        # Wrap in RendezvousMessage
        msg = rendezvous_pb2.RendezvousMessage()
        msg.online_request.CopyFrom(request)

        msg_bytes = msg.SerializeToString()
        print(f"  Message size: {len(msg_bytes)} bytes")
        print(f"  Message hex: {msg_bytes.hex()}")

        # Send request with length prefix
        print(f"\nSending OnlineRequest over TCP...")
        await send_tcp_length_prefixed(writer, msg_bytes)
        print("✓ Sent")

        # Receive response
        print(f"\nWaiting for response (10 second timeout)...")
        try:
            response_data = await asyncio.wait_for(
                recv_tcp_length_prefixed(reader),
                timeout=10.0
            )
            print(f"✓ Received response: {len(response_data)} bytes")
            print(f"  Raw data: {response_data.hex()}")

            # Parse response
            response_msg = rendezvous_pb2.RendezvousMessage()
            response_msg.ParseFromString(response_data)

            print(f"\nParsed RendezvousMessage:")
            print(f"  Message type: {response_msg.WhichOneof('union')}")

            if response_msg.HasField('online_response'):
                states = response_msg.online_response.states
                print(f"  States bytes: {states.hex()}")
                print(f"  States length: {len(states)}")

                # Check if peer is online (bit set in states)
                online = len(states) > 0 and states[0] & 0x01
                print(f"  Peer online: {online}")

                return True
            else:
                print(f"  Unexpected message type: {response_msg.WhichOneof('union')}")
                return False

        except asyncio.TimeoutError:
            print(f"✗ Timeout: No response received")
            return False
        finally:
            writer.close()
            await writer.wait_closed()

    except ConnectionRefusedError:
        print(f"\n✗ Connection refused to {server}:{tcp_port}")
        print("  The server may not be accepting connections on this port")
        return False
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

    print("\n" + "=" * 60)
    print("✓ Test completed successfully")
    return True

async def test_udp_online_request_fails():
    """Verify that OnlineRequest over UDP does NOT work."""
    server = "rustdesk-hbbs.cap.yashar.us"
    udp_port = 21116  # Standard rendezvous UDP port
    peer_id = "1900048422"

    print(f"\nTesting UDP OnlineRequest to {server}:{udp_port} (should fail)")
    print("=" * 60)

    try:
        # Create UDP socket
        loop = asyncio.get_event_loop()

        class UDPProtocol(asyncio.DatagramProtocol):
            def __init__(self):
                self.transport = None
                self.responses = asyncio.Queue()

            def connection_made(self, transport):
                self.transport = transport

            def datagram_received(self, data, addr):
                self.responses.put_nowait(data)

        protocol = UDPProtocol()
        transport, _ = await loop.create_datagram_endpoint(
            lambda: protocol,
            remote_addr=(server, udp_port)
        )

        print("✓ UDP socket created")

        # Create OnlineRequest
        request = rendezvous_pb2.OnlineRequest()
        request.id = peer_id

        msg = rendezvous_pb2.RendezvousMessage()
        msg.online_request.CopyFrom(request)

        # Send via UDP (no length prefix)
        print(f"Sending OnlineRequest over UDP...")
        transport.sendto(msg.SerializeToString())
        print("✓ Sent")

        # Try to receive response
        print(f"Waiting for response (5 second timeout)...")
        try:
            response_data = await asyncio.wait_for(
                protocol.responses.get(),
                timeout=5.0
            )
            print(f"✗ Unexpected: Received response over UDP!")
            print(f"  This should not happen according to RustDesk source code")
            return False
        except asyncio.TimeoutError:
            print(f"✓ Expected: No response received over UDP")
            print(f"  OnlineRequest is only handled over TCP, not UDP")
            return True
        finally:
            transport.close()

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Run all tests."""
    print("=" * 60)
    print("RustDesk OnlineRequest Protocol Test")
    print("=" * 60)

    # Test TCP (should work)
    tcp_result = await test_tcp_online_request()

    print("\n")

    # Test UDP (should fail)
    udp_result = await test_udp_online_request_fails()

    print("\n" + "=" * 60)
    print("Test Summary:")
    print(f"  TCP OnlineRequest (port 21115): {'✓ PASS' if tcp_result else '✗ FAIL'}")
    print(f"  UDP OnlineRequest (port 21116): {'✓ PASS (correctly fails)' if udp_result else '✗ FAIL (unexpected response)'}")
    print("=" * 60)

    return tcp_result and udp_result

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
