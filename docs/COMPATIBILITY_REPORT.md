# RustDesk API Client Compatibility Report

**Date:** 2026-03-09  
**Client Version:** 0.2.0  
**RustDesk Reference:** Master branch (latest)

## Executive Summary

The rust_api_client provides basic remote desktop functionality but has significant gaps compared to RustDesk's full protocol. Critical issues include missing 2FA support, incomplete protobuf definitions, and several missing features.

---

## Critical Bugs Fixed

| Bug | Location | Fix |
|-----|----------|-----|
| Missing `field` import | `server_api.py:10` | Added `from dataclasses import dataclass, field` |
| Type annotation errors | `server_api.py:379,449,631` | Added `Optional[]` and `dict[str, Any]` types |

---

## Missing Features by Category

### Authentication & Security

| Feature | Status | Priority | Notes |
|---------|--------|----------|-------|
| Password authentication | Implemented | - | Double SHA256 hash |
| Key exchange (encrypted connections) | Implemented | - | NaCl encryption |
| 2FA - TOTP | **Missing** | HIGH | `Auth2FA` message not handled |
| 2FA - Telegram | **Missing** | HIGH | Server-side feature |
| OIDC/OAuth | **Missing** | HIGH | `/api/oidc/auth` endpoints |
| Trusted devices | **Missing** | MEDIUM | `hwid` field in LoginRequest |
| Login options detection | **Missing** | LOW | `/api/login-options` |

### Remote Control Features

| Feature | Status | Priority | Notes |
|---------|--------|----------|-------|
| Mouse control | Implemented | - | Full support |
| Keyboard control | Implemented | - | Full support with modes |
| Screen capture | Partial | - | VP9 only, no H264/H265/AV1 |
| Multi-display support | Partial | MEDIUM | Basic support |
| Touch events | **Missing** | MEDIUM | `PointerDeviceEvent` |
| Cursor tracking | Partial | MEDIUM | Position only, no cursor data |

### Session Features

| Feature | Status | Priority | Notes |
|---------|--------|----------|-------|
| Clipboard sync | **Missing** | HIGH | `Clipboard`/`MultiClipboards` |
| Chat messaging | **Missing** | MEDIUM | `ChatMessage` |
| Audio streaming | **Missing** | MEDIUM | `AudioFrame` |
| Voice calls | **Missing** | LOW | `VoiceCallRequest/Response` |
| Screenshots | **Missing** | MEDIUM | `ScreenshotRequest/Response` |

### Connection Types

| Type | Status | Priority |
|------|--------|----------|
| DEFAULT_CONN | Implemented | - |
| FILE_TRANSFER | Implemented | - |
| PORT_FORWARD | **Missing** | HIGH |
| RDP | **Missing** | LOW |
| VIEW_CAMERA | **Missing** | MEDIUM |
| TERMINAL | **Missing** | HIGH |

### Server API Endpoints

| Endpoint | Status | Priority |
|----------|--------|----------|
| `/api/login` | Implemented | - |
| `/api/logout` | Implemented | - |
| `/api/currentUser` | Implemented | - |
| `/api/ab` (address book) | Implemented | - |
| `/api/ab/peer/*` | Implemented | - |
| `/api/device-group/accessible` | Implemented | - |
| `/api/peers` | Implemented | - |
| `/api/users` | Implemented | - |
| `/api/devices/cli` | Implemented | - |
| `/api/heartbeat` | Implemented | - |
| `/api/audit/conn` | Implemented | - |
| `/api/audit/file` | **Missing** | MEDIUM |
| `/api/login-options` | **Missing** | LOW |
| `/api/oidc/auth` | **Missing** | HIGH |
| `/api/oidc/auth-query` | **Missing** | HIGH |
| `/api/sysinfo` | **Missing** | MEDIUM |
| `/api/record` | **Missing** | MEDIUM |

### Rendezvous Protocol

| Message | Status | Priority |
|---------|--------|----------|
| RegisterPeer/RegisterPeerResponse | Implemented | - |
| RegisterPk/RegisterPkResponse | Implemented | - |
| PunchHoleRequest/PunchHoleResponse | Implemented | - |
| RequestRelay/RelayResponse | Implemented | - |
| FetchLocalAddr/LocalAddr | **Missing** | MEDIUM |
| OnlineRequest/OnlineResponse | Implemented | - |
| TestNatRequest/TestNatResponse | **Missing** | MEDIUM |
| ConfigUpdate | Partial | LOW |
| SoftwareUpdate | **Missing** | LOW |
| PeerDiscovery | **Missing** | MEDIUM |
| HealthCheck | **Missing** | LOW |
| KeyExchange | Implemented | - |

