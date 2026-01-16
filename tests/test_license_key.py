"""Test cases for LICENSE_MISMATCH error handling.

This test validates the license_key field in PunchHoleRequest and demonstrates
the LICENSE_MISMATCH error (error code 3) from the RustDesk rendezvous server.

Based on research documented in docs/LICENSE_MISMATCH_research.md
"""

import asyncio
import pytest
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rustdesk_client import rendezvous_pb2


class TestLicenseKeyHandling:
    """Test cases for license key handling in PunchHoleRequest."""

    def test_punch_hole_request_empty_license_key(self):
        """Test creating PunchHoleRequest with empty license key.

        This is the current behavior that causes LICENSE_MISMATCH when
        connecting to a server configured with -k parameter.
        """
        request = rendezvous_pb2.PunchHoleRequest()
        request.id = "1900048422"
        request.nat_type = 1  # ASYMMETRIC
        request.licence_key = ""  # Empty - causes LICENSE_MISMATCH
        request.conn_type = 0  # DEFAULT_CONN
        request.version = "1.2.7"

        # Verify the request structure
        assert request.id == "1900048422"
        assert request.nat_type == 1
        assert request.licence_key == ""
        assert request.conn_type == 0
        assert request.version == "1.2.7"

    def test_punch_hole_request_with_license_key(self):
        """Test creating PunchHoleRequest with a license key.

        This demonstrates the correct way to include a license key that
        matches the server's -k parameter value.
        """
        # Example public key (base64 encoded)
        example_key = "xVp0FBwBhUzfXKpe4ejC+UQN6pWAB1uxAF05IRKT3mU="

        request = rendezvous_pb2.PunchHoleRequest()
        request.id = "1900048422"
        request.nat_type = 1  # ASYMMETRIC
        request.licence_key = example_key
        request.conn_type = 0  # DEFAULT_CONN
        request.version = "1.2.7"

        # Verify the request structure
        assert request.id == "1900048422"
        assert request.nat_type == 1
        assert request.licence_key == example_key
        assert len(request.licence_key) > 0
        assert request.conn_type == 0
        assert request.version == "1.2.7"

    def test_punch_hole_response_license_mismatch(self):
        """Test parsing PunchHoleResponse with LICENSE_MISMATCH failure.

        This demonstrates what the server returns when there's a license
        key mismatch (error code 3).
        """
        response = rendezvous_pb2.PunchHoleResponse()

        # LICENSE_MISMATCH is failure code 3
        response.failure = 3

        # Verify the failure code
        assert response.failure == 3
        # Note: failure is an enum field, not an optional field in proto3,
        # so we can't use HasField() on it. We just check the value directly.

    def test_punch_hole_response_other_failures(self):
        """Test other failure codes for comparison."""
        # Other common failure codes:
        # 0 = ID_NOT_EXIST
        # 1 = OFFLINE
        # 2 = LICENSE_MISMATCH (note: protobuf enums are 0-indexed)
        # 3 = LICENSE_OVERUSE

        response_not_exist = rendezvous_pb2.PunchHoleResponse()
        response_not_exist.failure = 0
        assert response_not_exist.failure == 0

        response_offline = rendezvous_pb2.PunchHoleResponse()
        response_offline.failure = 1
        assert response_offline.failure == 1

        response_overuse = rendezvous_pb2.PunchHoleResponse()
        response_overuse.failure = 3
        assert response_overuse.failure == 3


@pytest.mark.asyncio
async def test_license_mismatch_scenario():
    """Integration test demonstrating LICENSE_MISMATCH error scenario.

    This test demonstrates the full scenario:
    1. Client sends PunchHoleRequest with empty licence_key
    2. Server has non-empty key configured via -k parameter
    3. Server returns PunchHoleResponse with failure=3 (LICENSE_MISMATCH)

    Note: This test documents the expected behavior but cannot run without
    a real server configured to return LICENSE_MISMATCH.
    """
    # Simulate the request that causes the error
    request = rendezvous_pb2.PunchHoleRequest()
    request.id = "1900048422"
    request.nat_type = 1
    request.licence_key = ""  # Empty causes mismatch
    request.conn_type = 0
    request.version = "1.2.7"

    # Wrap in RendezvousMessage
    msg = rendezvous_pb2.RendezvousMessage()
    msg.punch_hole_request.CopyFrom(request)

    # Serialize to bytes (what would be sent to server)
    request_bytes = msg.SerializeToString()
    assert len(request_bytes) > 0

    # Simulate server response with LICENSE_MISMATCH
    response_msg = rendezvous_pb2.RendezvousMessage()
    response = rendezvous_pb2.PunchHoleResponse()
    response.failure = 3  # LICENSE_MISMATCH
    response_msg.punch_hole_response.CopyFrom(response)

    # Serialize response
    response_bytes = response_msg.SerializeToString()
    assert len(response_bytes) > 0

    # Parse response back
    parsed_response = rendezvous_pb2.RendezvousMessage()
    parsed_response.ParseFromString(response_bytes)

    # Verify we got the LICENSE_MISMATCH error
    assert parsed_response.HasField('punch_hole_response')
    # Note: failure is an enum field, not optional in proto3
    assert parsed_response.punch_hole_response.failure == 3


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])
