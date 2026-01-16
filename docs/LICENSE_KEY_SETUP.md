# License Key Setup for RustDesk Custom Servers

## Overview

If you're using a custom RustDesk server (like `rustdesk-hbbs.relaydomain.com`), you may need to provide a license key for authentication. This document explains how to get and use it.

## What is the License Key?

The license key is the server's **Ed25519 public key** used to authenticate clients connecting to the rendezvous server. It ensures that only authorized clients can use your server.

## Getting the License Key

### Method 1: From Server Configuration (Recommended)

SSH into your RustDesk server and get the public key:

```bash
# SSH to your server
ssh user@rustdesk-hbbs.relaydomain.com

# Get the public key
cat ~/id_ed25519.pub
# OR
cat /var/lib/rustdesk-server/id_ed25519.pub
```

The output will be a long base64-encoded string like:
```
AAAAC3NzaC1lZDI1NTE5AAAAIBg8fQVz...
```

This is your license key.

### Method 2: From RustDesk Client UI

If you've connected with the official RustDesk client:

1. Open RustDesk settings
2. Go to Network → ID/Relay Server
3. The key is shown in the "Key" field

### Method 3: From Server Logs

Check the server logs when it starts:

```bash
# View hbbs logs
journalctl -u hbbs -n 100 | grep "key"
# OR
docker logs rustdesk-hbbs | grep "key"
```

## Using the License Key

### In Python Code

```python
import asyncio
from rustdesk_client import RustDeskIDClient

async def main():
    async with await RustDeskIDClient.connect(
        peer_id="1900048422",
        password="gjhkytuj",
        rendezvous_server="rustdesk-hbbs.relaydomain.com",
        licence_key="YOUR_SERVER_PUBLIC_KEY_HERE"  # ← Add your key here
    ) as client:
        print("✓ Connected!")
        # Use the client...

asyncio.run(main())
```

### In Test Configuration

Edit `tests/test_id_connection.py`:

```python
# Test configuration
PEER_ID = "1900048422"
PASSWORD = "gfd43fs"
RENDEZVOUS_SERVER = "rustdesk-hbbs.relaydomain.com"
LICENCE_KEY = "AAAAC3NzaC1lZDI1NTE5AAAAIBg8fQVz..."  # ← Your key
```

## When is License Key Required?

| Server Type | License Key Required? |
|-------------|----------------------|
| **Public servers** (rs-ny.rustdesk.com) | ❌ No - Use empty string `""` |
| **Custom server with `-k ""` flag** | ❌ No - Use empty string `""` |
| **Custom server without `-k` flag** | ✅ Yes - Server generates key |
| **Custom server with `-k <key>` flag** | ✅ Yes - Use specified key |

## Testing License Key

### Quick Test

```python
import asyncio
from rustdesk_client.rendezvous_client import RendezvousClient

async def test_key():
    async with RendezvousClient(
        "rustdesk-hbbs.relaydomain.com",
        21116,
        use_tcp=False,
        licence_key="YOUR_KEY_HERE",
        auto_register=True
    ) as client:
        print("✓ Registration succeeded - Key is valid!")

asyncio.run(test_key())
```

### Expected Errors

**Wrong Key:**
```
ERROR: PunchHole failed: LICENSE_MISMATCH (code=3)
```

**Empty Key (when required):**
```
ERROR: PunchHole failed: LICENSE_MISMATCH (code=3)
```

**Correct Key:**
```
INFO: ✓ Public key registration successful
INFO: ✓ Peer address: 192.168.1.100:54321
```

## Server Configuration

### Check Your Server Configuration

```bash
# Check how hbbs was started
ps aux | grep hbbs
# OR
systemctl status hbbs
```

Look for these flags:
- **No `-k` flag**: Server generates key automatically → **Key required**
- **`-k ""`**: No key required → **Use empty string**
- **`-k <specific_key>`**: Specific key required → **Use that key**

### Reconfigure Server (Optional)

If you want to disable license key requirement:

```bash
# Stop the service
sudo systemctl stop hbbs

# Edit service file
sudo nano /etc/systemd/system/hbbs.service

# Add -k "" to ExecStart line:
ExecStart=/usr/bin/hbbs -k ""

# Reload and restart
sudo systemctl daemon-reload
sudo systemctl start hbbs
```

## Troubleshooting

### Problem: "LICENSE_MISMATCH" Error

**Cause**: License key is incorrect or missing

**Solutions**:
1. Verify you copied the entire key (no line breaks)
2. Get fresh key from server: `cat ~/id_ed25519.pub`
3. Check server logs for actual key being used
4. Try empty string `""` if server doesn't require key

### Problem: "Connection Timeout"

**Cause**: Network/firewall issue, not license key

**Solutions**:
1. Check firewall allows UDP port 21116
2. Verify server is running: `systemctl status hbbs`
3. Test connectivity: `nc -zu your-server.com 21116`

### Problem: Key Contains Spaces/Newlines

**Solution**: Remove all whitespace:
```python
licence_key = "AAAAC3NzaC1lZDI1NTE5AAAAIBg8fQVz..."  # Single line, no spaces
```

## Examples

### Example 1: Public Server (No Key)

```python
async with await RustDeskIDClient.connect(
    peer_id="1900048422",
    password="gfd43fs",
    rendezvous_server="rs-ny.rustdesk.com",
    licence_key=""  # Empty for public servers
) as client:
    print("Connected!")
```

### Example 2: Custom Server with Key

```python
async with await RustDeskIDClient.connect(
    peer_id="1900048422",
    password="gfd43fs",
    rendezvous_server="rustdesk-hbbs.relaydomain.com",
    licence_key="AAAAC3NzaC1lZDI1NTE5AAAAIBg8fQVz..."
) as client:
    print("Connected!")
```

### Example 3: Environment Variable

```python
import os

LICENCE_KEY = os.getenv("RUSTDESK_LICENSE_KEY", "")

async with await RustDeskIDClient.connect(
    peer_id="1900048422",
    password="gfd43fs",
    rendezvous_server="rustdesk-hbbs.relaydomain.com",
    licence_key=LICENCE_KEY
) as client:
    print("Connected!")
```

## Security Notes

1. **Keep License Key Private**: Don't commit to version control
2. **Use Environment Variables**: Store in `.env` file (gitignored)
3. **Rotate Keys**: Change server keys periodically
4. **Limit Access**: Use firewall rules to restrict server access

## References

- [RustDesk Self-host Documentation](https://rustdesk.com/docs/en/self-host/)
- [RustDesk Server GitHub](https://github.com/rustdesk/rustdesk-server)
- [LICENSE_MISMATCH Research](./LICENSE_MISMATCH_research.md)

---

*Last updated: 2026-01-14*
