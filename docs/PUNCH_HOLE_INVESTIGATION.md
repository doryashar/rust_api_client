# RustDesk PunchHoleRequest UDP Investigation

## Problem Statement

Your current implementation sends a `PunchHoleRequest` message over UDP to port 21116:
```
42150a0a3139303030343834323210013205312e302e30
```

This correctly decodes to:
- Field 8 (punch_hole_request): length 21
  - Field 1 (id): "1900048422"
  - Field 2 (nat_type): 1
  - Field 6 (version): "1.0.0"

**However, the server does not respond.**

## Investigation Results

### CRITICAL FINDING #1: Registration Required Before PunchHoleRequest

Based on the RustDesk protocol flow documented in the official repository, **clients MUST register with the rendezvous server BEFORE sending PunchHoleRequest**.

#### Required Protocol Sequence

```
Step 1: Client A → Server: RegisterPeer (with ID)
Step 2: Server → Client A: RegisterPeerResponse (may request public key)
Step 3: Client A → Server: RegisterPk (with UUID + public key) [if requested]
Step 4: Server → Client A: RegisterPkResponse (confirmation)

[Client is now registered and can make punch hole requests]

Step 5: Client A → Server: PunchHoleRequest (targeting Client B)
Step 6: Server → Client A: PunchHoleResponse (with peer info or error)
```

**Why Registration is Required:**

From the RustDesk server connection flow documentation:

> "Before connections can be established, clients must register with the rendezvous server to make themselves discoverable."

The server maintains an in-memory `PeerMap` that stores:
- Peer ID
- IP address and port
- Public key and UUID
- Last registration timestamp (must be within 30 seconds - `REG_TIMEOUT`)

When processing `PunchHoleRequest`, the server:
1. Validates the requesting client is registered
2. Checks the target peer (id field) is registered
3. Validates registration is recent (within `REG_TIMEOUT`)
4. Only then proceeds with hole punching coordination

**Your current implementation skips steps 1-4**, sending `PunchHoleRequest` directly without registration. The server likely ignores or silently drops such requests.

### CRITICAL FINDING #2: Missing Required Fields

According to the complete protobuf definition from the RustDesk repository, `PunchHoleRequest` has these fields:

```protobuf
message PunchHoleRequest {
  string id = 1;               // Target peer ID - YOU HAVE THIS ✓
  NatType nat_type = 2;        // NAT type - YOU HAVE THIS ✓
  string licence_key = 3;      // Server key - YOU ARE MISSING THIS ✗
  ConnType conn_type = 4;      // Connection type - YOU ARE MISSING THIS ✗
  string token = 5;            // Access token - YOU ARE MISSING THIS ✗
  string version = 6;          // Client version - YOU HAVE THIS ✓
  int32 udp_port = 7;          // UDP port number - YOU ARE MISSING THIS ✗
  bool force_relay = 8;        // Force relay flag - YOU ARE MISSING THIS ✗
  int32 upnp_port = 9;         // UPnP port - YOU ARE MISSING THIS ✗
  bytes socket_addr_v6 = 10;   // IPv6 address - YOU ARE MISSING THIS ✗
}
```

**You are only sending 3 out of 10 fields.** While some fields may have default values, the server likely validates required fields.

### CRITICAL FINDING #3: Message Wrapping is Correct

Your implementation correctly wraps `PunchHoleRequest` inside `RendezvousMessage`. From the server code analysis:

**Server UDP Handler** (`handle_udp` in `rendezvous_server.rs`):
```rust
if let Ok(msg_in) = RendezvousMessage::parse_from_bytes(bytes)
```

The server expects:
1. **Raw protobuf bytes** (no additional framing for UDP)
2. **RendezvousMessage wrapper** (field 8 = punch_hole_request)
3. **Direct UDP datagram** transmission

Your code does this correctly:
```python
msg = rendezvous_pb2.RendezvousMessage()
msg.punch_hole_request.CopyFrom(request)
await self._send_message(msg.SerializeToString())
```

And `_send_message` for UDP sends raw bytes:
```python
self._transport.sendto(message, self._server_addr)
```

**This part is correct. ✓**

### CRITICAL FINDING #4: UDP is the Correct Protocol for PunchHoleRequest

Unlike `OnlineRequest` (which requires TCP), `PunchHoleRequest` **is handled over UDP**.

From the server's `handle_udp` function, it explicitly handles:
- RegisterPeer
- RegisterPk
- **PunchHoleRequest** ✓
- PunchHoleSent
- LocalAddr
- ConfigureUpdate
- SoftwareUpdate

**UDP is correct for PunchHoleRequest.** ✓

### How the Official RustDesk Client Does It

From analyzing `rustdesk/src/rendezvous_mediator.rs` and `rustdesk/src/client.rs`:

#### Registration (Continuous Background Process)
```rust
// Client maintains persistent connection and registers every ~30 seconds
let mut msg_out = RendezvousMessage::new();
msg_out.set_register_peer(RegisterPeer {
    id: Config::get_id(),
    serial: 0,
    ..Default::default()
});
socket.send(&msg_out).await;
```

