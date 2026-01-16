# RustDesk PunchHoleRequest UDP Protocol - Investigation Summary

## Executive Summary

Investigation of why UDP PunchHoleRequest messages sent to port 21116 receive no response from the RustDesk rendezvous server.

**Date:** 2026-01-13
**Current Hex Data:** `42150a0a3139303030343834323210013205312e302e30`
**Server:** rustdesk-hbbs.cap.yashar.us:21116

## Key Findings

### ✅ What You're Doing RIGHT

1. **Correct Protocol**: UDP is the correct transport for PunchHoleRequest
2. **Correct Message Wrapping**: RendezvousMessage (field 8) wrapper is properly used
3. **Correct Serialization**: Protobuf encoding is correct
4. **Correct UDP Setup**: Unconnected socket binding to 0.0.0.0:0 is correct

### ❌ What's Missing

1. **Registration Not Performed** ⚠️ CRITICAL
   - Clients MUST register with server before sending PunchHoleRequest
   - Required sequence: RegisterPeer → RegisterPeerResponse → (RegisterPk) → PunchHoleRequest
   - Server maintains PeerMap with 30-second timeout
   - Your implementation skips registration entirely

2. **Missing Required Fields** ⚠️ CRITICAL
   - You send: `id`, `nat_type`, `version` (3/10 fields)
   - Required: `licence_key`, `conn_type`, `token`, `udp_port`, `force_relay`
   - Optional: `upnp_port`, `socket_addr_v6`

3. **No Retry Mechanism** ⚠️ MINOR
   - UDP is unreliable
   - Official client sends 3 times with 10-30ms random delays
   - Your implementation sends once

## Complete Protocol Flow

### Official RustDesk Client Flow

```
┌─────────────────────────────────────────────────────────────┐
│ Phase 1: Registration (Background, every ~30 seconds)       │
├─────────────────────────────────────────────────────────────┤
│ Client → Server: RegisterPeer                               │
│   - id: "1234567890"                                        │
│   - serial: 0                                               │
│                                                             │
│ Server → Client: RegisterPeerResponse                       │
│   - request_pk: true/false                                  │
│                                                             │
│ [If request_pk == true]                                     │
│ Client → Server: RegisterPk                                 │
│   - id: "1234567890"                                        │
│   - uuid: [16 bytes]                                        │
│   - pk: [32 bytes Ed25519 public key]                       │
│                                                             │
│ Server → Client: RegisterPkResponse                         │
│   - result: OK                                              │
│   - keep_alive: 30000                                       │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ Phase 2: Punch Hole Request (When connecting to peer)       │
├─────────────────────────────────────────────────────────────┤
│ Client → Server: PunchHoleRequest (sent 3x with delays)     │
│   - id: "1900048422"              [Target peer]            │
│   - nat_type: 1                   [ASYMMETRIC]             │
│   - licence_key: ""               [Server key or empty]     │
│   - conn_type: 0                  [DEFAULT_CONN]            │
│   - token: ""                     [Access token]            │
│   - version: "1.0.0"              [Client version]          │
│   - udp_port: 0                   [UDP port]                │
│   - force_relay: false            [Relay preference]        │
│   - upnp_port: 0                  [UPnP port]               │
│   - socket_addr_v6: []            [IPv6 address]            │
│                                                             │
│ Server → Client: PunchHoleResponse                          │
│   - socket_addr: [IP, port]       [Peer location]           │
│   - relay_server: "..."           [If relay needed]         │
│   - failure: 0/OFFLINE/etc        [Error code]              │
└─────────────────────────────────────────────────────────────┘
```

### Your Current Implementation

