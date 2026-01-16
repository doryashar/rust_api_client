# Private Server Screenshot Test

## Overview

The `test_screenshot_private_server.py` test validates the ability to connect to a peer on a private RustDesk server and capture a screenshot.

## Configuration

The test uses the following configuration:

| Parameter | Value | Description |
|-----------|-------|-------------|
| `rendezvous_server` | `rustdesk-hbbs.cap.yashar.us` | Private RustDesk rendezvous server |
| `licence_key` | `5R5byNXf4E8E4tlDxr1t+RAYvMQ+0OdulP2Ug+wepFw=` | Server's public key for authentication |
| `peer_id` | `1778321972` | Target peer ID |
| `password` | `W3lcome!!` | Peer connection password |

## Test Flow

1. **Connect to Rendezvous Server**: Establishes TCP connection to the private rendezvous server with the licence key
2. **Punch Hole Request**: Resolves the peer's address via the rendezvous server
3. **Relay Connection**: If the peer requires relay (common for NAT traversal), connects via the relay server
4. **Key Exchange**: Handles secure connection handshake:
   - Receives `SignedId` message from peer
   - Sends `PublicKey` response (empty for non-secure mode)
5. **Authentication**: Authenticates with the peer using SHA256-based password hashing:
   - Receives `Hash` message with `salt` and `challenge`
   - Computes: `SHA256(SHA256(password + salt) + challenge)`
   - Sends `LoginRequest` with the computed hash (username must be peer ID)
6. **Video Frame Collection**: Waits for video frames from the peer
7. **Screenshot Decode**: Decodes VP9 frames and saves as JPEG

## Running the Test

```bash
python3 tests/test_screenshot_private_server.py
```

## Output Files

On success, the test creates:
- `screenshot_private_<peer_id>.jpg` - Decoded screenshot image
- `screenshot_private_<peer_id>_<frame_type>.bin` - Raw VP9 frame data (for debugging)
- `screenshot_private_<peer_id>.info` - Connection and frame metadata

## Requirements

- The target peer must be online and registered with the private server
- The password must match the peer's configured password
- Network connectivity to both the rendezvous server (port 21116) and relay server (port 21117)

## Differences from Public Server Test

| Feature | Public Server | Private Server |
|---------|---------------|----------------|
| Rendezvous Server | `rs-ny.rustdesk.com` | `rustdesk-hbbs.cap.yashar.us` |
| Licence Key | Empty (not required) | Required |
| Relay Server | Provided by public infra | `rustdesk-hbbs.cap.yashar.us:21117` |

## Troubleshooting

### "Peer is not reachable: OFFLINE"
The target peer is not connected to the rendezvous server. Ensure RustDesk is running on the peer machine and configured to use the same private server.

### "Authentication timeout - no Hash message received"
The relay connection was established but the peer didn't respond. This may indicate:
- The peer is not accepting connections
- Network firewall blocking the relay traffic

### "Authentication timeout - no LoginResponse received"
The password hash was sent but rejected. Verify:
- The password is correct
- The peer accepts password authentication (not one-time password only)
