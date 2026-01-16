# RustDesk LICENSE_MISMATCH Error Research

## Overview

The `LICENSE_MISMATCH` error (error code 3) occurs when sending a `PunchHoleRequest` to a RustDesk rendezvous server (hbbs). This document summarizes research into what triggers this error and how to resolve it.

## Error Analysis

### 1. What Triggers LICENSE_MISMATCH

Based on the RustDesk server source code (`rendezvous_server.rs`), the error is triggered in the `handle_punch_hole_request` function:

```rust
if !key.is_empty() && ph.licence_key != key {
    log::warn!("Authentication failed from {} for peer {} - invalid key",
               addr, ph.id);
    let mut msg_out = RendezvousMessage::new();
    msg_out.set_punch_hole_response(PunchHoleResponse {
        failure: punch_hole_response::Failure::LICENSE_MISMATCH.into(),
        ..Default::default()
    });
    return Ok((msg_out, None));
}
```

**Trigger Conditions:**
- The server has a non-empty `key` configured via the `-k` command line parameter
- The incoming `PunchHoleRequest.licence_key` field does NOT match the server's configured key
- The mismatch results in authentication failure and connection rejection

### 2. Understanding the "Key" Parameter

The `-k` or `--key` parameter in the RustDesk server has **two different but related purposes**:

#### a) Encryption Key (Primary Purpose)
- The key is typically the **public key** from the server's Ed25519 keypair
- Generated automatically as `id_ed25519.pub` when the server first starts
- Used to verify the server's identity and establish secure communications
- Clients must have this public key configured in their Network settings

#### b) License Key (Authentication Token)
- The **same key** is also used as an authentication token for punch hole requests
- When a server is started with `-k <value>`, clients must send that value in `PunchHoleRequest.licence_key`
- This prevents unauthorized clients from using the rendezvous server

### 3. Server Key Configuration

The server's key is configured via the `-k` parameter in `main.rs`:

```rust
"-k, --key=[KEY] 'Only allow the client with the same key'"
```

Default behavior from `main.rs`:
```rust
RendezvousServer::start(port, serial, &get_arg_or("key", "-".to_owned()), rmem)?;
```

The `get_server_sk()` function in `relay_server.rs` handles special values:

```rust
if key == "-" || key == "_" {
    let (pk, _) = crate::common::gen_sk(300);
    key = pk;
}
```

**Special Values:**
- `-k ""` (empty string): No key required, allows all connections
- `-k -` (hyphen): DEFAULT - Generates a new keypair automatically
- `-k _` (underscore): Reads from key files (`id_ed25519` / `id_ed25519.pub`)
- `-k <value>`: Uses the specified key for authentication

**Important Note (Breaking Change):**
In version 1.1.11-1, the default changed from empty to `-`, making keys mandatory by default. To use no key (old behavior), explicitly run `hbbs -k ""`.

### 4. Default License Key for Open Source Version

**There is NO default license key.** The behavior depends on server configuration:

- **Open Source Server (hbbs) without `-k` parameter:** Uses default `-`, generates a key automatically
- **Open Source Server with `-k ""`:** No key required, accepts empty `licence_key` in requests
- **RustDesk Server Pro:** Requires a purchased license key from https://rustdesk.com/pricing.html

### 5. Server Configuration Options

#### Command Line
```bash
# No authentication required (allows empty licence_key)
hbbs -k ""

# Use auto-generated key (default)
hbbs

# Use specific key
hbbs -k "your_public_key_here"

# Read from key files
hbbs -k _
```

#### Environment Variables
```bash
KEY="your_key"
# or for Docker
KEY_PUB="public_key_content"
KEY_PRIV="private_key_content"
```

#### Docker Example
```yaml
command: hbbs -r relay.example.com:21117 -k _
environment:
  - KEY_PUB=base64_encoded_public_key
  - KEY_PRIV=base64_encoded_private_key
```

### 6. GitHub Issues and Common Problems

#### Key Mismatch vs License Mismatch
- **Key Mismatch:** Encryption key doesn't match (different error)
- **License Mismatch:** Authentication token doesn't match (this error)

These are related but distinct concepts using the same `-k` parameter.

#### Common Issues Found

