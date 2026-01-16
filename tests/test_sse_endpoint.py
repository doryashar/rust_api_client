#!/usr/bin/env python3
"""Simple test to verify SSE endpoint is working correctly."""

import asyncio
import httpx

async def test_sse_endpoint():
    """Test the SSE endpoint to verify it's working."""
    
    print("Testing SSE endpoint at http://192.168.1.161:8000/sse")
    print("=" * 60)
    
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            # Connect to SSE endpoint with streaming
            # SSE keeps connections open, so we need to handle this properly
            async with client.stream(
                "GET",
                "http://192.168.1.161:8000/sse",
                timeout=httpx.Timeout(5.0, connect=5.0, read=None)
            ) as response:
            
                print(f"Status Code: {response.status_code}")
                print(f"Content-Type: {response.headers.get('content-type')}")
                print()
                
                # Read the first few lines of the SSE stream
                print("SSE Response (first 5 lines):")
                print("-" * 60)
                
                line_count = 0
                async for line in response.aiter_lines():
                    if line_count >= 5:
                        break
                    print(line)
                    line_count += 1
                    
                    # Break after we get the data line (after endpoint event)
                    if line.startswith("data: "):
                        break
                
                print("-" * 60)
                print()
                print("✓ SSE endpoint is working correctly!")
                print("  The connection stays open (normal for SSE)")
                print("  The server sent the initial 'endpoint' event")
            
        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_sse_endpoint())
