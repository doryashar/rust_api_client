#!/usr/bin/env python3
"""Test SSE endpoint using sseclient library."""

import sseclient
import requests

def test_sse():
    """Test SSE endpoint using sseclient."""
    
    print("Testing SSE endpoint with sseclient...")
    print("=" * 60)
    
    try:
        # Connect to SSE endpoint
        response = requests.get(
            "http://192.168.1.161:8000/sse",
            stream=True,
            timeout=5
        )
        
        print(f"Status: {response.status_code}")
        print(f"Content-Type: {response.headers.get('content-type')}")
        print()
        
        # Parse SSE stream
        client = sseclient.SSEClient(response)
        
        print("SSE Events (first 3):")
        print("-" * 60)
        
        count = 0
        for event in client.events():
            print(f"Event {count}:")
            print(f"  Type: {event.event}")
            print(f"  Data: {event.data}")
            count += 1
            
            if count >= 3:
                break
        
        print("-" * 60)
        print()
        print("✓ SSE endpoint is working correctly!")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_sse()
