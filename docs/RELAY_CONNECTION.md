# Relay Connection Implementation

**Date:** 2026-01-15
**Status:** WORKING

---

## Summary

The relay connection protocol is now implemented in the Python RustDesk client. This allows connecting to peers that are behind NAT (Network Address Translation) and cannot be reached directly.

When a PunchHoleResponse includes a `relay_server` field, it indicates that the peer requires relay connection because:
- The peer is behind a symmetric NAT
- The peer is inside a Docker container with an internal IP
- Direct connection via hole punching is not possible

---

## Protocol Flow

The relay connection follows a 4-phase protocol:

### Phase 1: Request Relay via Rendezvous Server

After receiving PunchHoleResponse with a relay_server:

```python
request = RequestRelay()
request.id = peer_id           # Target peer ID
request.uuid = uuid.uuid4()    # Unique connection UUID
request.relay_server = relay_server  # From PunchHoleResponse
request.secure = False         # No encryption for public servers
request.token = ""             # Empty for public servers
request.conn_type = 0          # DEFAULT_CONN

msg = RendezvousMessage()
msg.request_relay.CopyFrom(request)
# Send to rendezvous server
```

This tells the rendezvous server to notify the peer that a relay connection is being established.

### Phase 2: Wait for RelayResponse

The rendezvous server forwards the request to the peer and returns a RelayResponse:

```python
# Loop to skip KeyExchange messages
for attempt in range(3):
    response_data = await recv_message(timeout=10.0)
    response_msg = RendezvousMessage()
    response_msg.ParseFromString(response_data)

    if response_msg.HasField('key_exchange'):
        continue  # Skip KeyExchange

    if response_msg.HasField('relay_response'):
        if response_msg.relay_response.refuse_reason:
            raise ConnectionError(f"Relay refused: {refuse_reason}")
        break  # Got valid response
```

### Phase 3: Connect to Relay Server

Connect directly to the relay server on port 21117:

```python
RELAY_PORT = 21117
relay_reader, relay_writer = await asyncio.open_connection(
    relay_server.split(':')[0],
    RELAY_PORT
)
```

### Phase 4: Send RequestRelay to Relay Server

Send RequestRelay to establish the relay tunnel:

```python
relay_request = RequestRelay()
relay_request.id = peer_id
relay_request.uuid = connection_uuid  # Same UUID from Phase 1
relay_request.licence_key = ""        # For server authentication
relay_request.conn_type = 0           # DEFAULT_CONN

relay_msg = RendezvousMessage()
relay_msg.request_relay.CopyFrom(relay_request)

# Send with RustDesk framing
msg_bytes = relay_msg.SerializeToString()
length_bytes = encode_rustdesk_length(len(msg_bytes))
relay_writer.write(length_bytes + msg_bytes)
await relay_writer.drain()
```

At this point, the relay connection is established and can be used for peer communication.

---

## Port Numbers

| Port | Purpose |
|------|---------|
| 21116 | Rendezvous server (main) |
| 21115 | NAT test port |
| 21117 | Relay server |
| 21118 | WebSocket rendezvous |
| 21119 | WebSocket relay |

---

## Files Modified

### `rustdesk_client/rendezvous_client.py`

Added:
- `RELAY_PORT = 21117` constant
- `uuid` module import
- `request_relay()` method for establishing relay connections

### `rustdesk_client/rustdesk_id_client.py`

Added:
- `_connect_via_relay()` method for relay-based peer connections
- Refactored `_connect()` to keep rendezvous client alive for relay

---

## Test Results

```
Testing relay connection to peer 1900048422
via rendezvous server rs-ny.rustdesk.com:21116
======================================================================

[Step 1] Connecting to rendezvous server...
TCP connection established

[Step 2] Requesting hole punch for peer 1900048422...

PunchHoleResponse received:
  - Peer address: 172.17.0.4:40381
  - Relay server: ovh-fr2.rustdesk.com
  - Use relay: True

[Step 3] Requesting relay connection via ovh-fr2.rustdesk.com...

Relay connection established!
  - Local address: ('192.168.1.161', 40588)
  - Remote address: ('51.75.205.165', 21117)

[Step 4] Verifying relay connection...
Relay connection is active and ready for peer communication

======================================================================
RELAY CONNECTION TEST: SUCCESS
```

---

## RustDesk Source References

- `src/client.rs` - `request_relay()` and `create_relay()` functions
- `src/server.rs` - `create_relay_connection_()` function
- `libs/hbb_common/protos/rendezvous.proto` - `RequestRelay` and `RelayResponse` messages
- `libs/hbb_common/src/config.rs` - `RELAY_PORT` constant

---

## Next Steps

To complete peer-to-peer communication over relay:

1. After relay connection is established, continue with normal peer protocol:
   - KeyExchange (if using encryption)
   - Authentication (Hash/HashResponse)
   - LoginResponse
   - Mouse/Keyboard/Video streaming

2. The relay server simply bridges TCP streams between two peers, so after initial setup, the protocol is identical to direct connection.
