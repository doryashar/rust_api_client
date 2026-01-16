#!/usr/bin/env python3
"""Debug SSE endpoint to understand what's happening."""

import asyncio
import httpx

async def test_sse():
    """Test SSE endpoint with detailed logging."""
    
    print("Testing SSE endpoint...")
    print("=" * 60)
    
    # Test with streaming
    async with httpx.AsyncClient() as client:
        try:
            print("Connecting to SSE endpoint...")
            async with client.stream(
                "GET",
                "http://192.168.1.161:8000/sse",
                timeout=httpx.Timeout(10.0, connect=5.0, read=None)
            ) as response:
                print(f"Status: {response.status_code}")
                print(f"Headers: {dict(response.headers)}")
                print()
                
                print("Reading SSE stream (first 10 lines):")
                print("-" * 60)
                
                line_count = 0
                async for line in response.aiter_lines():
                    print(f"Line {line_count}: {repr(line)}")
                    line_count += 1
                    
                    if line_count >= 10:
                        print("Stopping after 10 lines...")
                        break
                
                print("-" * 60)
                print(f"Total lines read: {line_count}")
                
        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_sse())
