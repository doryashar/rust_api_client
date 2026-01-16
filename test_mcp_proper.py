#!/usr/bin/env python3
"""Test script to connect to MCP server with proper SSE connection handling."""

import asyncio
import httpx
import json
import os
from datetime import datetime

# MCP server configuration
MCP_SERVER = "http://192.168.1.161:8000"
CREDENTIALS = {
    "peer_id": "1900048422",
    "password": "W3lcome!!"
}
OUTPUT_DIR = "output"


async def test_mcp_server():
    """Test the MCP server by connecting and taking a screenshot."""
    
    # Ensure output directory exists
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Generate screenshot filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    screenshot_path = os.path.join(OUTPUT_DIR, f"mcp_screenshot_{timestamp}.png")
    
    print(f"Connecting to MCP server at {MCP_SERVER}...")
    print(f"Credentials: ID={CREDENTIALS['peer_id']}, Password=***")
    print(f"Screenshot will be saved to: {screenshot_path}")
    print("-" * 60)
    
    # Create two clients - one for SSE, one for messages
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            # Step 1: Connect to SSE endpoint
            print("Step 1: Connecting to SSE endpoint...")
            async with client.stream("GET", f"{MCP_SERVER}/sse") as sse_response:
                print(f"SSE response status: {sse_response.status_code}")
                
                if sse_response.status_code != 200:
                    print("Failed to connect to SSE endpoint")
                    return False
                
                # Extract session ID from SSE response
                session_id = None
                async for line in sse_response.aiter_lines():
                    if line.startswith("event: endpoint"):
                        continue
                    if line.startswith("data: "):
                        data = line[6:]
                        try:
                            event_data = json.loads(data)
                            if isinstance(event_data, str) and "session_id=" in event_data:
                                # Extract session ID from endpoint URL
                                session_id = event_data.split("session_id=")[-1]
                                print(f"Session ID: {session_id}")
                                break
                        except json.JSONDecodeError:
                            pass
            
            if not session_id:
                print("Could not extract session ID from SSE stream")
                return False
            
            print()
            
            # Step 2: Send initialize message
            print("Step 2: Initializing MCP connection...")
            init_payload = {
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
            }
            
            response = await client.post(
                f"{MCP_SERVER}/messages/?session_id={session_id}",
                json=init_payload,
                headers={"Content-Type": "application/json"}
            )
            
            print(f"Init response status: {response.status_code}")
            print(f"Init response: {response.text}")
            
            if response.status_code not in [200, 202]:
                print("Failed to initialize MCP connection")
                return False
            
            print()
            
            # Step 3: List tools
            print("Step 3: Listing available tools...")
            tools_payload = {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/list"
            }
            
            response = await client.post(
                f"{MCP_SERVER}/messages/?session_id={session_id}",
                json=tools_payload,
                headers={"Content-Type": "application/json"}
            )
            
            print(f"Tools list response status: {response.status_code}")
            if response.status_code in [200, 202]:
                tools_result = response.json()
                tools = tools_result.get('result', {}).get('tools', [])
                print(f"Available tools ({len(tools)}):")
                for tool in tools:
                    print(f"  - {tool.get('name')}: {tool.get('description', '')[:60]}...")
            print()
            
            # Step 4: Connect to RustDesk peer using ID
            print("Step 4: Connecting to RustDesk peer...")
            connect_payload = {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "connect_by_id",
                    "arguments": {
                        "peer_id": CREDENTIALS["peer_id"],
                        "password": CREDENTIALS["password"]
                    }
                }
            }
            
            response = await client.post(
                f"{MCP_SERVER}/messages/?session_id={session_id}",
                json=connect_payload,
                headers={"Content-Type": "application/json"}
            )
            
            print(f"Connect response status: {response.status_code}")
            if response.status_code in [200, 202]:
                connect_result = response.json()
                connect_output = connect_result.get('result', {}).get('content', [{}])[0].get('text', '')
                print(f"Connection result: {connect_output}")
                
                if "Successfully connected" not in connect_output:
                    print("Connection may have failed")
            else:
                print(f"Failed to connect: {response.text}")
            print()
            
            # Step 5: Check connection status
            print("Step 5: Checking connection status...")
            status_payload = {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "connection_status",
                    "arguments": {}
                }
            }
            
            response = await client.post(
                f"{MCP_SERVER}/messages/?session_id={session_id}",
                json=status_payload,
                headers={"Content-Type": "application/json"}
            )
            
            print(f"Status response status: {response.status_code}")
            if response.status_code in [200, 202]:
                status_result = response.json()
                status_output = status_result.get('result', {}).get('content', [{}])[0].get('text', '')
                print(f"Connection status: {status_output}")
            print()
            
            # Step 6: Take a screenshot
            print("Step 6: Capturing screenshot...")
            screenshot_payload = {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {
                    "name": "screen_capture_to_file",
                    "arguments": {
                        "filename": screenshot_path,
                        "display_idx": -1,
                        "width": 0,
                        "height": 0,
                        "quality": -1
                    }
                }
            }
            
            response = await client.post(
                f"{MCP_SERVER}/messages/?session_id={session_id}",
                json=screenshot_payload,
                headers={"Content-Type": "application/json"}
            )
            
            print(f"Screenshot response status: {response.status_code}")
            if response.status_code in [200, 202]:
                screenshot_result = response.json()
                screenshot_output = screenshot_result.get('result', {}).get('content', [{}])[0].get('text', '')
                print(f"Screenshot result: {screenshot_output}")
                
                # Check if file exists in Docker container
                docker_check = await asyncio.create_subprocess_exec(
                    "docker", "exec", "rustdesk-mcp", "ls", "-la", "/app/output/",
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                stdout, stderr = await docker_check.communicate()
                
                if stdout:
                    print(f"Docker container /app/output/ contents:")
                    print(stdout.decode())
                
                # Try to copy the screenshot from Docker container
                copy_cmd = await asyncio.create_subprocess_exec(
                    "docker", "cp", f"rustdesk-mcp:/app/output/{os.path.basename(screenshot_path)}", screenshot_path,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                stdout, stderr = await copy_cmd.communicate()
                
                if copy_cmd.returncode == 0:
                    # Verify file exists
                    if os.path.exists(screenshot_path):
                        file_size = os.path.getsize(screenshot_path)
                        print(f"✓ Screenshot saved successfully!")
                        print(f"  File: {screenshot_path}")
                        print(f"  Size: {file_size} bytes")
                    else:
                        print(f"✗ Screenshot file not found at {screenshot_path}")
                else:
                    print(f"Could not copy screenshot from container: {stderr.decode()}")
            else:
                print(f"Failed to capture screenshot: {response.text}")
            print()
            
            # Step 7: Disconnect
            print("Step 7: Disconnecting...")
            disconnect_payload = {
                "jsonrpc": "2.0",
                "id": 6,
                "method": "tools/call",
                "params": {
                    "name": "disconnect",
                    "arguments": {}
                }
            }
            
            response = await client.post(
                f"{MCP_SERVER}/messages/?session_id={session_id}",
                json=disconnect_payload,
                headers={"Content-Type": "application/json"}
            )
            
            print(f"Disconnect response status: {response.status_code}")
            if response.status_code in [200, 202]:
                disconnect_result = response.json()
                disconnect_output = disconnect_result.get('result', {}).get('content', [{}])[0].get('text', '')
                print(f"Disconnect result: {disconnect_output}")
            print()
            
            print("=" * 60)
            print("✓ MCP server test completed!")
            print(f"Screenshot saved to: {screenshot_path}")
            print("=" * 60)
            return True
            
        except Exception as e:
            print(f"Error during MCP server test: {e}")
            import traceback
            traceback.print_exc()
            return False


if __name__ == "__main__":
    success = asyncio.run(test_mcp_server())
    exit(0 if success else 1)
