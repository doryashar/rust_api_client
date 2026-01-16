#!/usr/bin/env python3
"""Test MCP server screenshot functionality."""

import requests
import json
import time
import threading
import queue


def test_mcp_screenshot():
    """Test screenshot through MCP server."""

    base_url = "http://192.168.1.161:8000"
    session_id = None
    response_queue = queue.Queue()

    print("=" * 60)
    print("Testing MCP Server Screenshot")
    print("=" * 60)

    # Step 1: Connect to SSE endpoint and keep it open for responses
    print("\n[1] Connecting to SSE endpoint...")

    def sse_reader():
        nonlocal session_id
        try:
            response = requests.get(f"{base_url}/sse", stream=True, timeout=60)
            for line in response.iter_lines():
                if line:
                    line = line.decode('utf-8')
                    if line.startswith('data:'):
                        data = line.split('data:', 1)[1].strip()
                        # Extract session_id from URL like "/messages/?session_id=xxx"
                        if "session_id=" in data:
                            session_id = data.split("session_id=", 1)[1].strip()
                            print(f"    Session ID: {session_id}")
                        else:
                            # Put responses in queue
                            response_queue.put(data)
                            print(f"    SSE Response: {data[:200]}")
        except Exception as e:
            print(f"    SSE Error: {e}")

    # Start SSE reader thread
    sse_thread = threading.Thread(target=sse_reader, daemon=True)
    sse_thread.start()

    # Wait for session ID
    for _ in range(20):
        time.sleep(0.5)
        if session_id:
            break

    if not session_id:
        print("ERROR: Could not get session ID")
        return False

    messages_url = f"{base_url}/messages/?session_id={session_id}"
    headers = {"Content-Type": "application/json"}

    # Helper function to make MCP calls
    def mcp_call(method, params=None, call_id=1, wait_for_response=True):
        payload = {
            "jsonrpc": "2.0",
            "id": call_id,
            "method": method
        }
        if params:
            payload["params"] = params

        print(f"    Calling: {method}")
        response = requests.post(messages_url, headers=headers, json=payload)
        print(f"    POST Status: {response.status_code}")

        if wait_for_response:
            # Wait for SSE response
            try:
                result = response_queue.get(timeout=10)
                return json.loads(result)
            except queue.Empty:
                return {"error": "No response"}
        return {"status": response.status_code}

    # Step 2: Initialize MCP
    print("\n[2] Initializing MCP connection...")
    result = mcp_call("initialize", {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
        "clientInfo": {"name": "test-client", "version": "1.0.0"}
    }, call_id=1)
    time.sleep(0.5)

    # Step 3: List available tools
    print("\n[3] Listing available tools...")
    result = mcp_call("tools/list", call_id=2)
    time.sleep(0.5)

    # Step 4: Connect to peer (using private server credentials)
    print("\n[4] Connecting to peer on private server...")
    result = mcp_call("tools/call", {
        "name": "connect_by_id",
        "arguments": {
            "peer_id": "1778321972",
            "password": "W3lcome!!",
            "rendezvous_server": "rustdesk-hbbs.cap.yashar.us",
            "licence_key": "5R5byNXf4E8E4tlDxr1t+RAYvMQ+0OdulP2Ug+wepFw="
        }
    }, call_id=3)

    # Wait for connection to establish
    print("    Waiting for connection to establish...")
    time.sleep(5)

    # Step 5: Check connection status
    print("\n[5] Checking connection status...")
    result = mcp_call("tools/call", {
        "name": "connection_status",
        "arguments": {}
    }, call_id=4)
    time.sleep(0.5)

    # Step 6: Capture screenshot
    print("\n[6] Capturing screenshot...")
    result = mcp_call("tools/call", {
        "name": "screen_capture_to_file",
        "arguments": {
            "filename": "mcp_screenshot.jpg",
            "display_idx": -1,
            "width": 0,
            "height": 0,
            "quality": 95
        }
    }, call_id=5)

    # Wait for screenshot to process
    time.sleep(3)

    # Step 7: Disconnect
    print("\n[7] Disconnecting...")
    result = mcp_call("tools/call", {
        "name": "disconnect",
        "arguments": {}
    }, call_id=6)

    print("\n" + "=" * 60)
    print("Test complete!")
    print("=" * 60)

    return True


if __name__ == "__main__":
    try:
        test_mcp_screenshot()
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
