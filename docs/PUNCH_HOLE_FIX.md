# Punch Hole Fix - Complete

**Date:** 2026-01-15
**Status:** WORKING

---

## Summary

The punch hole protocol is now working correctly with public RustDesk servers. The key issues were:

1. **Wrong TCP framing** - RustDesk uses a custom length-prefix format, not varint
2. **Client registration** - The client should NOT register before PunchHoleRequest
3. **Proto3 field access** - Use length checks instead of `HasField()` for bytes/string fields
4. **AddrMangle decoding** - Socket addresses are XOR-mangled with timestamps

---

## Issues Fixed

### 1. TCP Framing Format

**Problem:** Python was using varint length prefix, but RustDesk uses a custom format.

**RustDesk's format:**
- Low 2 bits of first byte = header type (0-3, meaning 1-4 byte header)
- Length = header_value >> 2

```python
# Encoding
if length <= 0x3F:
    return bytes([(length << 2) & 0xFF])  # 1-byte header
elif length <= 0x3FFF:
    val = (length << 2) | 0x01
    return bytes([val & 0xFF, (val >> 8) & 0xFF])  # 2-byte header, little-endian
# ... etc for 3 and 4 byte headers

# Decoding
first_byte = data[0]
header_len = (first_byte & 0x03) + 1
# Read header_len bytes as little-endian
length = header_value >> 2
```

**Location:** `rendezvous_client.py` - `_encode_rustdesk_length()`, `_read_rustdesk_length()`

### 2. Client Registration

**Problem:** Python was registering (RegisterPk) before PunchHoleRequest, but the official client does NOT.

**Fix:** Set `auto_register=False` in `RustDeskIDClient._connect()`

**Reason:** Registration is for the HOST side (machine accepting connections), not the CLIENT side (machine connecting to peers).

**Location:** `rustdesk_id_client.py` line 157, 171

### 3. AddrMangle Decoding

**Problem:** Socket addresses in PunchHoleResponse are mangled with timestamps.

**Format for IPv4 (len <= 16):**
```python
# Pad to 16 bytes, interpret as little-endian u128
number = int.from_bytes(padded, 'little')
tm = (number >> 17) & 0xFFFFFFFF  # Extract timestamp (bits 17-48)
ip = ((number >> 49) - tm) & 0xFFFFFFFF  # Extract IP (bits 49+, XOR with tm)
port = (number & 0xFFFFFF) - (tm & 0xFFFF)  # Extract port (bits 0-23, minus tm)
```

**Location:** `rendezvous_client.py` - `_decode_addr_mangle()`

### 4. KeyExchange Handling

**Problem:** Server sends KeyExchange message first, which must be skipped.

**Fix:** Loop through received messages and skip KeyExchange until PunchHoleResponse is received.

**Location:** `rendezvous_client.py` - `punch_hole()` method, response loop

---

## Test Results

```
Testing connection to 1900048422 via rs-ny.rustdesk.com
======================================================================
TCP connection established
No licence_key provided - using plain TCP (public server mode)
Requesting hole punch for peer 1900048422

Response 1: KeyExchange (skipped)
Response 2: PunchHoleResponse
  - socket_addr: 172.17.0.4:34775
  - relay_server: ovh-fr2.rustdesk.com
  - is_local: true

Peer 1900048422 address: 172.17.0.4:34775
Relay server provided: ovh-fr2.rustdesk.com
```

**Note:** The peer's address is a Docker internal IP (`172.17.0.4`), so relay connection is required.

---

## Files Modified

1. **`rustdesk_client/rendezvous_client.py`**
   - `_encode_rustdesk_length()` - New method for RustDesk framing
   - `_read_rustdesk_length()` - New method for RustDesk framing
   - `_decode_addr_mangle()` - New method for address decoding
   - `_send_message_raw()` - Use RustDesk framing
   - `_recv_message_raw()` - Use RustDesk framing
   - `punch_hole()` - Fixed proto3 field access, skip KeyExchange

2. **`rustdesk_client/rustdesk_id_client.py`**
   - `_connect()` - Set `auto_register=False`

---

## Next Steps

**COMPLETED:** Relay connection is now implemented!

See [RELAY_CONNECTION.md](./RELAY_CONNECTION.md) for the relay connection implementation details.

The full connection flow now works:
1. PunchHoleRequest -> PunchHoleResponse (with relay_server)
2. RequestRelay -> RelayResponse (via rendezvous server)
3. Connect to relay server on port 21117
4. Send RequestRelay to relay server
5. Relay connection established!

---

## References

- `libs/hbb_common/src/bytes_codec.rs` - TCP framing codec
- `libs/hbb_common/src/lib.rs` - AddrMangle encode/decode
- `src/client.rs` - Official punch hole flow
- `src/common.rs` - `get_next_nonkeyexchange_msg()` function