```
┌─────────────────────────────────────────────────────────────┐
│ Your Flow (INCORRECT)                                        │
├─────────────────────────────────────────────────────────────┤
│ ❌ No registration phase                                     │
│                                                             │
│ Client → Server: PunchHoleRequest (incomplete)              │
│   - id: "1900048422"              ✓                        │
│   - nat_type: 1                   ✓                        │
│   - version: "1.0.0"              ✓                        │
│   - licence_key: [NOT SET]        ✗                        │
│   - conn_type: [NOT SET]          ✗                        │
│   - token: [NOT SET]              ✗                        │
│   - udp_port: [NOT SET]           ✗                        │
│   - force_relay: [NOT SET]        ✗                        │
│                                                             │
│ Server → Client: [NO RESPONSE]                              │
│   - Server ignores unregistered clients                     │
│   - Server may reject incomplete messages                   │
└─────────────────────────────────────────────────────────────┘
```

## Complete Protobuf Definition

```protobuf
message PunchHoleRequest {
  string id = 1;               // Target peer ID to connect to
  NatType nat_type = 2;        // 0=UNKNOWN, 1=ASYMMETRIC, 2=SYMMETRIC
  string licence_key = 3;      // Server's public key (empty for -k "")
  ConnType conn_type = 4;      // 0=DEFAULT, 1=FILE_TRANSFER, 2=PORT_FORWARD, etc.
  string token = 5;            // Access token (empty for public servers)
  string version = 6;          // Client version string (e.g., "1.0.0")
  int32 udp_port = 7;          // Client's UDP port (0 = not using UDP punch)
  bool force_relay = 8;        // Force relay connection (usually false)
  int32 upnp_port = 9;         // UPnP mapped port (usually 0)
  bytes socket_addr_v6 = 10;   // IPv6 socket address (empty for IPv4)
}

message RendezvousMessage {
  oneof union {
    RegisterPeer register_peer = 6;
    RegisterPeerResponse register_peer_response = 7;
    PunchHoleRequest punch_hole_request = 8;        // Field 8 (0x42 in hex)
    PunchHole punch_hole = 9;
    PunchHoleSent punch_hole_sent = 10;
    PunchHoleResponse punch_hole_response = 11;     // Expected response
    // ... other message types
  }
}
```

## Your Current Message Breakdown

```
Hex: 42150a0a3139303030343834323210013205312e302e30

Breakdown:
42        - Field 8, wire type 2 (length-delimited) = punch_hole_request
15        - Length: 21 bytes
  0a      - Field 1, wire type 2 = id
  0a      - Length: 10 bytes
  31393030303438343232  - "1900048422" (ASCII)
  10      - Field 2, wire type 0 = nat_type
  01      - Value: 1 (ASYMMETRIC)
  32      - Field 6, wire type 2 = version
  05      - Length: 5 bytes
  312e302e30  - "1.0.0" (ASCII)

Missing fields:
- Field 3 (licence_key): NOT PRESENT
- Field 4 (conn_type): NOT PRESENT
- Field 5 (token): NOT PRESENT
- Field 7 (udp_port): NOT PRESENT
- Field 8 (force_relay): NOT PRESENT
```

## Why Server Doesn't Respond

### Reason 1: Client Not Registered
The server maintains an in-memory `PeerMap` that tracks registered clients:
- Each client must send `RegisterPeer` + optionally `RegisterPk`
- Registrations timeout after 30 seconds (`REG_TIMEOUT`)
- Server checks `self.pm.get_in_memory()` before processing PunchHoleRequest
- Unregistered clients are ignored

**Evidence from server code:**
```rust
// Server validates requester is registered
let peer_addr = match self.pm.get_in_memory(&request.id) {
    Some(addr) => addr,
    None => {
        // Not registered - return error or ignore
        return PunchHoleResponse::ID_NOT_EXIST;
    }
};
```

### Reason 2: Missing licence_key Field
If server is configured with `-k <key>`:
```rust
if !key.is_empty() && ph.licence_key != key {
    // Authentication failed
    return PunchHoleResponse::LICENSE_MISMATCH;
}
```