1. **Server Version 1.1.11-1+ Breaking Change**
   - Default changed to require key authentication
   - Solution: Use `-k ""` for old behavior or configure proper key

2. **Docker Container Restarts**
   - Container ID changes invalidate license in Pro version
   - Solution: Use persistent volumes or fixed container names

3. **Multiple Server Instances**
   - Running both licensed and unlicensed servers causes conflicts
   - Solution: Ensure only one instance is active

4. **Empty License Key**
   - Sending empty `licence_key` when server has `-k` configured
   - Solution: Match server configuration or use `-k ""`

## Solution for Your Case

Your `PunchHoleRequest` has:
```
licence_key: "" (empty string)
```

This will fail if the server `rustdesk-hbbs.cap.yashar.us:21116` is configured with:
- `-k <some_key>` (any non-empty key)
- `-k -` (default - auto-generated key)
- `-k _` (reading from key files)

### Option 1: Configure Server to Accept Empty Key
Run the server with:
```bash
hbbs -k ""
```

### Option 2: Get Server's Public Key and Use It
1. Find the server's public key (usually in `id_ed25519.pub`)
2. Set `licence_key` in your `PunchHoleRequest` to match:
```python
request.licence_key = server_public_key  # Base64 encoded public key
```

### Option 3: Ask Server Administrator
Contact the administrator of `rustdesk-hbbs.cap.yashar.us` to either:
- Configure the server with `-k ""`
- Provide you with the key to use in your requests

## How the Desktop Client Works

The official RustDesk desktop client gets the key from client configuration:

1. User clicks Menu [⋮] next to ID → Network
2. Unlocks settings with elevated privileges
3. Enters the server's public key in the "Key" field
4. Client includes this key in all `PunchHoleRequest` messages

From `rustdesk/src/client.rs`:
```rust
msg_out.set_punch_hole_request(PunchHoleRequest {
    id: peer.to_owned(),
    licence_key: key.to_owned(),  // Gets key from config
    nat_type: nat_type.into(),
    conn_type: conn_type.into(),
    version: crate::VERSION.to_owned(),
    // ...
});
```

## Recommendations

1. **Determine Server Configuration:** Find out how `rustdesk-hbbs.cap.yashar.us` is configured
2. **Match Configuration:** Either get the key from the server admin or have them configure `-k ""`
3. **Update Your Code:** Set `request.licence_key` to the correct value in `rendezvous_client.py`
4. **Test:** Verify the connection works with matching keys
5. **Document:** Update your code comments to reflect the actual key being used

## References

### Source Code
- [rendezvous_server.rs](https://github.com/rustdesk/rustdesk-server/blob/master/src/rendezvous_server.rs) - License validation logic
- [relay_server.rs](https://github.com/rustdesk/rustdesk-server/blob/master/src/relay_server.rs) - get_server_sk() implementation
- [main.rs](https://github.com/rustdesk/rustdesk-server/blob/master/src/main.rs) - Command line argument parsing
- [client.rs](https://github.com/rustdesk/rustdesk/blob/master/src/client.rs) - Client implementation

### Documentation
- [Client Configuration](https://rustdesk.com/docs/en/self-host/client-configuration/)
- [Advanced Settings](https://rustdesk.com/docs/en/self-host/client-configuration/advanced-settings/)
- [Installation Guide](https://rustdesk.com/docs/en/self-host/rustdesk-server-oss/install/)
- [License Documentation](https://rustdesk.com/docs/en/self-host/rustdesk-server-pro/license/)

### GitHub Issues & Discussions
- [Using the -k option](https://github.com/rustdesk/rustdesk/discussions/973)
- [General Confusion About Keys](https://github.com/rustdesk/rustdesk/discussions/7650)
- [Key mismatch error](https://github.com/rustdesk/rustdesk/discussions/1418)
- [License already in use](https://github.com/rustdesk/rustdesk-server-pro/discussions/94)
- [Despite -k _ option, connection without key still possible](https://github.com/rustdesk/rustdesk-server/issues/123)

### Other Resources
- [FAQ - RustDesk Wiki](https://github.com/rustdesk/rustdesk/wiki/FAQ)
- [Command-line Arguments](https://deepwiki.com/rustdesk/rustdesk-server/4.1-command-line-arguments-and-environment-variables)