---

## Protobuf Compatibility

### Issue: Proto Schema Mismatch

The client includes two different protobuf sources:

1. **`protos/rustdesk.proto`** - Custom simplified schema (132 lines)
2. **`rustdesk_client/message_pb2.py`** - Generated from official protos (982+ lines)
3. **`rustdesk_client/rendezvous_pb2.py`** - Generated from official protos (237+ lines)

The custom `rustdesk.proto` differs significantly from RustDesk's official definitions:

- Different field numbers
- Missing `oneof` unions
- Missing message types
- Different package name (`rustdesk` vs `hbb`)

**Recommendation:** Remove `protos/rustdesk.proto` and regenerate from official sources.

### Video Codec Support

| Codec | Client | Server |
|-------|--------|--------|
| VP9 | Implemented | Supported |
| VP8 | **Missing** | Supported |
| H264 | **Missing** | Supported |
| H265 | **Missing** | Supported |
| AV1 | **Missing** | Supported |
| RGB | **Missing** | Supported |
| YUV | **Missing** | Supported |

---

## File Transfer Analysis

### Implemented
- `ReadDir` - List directory contents
- `FileDirCreate` - Create directory
- `FileRemoveFile` - Remove file
- `FileRemoveDir` - Remove directory
- `FileRename` - Rename file/directory
- `FileTransferCancel` - Cancel transfer
- `FileTransferSendRequest` - Upload request
- `FileTransferReceiveRequest` - Download request
- `FileTransferBlock` - Transfer data
- `FileTransferDigest` - File verification
- `FileTransferDone` - Transfer complete
- `FileTransferError` - Error handling

### Missing
- `ReadAllFiles` - Recursive file listing
- `ReadEmptyDirs` - List empty directories
- `FileTransferSendConfirmRequest` - Confirm upload (partially implemented)

---

## Misc Control Messages (Missing)

The `Misc` message in RustDesk supports many control operations:

| Sub-message | Purpose | Status |
|-------------|---------|--------|
| `chat_message` | Chat | **Missing** |
| `switch_display` | Change display | **Missing** |
| `permission_info` | Permission toggle | **Missing** |
| `option` | Session options | **Missing** |
| `audio_format` | Audio config | **Missing** |
| `close_reason` | Close reason | **Missing** |
| `refresh_video` | Refresh video | **Missing** |
| `back_notification` | Privacy/block input | **Missing** |
| `restart_remote_device` | Restart remote | **Missing** |
| `elevation_request` | UAC elevation | **Missing** |
| `switch_sides_request` | Switch control | **Missing** |
| `plugin_request` | Plugin control | **Missing** |
| `toggle_privacy_mode` | Privacy mode | **Missing** |
| `toggle_virtual_display` | Virtual display | **Missing** |
| `change_display_resolution` | Resolution change | **Missing** |

---

## Recommendations

### High Priority
1. Implement 2FA authentication support (`Auth2FA` message)
2. Add clipboard synchronization
3. Implement port forwarding (`PORT_FORWARD` connection type)
4. Add terminal support (`TERMINAL` connection type)
5. Fix OIDC/OAuth authentication endpoints

### Medium Priority
1. Add H264/H265 video codec support
2. Implement touch events (`PointerDeviceEvent`)
3. Add LAN peer discovery (`PeerDiscovery`)
4. Implement NAT type detection (`TestNatRequest/Response`)
5. Add recording upload (`/api/record`)

### Low Priority
1. Add voice call support
2. Implement software update notifications
3. Add health check endpoint
4. Implement plugin system support

---

## Test Coverage

Current tests cover basic functionality but lack:
- 2FA authentication tests
- OIDC authentication tests
- Port forwarding tests
- Terminal session tests
- Clipboard sync tests
- Multi-codec video tests
- Touch event tests

---

## References

- RustDesk Source: `/home/yashar/projects/rustdesk/`
- RustDesk Protos: `libs/hbb_common/protos/message.proto`, `libs/hbb_common/protos/rendezvous.proto`
- API Client Source: `/home/yashar/projects/rust_api_client/`