#### Punch Hole Request (When Connecting to Peer)
```rust
let mut msg_out = RendezvousMessage::new();
msg_out.set_punch_hole_request(PunchHoleRequest {
    id: peer_id.to_owned(),
    licence_key: get_license_key(),  // Gets from config
    nat_type: nat_type.into(),
    conn_type: conn_type.into(),
    token: token.to_owned(),
    version: crate::VERSION.to_owned(),
    udp_port: udp_port,
    force_relay: false,
    upnp_port: 0,
    socket_addr_v6: vec![],
    ..Default::default()
});

let data = msg_out.write_to_bytes()?;
socket.send_to(&data, addr).await?;

// RETRY MECHANISM: Send 2 more times with random delays
for _ in 0..2 {
    let delay = (rand() % 20 + 10) as f32 / 1000.0;  // 10-30ms
    sleep(delay).await;
    socket.send_to(&data, addr).await.ok();
}
```

**Key Observations:**
1. Client is already registered before sending PunchHoleRequest
2. All fields are populated (licence_key, conn_type, token, etc.)
3. Message is sent 3 times total with small delays for reliability
4. Uses standard UDP `write_to_bytes()` and `send_to()`

## Root Cause Analysis

Your implementation fails because:

### 1. Missing Registration (PRIMARY ISSUE)
- **Problem:** Sending PunchHoleRequest without prior RegisterPeer/RegisterPk
- **Impact:** Server doesn't know who you are, may ignore request
- **Fix:** Implement registration flow first

### 2. Missing Required Fields (SECONDARY ISSUE)
- **Problem:** Not setting licence_key, conn_type, token, udp_port, force_relay
- **Impact:** Server may reject malformed requests
- **Fix:** Populate all fields with appropriate values

### 3. No Retry Mechanism (MINOR ISSUE)
- **Problem:** UDP is unreliable, single send may be lost
- **Impact:** Packet loss results in no response
- **Fix:** Implement 3x retry pattern like official client

## Solution Implementation

### Step 1: Implement Registration

Your `RendezvousClient` class already has registration methods:
- `_register_with_server()` - Main registration flow
- `_register_peer()` - Sends RegisterPeer message
- `_register_pk()` - Sends RegisterPk message

**Action:** Ensure `auto_register=True` (default) when creating client, or call registration manually.

### Step 2: Set All Required Fields

Update your `punch_hole` method in `/home/yashar/projects/rust_api_client/rustdesk_client/rendezvous_client.py`:

```python
async def punch_hole(self, peer_id: str, nat_type: int = 1) -> PeerAddress:
    # Ensure we're registered first
    if not self._registered:
        await self._register_with_server()

    # Create punch hole request with ALL fields
    request = rendezvous_pb2.PunchHoleRequest()
    request.id = peer_id
    request.nat_type = nat_type
    request.licence_key = self.licence_key  # Server's public key or ""
    request.conn_type = 0  # DEFAULT_CONN
    request.token = ""  # Empty for public servers
    request.version = "1.0.0"
    request.udp_port = 0  # 0 = not using UDP punch
    request.force_relay = False
    request.upnp_port = 0
    # socket_addr_v6 - leave empty for IPv4

    # ... rest of method
```

### Step 3: Implement Retry Logic

Add retry mechanism to `_send_message` for UDP:

```python
async def _send_message(self, message: bytes, retries: int = 3) -> None:
    """Send message with UDP retry logic."""
    if not self.use_tcp and not self.use_websocket:
        # UDP mode: send with retries
        for i in range(retries):
            self._transport.sendto(message, self._server_addr)
            if i < retries - 1:
                # Random delay 10-30ms between retries
                import random
                await asyncio.sleep(random.uniform(0.01, 0.03))
    else:
        # TCP/WebSocket: single send
        # ... existing code
```

### Step 4: Check UDP Socket Configuration

Your UDP setup looks correct, but ensure you're binding to receive from any address:

```python
# Current implementation (CORRECT):
self._transport, _ = await loop.create_datagram_endpoint(
    lambda: self._protocol,
    local_addr=('0.0.0.0', 0)  # ✓ Correct - any address, random port
)
```

## Testing Plan

### Test 1: Verify Registration Works
```bash
python -c "
import asyncio
from rustdesk_client.rendezvous_client import RendezvousClient

async def test():
    client = RendezvousClient('rustdesk-hbbs.cap.yashar.us', auto_register=True)
    await client.connect()
    print(f'Registered: {client._registered}')
    print(f'ID: {client._credentials.id}')
    await client.close()

asyncio.run(test())
"
```

### Test 2: Verify PunchHoleRequest with Registration
```bash
python tests/test_punch_hole.py
# Should see:
# ✓ Registered with server
# ✓ Sent PunchHoleRequest
# ✓ Received PunchHoleResponse
```