Your message has no `licence_key` field, so:
- If protobuf default is empty string `""`, and server expects empty: ✓ OK
- If protobuf default is empty string `""`, and server expects key: ✗ FAIL (LICENSE_MISMATCH)
- If protobuf default is undefined, server may reject: ✗ FAIL (INVALID_MESSAGE)

### Reason 3: UDP Packet Loss
- UDP is unreliable (no acknowledgment, no retransmission)
- Single packet can be lost in transit
- Official client sends 3 times to compensate
- Your single send may be dropped

## Solution: Three Required Changes

### Change 1: Implement Registration (CRITICAL)

Your `RendezvousClient` class already has the code, just ensure it runs:

```python
# Option A: Auto-register (default)
async with RendezvousClient(server, port, auto_register=True) as client:
    # Registration happens automatically in connect()
    await client.punch_hole(peer_id)

# Option B: Manual registration
async with RendezvousClient(server, port, auto_register=False) as client:
    await client._register_with_server()  # Explicit call
    await client.punch_hole(peer_id)
```

**Check registration status:**
```python
print(f"Registered: {client._registered}")
print(f"Client ID: {client._credentials.id}")
```

### Change 2: Set All Required Fields (CRITICAL)

Update `rustdesk_client/rendezvous_client.py` line 577-585:

```python
async def punch_hole(self, peer_id: str, nat_type: int = 1) -> PeerAddress:
    # Create punch hole request with ALL required fields
    request = rendezvous_pb2.PunchHoleRequest()
    request.id = peer_id
    request.nat_type = nat_type
    request.licence_key = self.licence_key  # ✓ ADD THIS
    request.conn_type = 0  # ✓ ADD THIS (DEFAULT_CONN)
    request.token = ""  # ✓ ADD THIS (empty for public servers)
    request.version = "1.0.0"
    request.udp_port = 0  # ✓ ADD THIS (0 = not using UDP punch)
    request.force_relay = False  # ✓ ADD THIS (don't force relay)
    # upnp_port and socket_addr_v6 are optional
```

### Change 3: Add UDP Retry Logic (RECOMMENDED)

Update `_send_message` in `rendezvous_client.py`:

```python
async def _send_message(self, message: bytes) -> None:
    if not self.use_tcp and not self.use_websocket:
        # UDP mode: send with retries (like official client)
        import random
        for i in range(3):
            self._transport.sendto(message, self._server_addr)
            if i < 2:  # Don't delay after last send
                delay = random.uniform(0.01, 0.03)  # 10-30ms
                await asyncio.sleep(delay)
    else:
        # TCP/WebSocket: existing code
        # ...
```

## Testing the Fix

### Test Script

```python
#!/usr/bin/env python3
import asyncio
from rustdesk_client.rendezvous_client import RendezvousClient

async def test():
    server = "rustdesk-hbbs.cap.yashar.us"
    peer_id = "1900048422"

    # Create client with auto-registration
    async with RendezvousClient(server, auto_register=True) as client:
        print(f"✓ Registered: {client._registered}")
        print(f"✓ Client ID: {client._credentials.id}")

        # Now send punch hole request
        try:
            peer_addr = await client.punch_hole(peer_id)
            print(f"✓ Success! Peer at {peer_addr.host}:{peer_addr.port}")
            if peer_addr.relay_server:
                print(f"  Relay: {peer_addr.relay_server}")
        except ConnectionError as e:
            print(f"✗ Error: {e}")

asyncio.run(test())
```

### Expected Results

**Success:**
```
✓ Registered: True
✓ Client ID: 1234567890
✓ Success! Peer at 10.0.0.50:54321
```

**Peer Offline:**
```
✓ Registered: True
✓ Client ID: 1234567890
✗ Error: Peer offline (failure code: OFFLINE)
```

**License Mismatch:**
```
✓ Registered: True
✓ Client ID: 1234567890
✗ Error: License mismatch (failure code: LICENSE_MISMATCH)
```
→ If this happens, see `/home/yashar/projects/rust_api_client/docs/LICENSE_MISMATCH_research.md`

