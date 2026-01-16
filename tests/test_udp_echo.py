#!/usr/bin/env python3
"""Simple test to verify UDP connectivity to RustDesk server."""

import socket
import time

server = "rs-ny.rustdesk.com"
port = 21116

print(f"Testing basic UDP connectivity to {server}:{port}")
print("=" * 60)

# Create UDP socket
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.settimeout(5.0)

# Simple test message (RegisterPeer is simplest)
# This is a minimal RegisterPeer message
test_message = bytes.fromhex("32040a023132")  # RegisterPeer with id="12"

print(f"Sending test message: {test_message.hex()} ({len(test_message)} bytes)")

try:
    # Send message
    sock.sendto(test_message, (server, port))
    print("✓ Sent")

    # Try to receive
    print("Waiting for response...")
    data, addr = sock.recvfrom(4096)
    print(f"✓ Received {len(data)} bytes from {addr}")
    print(f"  Data: {data.hex()}")

except socket.timeout:
    print("✗ Timeout - no response received")
except Exception as e:
    print(f"✗ Error: {e}")
finally:
    sock.close()

print("=" * 60)