### Test 3: Check for License Mismatch
If you get `LICENSE_MISMATCH` error, see `/home/yashar/projects/rust_api_client/docs/LICENSE_MISMATCH_research.md` for solutions.

## Expected Behavior After Fix

### Successful Flow
```
1. Client connects to rustdesk-hbbs.cap.yashar.us:21116 (UDP)
2. Client sends RegisterPeer → Server responds with RegisterPeerResponse
3. Client sends RegisterPk → Server responds with RegisterPkResponse (OK)
4. Client sends PunchHoleRequest for peer "1900048422"
5. Server responds with PunchHoleResponse containing:
   - Peer's socket address (IP + port)
   - OR relay_server if direct connection not possible
   - OR failure code (OFFLINE, ID_NOT_EXIST, LICENSE_MISMATCH, etc.)
```

### Possible Response Types

#### Success - Direct Connection
```protobuf
PunchHoleResponse {
  socket_addr: [10.0.0.50, 0, 12345]  // IP + port
  is_local: true/false
  is_udp: true
}
```

#### Success - Relay Required
```protobuf
PunchHoleResponse {
  socket_addr: [server_ip, port]
  relay_server: "relay.example.com:21117"
  nat_type: SYMMETRIC
}
```

#### Failure - Peer Offline
```protobuf
PunchHoleResponse {
  failure: OFFLINE
}
```

#### Failure - Peer Not Registered
```protobuf
PunchHoleResponse {
  failure: ID_NOT_EXIST
}
```

#### Failure - License Mismatch
```protobuf
PunchHoleResponse {
  failure: LICENSE_MISMATCH
}
```

## Additional Considerations

### UDP Port Binding
Your implementation correctly uses unconnected UDP socket:
- Binds to `0.0.0.0:0` (any address, random port)
- Sends to specific server address
- Can receive from any address

**This is correct according to RustDesk protocol.**

### License Key Configuration
The `licence_key` field should contain:
- **Empty string** `""` if server is running with `-k ""`
- **Server's public key** if server is running with `-k <key>`
- Check with server administrator for correct value

Your server `rustdesk-hbbs.cap.yashar.us` may require a specific license key.

### NAT Type Values
```python
UNKNOWN_NAT = 0
ASYMMETRIC = 1   # You're using this
SYMMETRIC = 2
```

Your choice of `nat_type = 1` (ASYMMETRIC) is reasonable.

### ConnType Values
```python
DEFAULT_CONN = 0      # Normal connection (use this)
FILE_TRANSFER = 1     # File transfer mode
PORT_FORWARD = 2      # Port forwarding
RDP = 3               # Remote desktop protocol
VIEW_CAMERA = 4       # Camera viewing
TERMINAL = 5          # Terminal access
```

Use `conn_type = 0` for normal peer connections.

## Summary

**Why your current implementation doesn't get a response:**

1. ❌ **NOT REGISTERED** - Server doesn't know who you are
2. ❌ **MISSING FIELDS** - licence_key, conn_type, token, udp_port, force_relay not set
3. ❌ **NO RETRIES** - UDP packet may be lost, no retry mechanism
4. ✓ **CORRECT WRAPPING** - RendezvousMessage wrapper is correct
5. ✓ **CORRECT PROTOCOL** - UDP is correct for PunchHoleRequest
6. ✓ **CORRECT SERIALIZATION** - Protobuf encoding is correct

**Fix priority:**
1. **HIGH:** Implement registration before PunchHoleRequest
2. **HIGH:** Set all required fields (especially licence_key)
3. **MEDIUM:** Add UDP retry mechanism (3x with delays)
4. **LOW:** Consider checking server configuration for license key

## References

Based on investigation of official RustDesk repositories:

- [RustDesk Server - rendezvous_server.rs](https://github.com/rustdesk/rustdesk-server/blob/master/src/rendezvous_server.rs)
- [RustDesk Client - rendezvous_mediator.rs](https://github.com/rustdesk/rustdesk/blob/master/src/rendezvous_mediator.rs)
- [RustDesk Client - client.rs](https://github.com/rustdesk/rustdesk/blob/master/src/client.rs)
- [hbb_common - rendezvous.proto](https://github.com/rustdesk/hbb_common/blob/master/protos/rendezvous.proto)
- [Connection Flow Documentation](https://deepwiki.com/rustdesk/rustdesk-server/5-connection-flow)
- [NAT Traversal Documentation](https://deepwiki.com/rustdesk/rustdesk-server/5.1-nat-traversal)

## Next Steps

1. **Update rendezvous_client.py** to populate all PunchHoleRequest fields
2. **Verify registration is enabled** (auto_register=True by default)
3. **Test the updated implementation** with your server
4. **Monitor server logs** to see if requests are being received
5. **Use Wireshark** to capture actual traffic if still having issues
6. **Contact server admin** to verify server configuration and required license key

---

*Investigation Date: 2026-01-13*
*Based on RustDesk protocol analysis from official repositories*