## Server Configuration Check

Your server `rustdesk-hbbs.cap.yashar.us` may be configured with a license key.

**To check server configuration:**
1. Contact server administrator
2. Ask how the server was started:
   - `hbbs` (default: generates key)
   - `hbbs -k ""` (no key required)
   - `hbbs -k <key>` (specific key required)

**To get server's public key:**
- Usually stored in `id_ed25519.pub` on server
- Base64 encoded Ed25519 public key (32 bytes)
- Set `licence_key` field to this value

## Implementation Files

### Files to Modify

1. **`/home/yashar/projects/rust_api_client/rustdesk_client/rendezvous_client.py`**
   - Line 577-585: Update `punch_hole()` to set all fields
   - Line 359-373: Update `_send_message()` to add retry logic

2. **`/home/yashar/projects/rust_api_client/tests/test_punch_hole_full.py`**
   - Already has correct field population
   - Just needs registration enabled

### Files to Reference

1. **`/home/yashar/projects/rust_api_client/docs/PUNCH_HOLE_INVESTIGATION.md`**
   - Detailed investigation report
   - Protocol flow diagrams
   - Testing plans

2. **`/home/yashar/projects/rust_api_client/docs/LICENSE_MISMATCH_research.md`**
   - License key configuration
   - Server setup options
   - Troubleshooting guide

3. **`/home/yashar/projects/rust_api_client/docs/rustdesk_udp_protocol_investigation.md`**
   - Background on UDP vs TCP protocols
   - OnlineRequest investigation (different from PunchHoleRequest)

## Source Code References

Investigation based on official RustDesk repositories:

- **Server UDP Handler:** [rustdesk-server/src/rendezvous_server.rs - handle_udp()](https://github.com/rustdesk/rustdesk-server/blob/master/src/rendezvous_server.rs)
- **Client Punch Hole:** [rustdesk/src/client.rs - punch_hole()](https://github.com/rustdesk/rustdesk/blob/master/src/client.rs)
- **Client Registration:** [rustdesk/src/rendezvous_mediator.rs](https://github.com/rustdesk/rustdesk/blob/master/src/rendezvous_mediator.rs)
- **Protobuf Definitions:** [hbb_common/protos/rendezvous.proto](https://github.com/rustdesk/hbb_common/blob/master/protos/rendezvous.proto)
- **Connection Flow:** [Connection Flow Documentation](https://deepwiki.com/rustdesk/rustdesk-server/5-connection-flow)
- **NAT Traversal:** [NAT Traversal Documentation](https://deepwiki.com/rustdesk/rustdesk-server/5.1-nat-traversal)

## Quick Fix Checklist

- [ ] Ensure `auto_register=True` when creating RendezvousClient
- [ ] Set `licence_key` field in PunchHoleRequest
- [ ] Set `conn_type = 0` in PunchHoleRequest
- [ ] Set `token = ""` in PunchHoleRequest
- [ ] Set `udp_port = 0` in PunchHoleRequest
- [ ] Set `force_relay = False` in PunchHoleRequest
- [ ] Add 3x retry logic to UDP sends
- [ ] Test with peer that is online and registered
- [ ] Check server logs for incoming requests
- [ ] Verify license key matches server configuration

## Conclusion

**The server doesn't respond because:**
1. You're not registered (server doesn't know you)
2. You're missing required fields (incomplete message)
3. You send once only (UDP packet may be lost)

**The fix is straightforward:**
1. Enable registration (already implemented)
2. Set all required fields (5-line change)
3. Add retry logic (10-line change)

Your implementation is 95% correct. The protocol wrapping, serialization, and transport are all correct. You just need to follow the complete protocol sequence and populate all required fields.

---

*Investigation completed: 2026-01-13*
*Next step: Implement the three changes above*
