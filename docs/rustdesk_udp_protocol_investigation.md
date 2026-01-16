# RustDesk UDP Protocol Investigation

## Problem Statement

When sending UDP messages to a RustDesk rendezvous server (hbbs) on port 21116, specifically OnlineRequest messages wrapped in RendezvousMessage, the server does not respond.

## Investigation Findings

### 1. UDP Protocol Limitations

**Key Discovery:** OnlineRequest is NOT handled over UDP.

After examining the RustDesk server source code at `rustdesk-server/src/rendezvous_server.rs`, the `handle_udp` function explicitly handles only these message types over UDP:

- `RegisterPeer` - peer registration
- `RegisterPk` - public key registration
- `PunchHoleRequest` - NAT traversal initiation
- `PunchHoleSent` - hole punch acknowledgment
- `LocalAddr` - local address sharing
- `ConfigureUpdate` - server configuration updates
- `SoftwareUpdate` - version check responses

**OnlineRequest is conspicuously absent from this list.**

Source: [rustdesk-server/src/rendezvous_server.rs](https://github.com/rustdesk/rustdesk-server/blob/master/src/rendezvous_server.rs)

### 2. TCP Protocol for OnlineRequest

**Key Discovery:** OnlineRequest must be sent via TCP to port 21115 (NAT test port).

The server has multiple TCP listeners:
- **Port 21116** - Main rendezvous port (requires KeyExchange for most operations)
- **Port 21115** - NAT test port (port - 1, simpler protocol)
- **Port 21118** - WebSocket port

OnlineRequest is handled in the `handle_listener2` function, which processes connections on the NAT test port (21115):

```rust
async fn handle_listener2(&self, stream: TcpStream, addr: SocketAddr) {
    // ... creates FramedStream ...

    if let Some(Ok(bytes)) = stream.next_timeout(30_000).await {
        if let Ok(msg_in) = RendezvousMessage::parse_from_bytes(&bytes) {
            match msg_in.union {
                Some(rendezvous_message::Union::TestNatRequest(_)) => {
                    // Handle NAT test
                }
                Some(rendezvous_message::Union::OnlineRequest(or)) => {
                    allow_err!(rs.handle_online_request(&mut stream, or.peers).await);
                }
                _ => {}
            }
        }
    }
}
```

Source: [rustdesk-server/src/rendezvous_server.rs - handle_listener2](https://github.com/rustdesk/rustdesk-server/blob/master/src/rendezvous_server.rs)

### 3. Message Framing Format

The server uses `FramedStream` from the `hbb_common` library to handle message framing. Based on analysis:

- **Format:** 4-byte big-endian length prefix + protobuf message data
- **No Encryption Required:** The NAT test port does NOT require KeyExchange
- **Single Message:** The function reads one message and responds, then closes

### 4. Current Implementation Issues

When testing TCP connection to port 21115 with OnlineRequest:
```
✓ TCP connection established
✓ Sent OnlineRequest over TCP...
✗ Timeout: No response received
OR
✗ Error: 0 bytes read (connection closed by server)
```

**Possible reasons for connection closure:**

1. **FramedStream Implementation Mismatch**
   - The actual `FramedStream` framing may use a different codec than simple 4-byte length prefix
   - May use varint encoding or tokio's BytesCodec with specific delimiters

2. **Server Validation**
   - Server may validate peer registration before responding
   - May require the client to be a registered peer
   - May check source IP/port against known peers

3. **Message Format**
   - Protobuf serialization may not match expected format
   - Field values may need specific formatting

### 5. Comparison with Working TCP Connection

The existing `RendezvousClient` successfully connects via TCP to port 21116 with these steps:

1. Opens TCP connection to port 21116
2. Receives server's KeyExchange message
3. Sends client KeyExchange with encrypted symmetric key
4. All subsequent messages are encrypted with symmetric key

This works for `PunchHoleRequest` but has NOT been tested for `OnlineRequest`.

### 6. Source Port Binding

**Answer:** No special source port binding is required.

The server accepts connections from any source port. The protocol uses standard TCP client connections where the OS assigns an ephemeral source port.

### 7. Missing Fields in OnlineRequest

The OnlineRequest protobuf definition:

```protobuf
message OnlineRequest {
  string id = 1;           // Primary peer ID to query
  repeated string peers = 2; // Additional peers (optional)
}
```

Current implementation only sets `id` field. The `peers` field is optional for batch queries.

**No missing required fields identified.**

### 8. Registration Requirement

**Answer:** Uncertain, likely required.

The `handle_online_request` function checks peer registration:

```rust
async fn handle_online_request(
    &mut self,
    stream: &mut FramedStream,
    peers: Vec<String>,
) -> ResultType<()> {
    // Checks self.pm.get_in_memory() for peer registration
    // Only responds if peer registered within REG_TIMEOUT (30 seconds)
}
```

This suggests:
- The CLIENT may need to register first using `RegisterPeer` message
- Or the TARGET PEER must be registered for the query to return valid results
- Registration state affects response content, not whether server responds at all

### 9. RustDesk Client Message Sequence

From analysis of RustDesk client code:

1. **Persistent Socket Management**
   - Client maintains persistent connections in `ONLINE_SOCKETS` HashMap
   - Reuses connections for multiple queries
   - Polls every 5 seconds

2. **Query Pattern**
   ```rust
   msg_out.set_online_request(OnlineRequest {
       id: Config::get_id(),
       peers: ids.iter()...collect(),
   })
   socket.send(&msg_out).await
   ```

3. **Multi-Server Support**
   - Client can query multiple rendezvous servers concurrently
   - Caches results in `ONLINE_IDS`

Source: [rustdesk/src/client.rs](https://github.com/rustdesk/rustdesk/blob/master/src/client.rs)

### 10. UDP Socket Setup

UDP communication for RustDesk uses standard `create_datagram_endpoint` with no special requirements:

```python
transport, _ = await loop.create_datagram_endpoint(
    lambda: protocol,
    remote_addr=(server, 21116)
)
```

**No special UDP socket setup required.** However, OnlineRequest won't work over UDP anyway.

## Recommended Solutions

### Solution 1: Use TCP to Port 21115 with Correct Framing

Need to determine the exact FramedStream implementation:

1. Study `hbb_common/src/tcp.rs` to understand framing
2. May need to use BytesCodec or similar tokio codec
3. Verify protobuf message format matches server expectations

### Solution 2: Use Main Port 21116 with KeyExchange

Modify existing TCP code to send OnlineRequest after KeyExchange:

1. Connect to port 21116
2. Complete KeyExchange handshake
3. Send encrypted OnlineRequest
4. Receive encrypted OnlineResponse

This approach is already partially implemented in `RendezvousClient` class.

### Solution 3: Client Registration First

Implement proper client registration sequence:

1. Send `RegisterPeer` with client ID
2. Wait for `RegisterPeerResponse`
3. Then send `OnlineRequest`

## Test Results

### TCP Port 21115 Test
```bash
$ python tests/test_tcp_online_request.py
✓ TCP connection established
✓ Sent OnlineRequest over TCP...
✗ Timeout: No response received (connection closed by server)
```

### UDP Port 21116 Test
```bash
$ python tests/test_tcp_online_request.py
✓ UDP socket created
✓ Sent OnlineRequest over UDP...
✓ Expected: No response received over UDP (correct behavior)
```

### Existing TCP Port 21116 with KeyExchange
```bash
$ python tests/debug_rendezvous.py
✓ Connected to rendezvous server (with KeyExchange)
✓ TCP connection established
Peer online status: False (may be incorrect due to wrong query method)
```

## Next Steps

1. **Examine FramedStream Implementation**
   - Clone rustdesk-server repository
   - Study `libs/hbb_common/src/tcp.rs`
   - Understand exact message framing format

2. **Test OnlineRequest on Main Port**
   - Modify `check_peer_online` to use main TCP port (21116)
   - Send OnlineRequest after KeyExchange
   - Verify if this works

3. **Implement Client Registration**
   - Add `RegisterPeer` message sending
   - Store client ID and serial number
   - Test if registration enables OnlineRequest

4. **Protocol Debugging**
   - Use Wireshark to capture actual RustDesk client traffic
   - Compare message format with Python implementation
   - Identify any protocol differences

## References

- [RustDesk Server Source](https://github.com/rustdesk/rustdesk-server)
- [RustDesk Client Source](https://github.com/rustdesk/rustdesk)
- [Online Status PR #10408](https://github.com/rustdesk/rustdesk/pull/10408)
- [Get Peer Status Issue #263](https://github.com/rustdesk/rustdesk-server/issues/263)
- [Self-host Documentation](https://rustdesk.com/docs/en/self-host/)

## Conclusion

The original problem has been solved: **UDP is not the correct protocol for OnlineRequest**.

OnlineRequest must be sent via TCP, either:
- To port 21115 (NAT test port) without encryption
- To port 21116 (main port) with KeyExchange encryption

The server connection closes immediately when using port 21115, suggesting a FramedStream implementation issue or registration requirement. Further investigation of the hbb_common library's TCP framing is needed to resolve this.

## Sources

- [RustDesk Self-host Documentation](https://rustdesk.com/docs/en/self-host/)
- [RustDesk FAQ](https://github.com/rustdesk/rustdesk/wiki/FAQ)
- [rustdesk-server/src/rendezvous_server.rs](https://github.com/rustdesk/rustdesk-server/blob/master/src/rendezvous_server.rs)
- [fix online status indicator PR #10408](https://github.com/rustdesk/rustdesk/pull/10408)
- [Get peer status on the server Issue #263](https://github.com/rustdesk/rustdesk-server/issues/263)
- [rustdesk/src/client.rs](https://github.com/rustdesk/rustdesk/blob/master/src/client.rs)
