#!/bin/bash

# MCP Server Configuration
MCP_SERVER="http://192.168.1.161:8000"
SESSION_ID="8c1be264b21e472394421b757a0d5430"
PEER_ID="1900048422"
PASSWORD="W3lcome!!"
OUTPUT_DIR="output"

# Create output directory
mkdir -p "$OUTPUT_DIR"

# Generate timestamp for screenshot
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
SCREENSHOT_PATH="$OUTPUT_DIR/mcp_screenshot_${TIMESTAMP}.png"

echo "=========================================="
echo "Testing MCP Server with Session ID"
echo "=========================================="
echo "Server: $MCP_SERVER"
echo "Session ID: $SESSION_ID"
echo "Peer ID: $PEER_ID"
echo "Screenshot will be saved to: $SCREENSHOT_PATH"
echo "=========================================="
echo ""

# Test 1: Initialize connection
echo "Test 1: Initializing MCP connection..."
INIT_RESPONSE=$(curl -s -X POST "$MCP_SERVER/messages/?session_id=$SESSION_ID" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
      "protocolVersion": "2024-11-05",
      "capabilities": {},
      "clientInfo": {
        "name": "test-client",
        "version": "1.0.0"
      }
    }
  }')

echo "Response: $INIT_RESPONSE"
echo ""

# Test 2: List tools
echo "Test 2: Listing available tools..."
TOOLS_RESPONSE=$(curl -s -X POST "$MCP_SERVER/messages/?session_id=$SESSION_ID" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 2,
    "method": "tools/list"
  }')

echo "Response: $TOOLS_RESPONSE"
echo ""

# Test 3: Connect to RustDesk peer
echo "Test 3: Connecting to RustDesk peer..."
CONNECT_RESPONSE=$(curl -s -X POST "$MCP_SERVER/messages/?session_id=$SESSION_ID" \
  -H "Content-Type: application/json" \
  -d "{
    \"jsonrpc\": \"2.0\",
    \"id\": 3,
    \"method\": \"tools/call\",
    \"params\": {
      \"name\": \"connect_by_id\",
      \"arguments\": {
        \"peer_id\": \"$PEER_ID\",
        \"password\": \"$PASSWORD\"
      }
    }
  }")

echo "Response: $CONNECT_RESPONSE"
echo ""

# Test 4: Check connection status
echo "Test 4: Checking connection status..."
STATUS_RESPONSE=$(curl -s -X POST "$MCP_SERVER/messages/?session_id=$SESSION_ID" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 4,
    "method": "tools/call",
    "params": {
      "name": "connection_status",
      "arguments": {}
    }
  }')

echo "Response: $STATUS_RESPONSE"
echo ""

# Test 5: Take screenshot
echo "Test 5: Capturing screenshot..."
SCREENSHOT_RESPONSE=$(curl -s -X POST "$MCP_SERVER/messages/?session_id=$SESSION_ID" \
  -H "Content-Type: application/json" \
  -d "{
    \"jsonrpc\": \"2.0\",
    \"id\": 5,
    \"method\": \"tools/call\",
    \"params\": {
      \"name\": \"screen_capture_to_file\",
      \"arguments\": {
        \"filename\": \"$SCREENSHOT_PATH\",
        \"display_idx\": -1,
        \"width\": 0,
        \"height\": 0,
        \"quality\": -1
      }
    }
  }")

echo "Response: $SCREENSHOT_RESPONSE"
echo ""

# Check if screenshot was created
if [ -f "$SCREENSHOT_PATH" ]; then
  FILE_SIZE=$(stat -c%s "$SCREENSHOT_PATH" 2>/dev/null || stat -f%z "$SCREENSHOT_PATH" 2>/dev/null)
  echo "=========================================="
  echo "✓ SUCCESS: Screenshot saved!"
  echo "  File: $SCREENSHOT_PATH"
  echo "  Size: $FILE_SIZE bytes"
  echo "=========================================="
else
  echo "=========================================="
  echo "✗ FAILED: Screenshot file not created"
  echo "=========================================="
fi

# Test 6: Disconnect
echo ""
echo "Test 6: Disconnecting..."
DISCONNECT_RESPONSE=$(curl -s -X POST "$MCP_SERVER/messages/?session_id=$SESSION_ID" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 6,
    "method": "tools/call",
    "params": {
      "name": "disconnect",
      "arguments": {}
    }
  }')

echo "Response: $DISCONNECT_RESPONSE"
echo ""
echo "=========================================="
echo "MCP Server Test Complete"
echo "=========================================="
