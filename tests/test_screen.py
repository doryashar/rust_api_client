"""Tests for ScreenCapture."""

from unittest.mock import AsyncMock
from unittest.mock import MagicMock

import pytest
from PIL import Image

from rustdesk_client.screen import ScreenCapture, frame_to_image
from rustdesk_client.protocol import FrameRequest, FrameResponse, INVALID_DISPLAY_IDX


@pytest.fixture
def mock_response():
    """Create a mock frame response."""
    return FrameResponse(
        data=b"\xff\xd8\xff\xe0\x00\x10JFIF",  # JPEG header
        width=1920,
        height=1080,
        format=3,  # JPEG
    )


@pytest.fixture
def mock_send():
    """Create a mock send callback that returns a response."""
    async def send_callback(request: FrameRequest):
        return FrameResponse(
            data=b"\xff\xd8\xff\xe0\x00\x10JFIF",
            width=1920,
            height=1080,
            format=3,
        )

    return send_callback


@pytest.fixture
def screen_controller(mock_send):
    """Create a ScreenCapture with a mock send callback."""
    return ScreenCapture(mock_send)


class TestScreenCapture:
    """Tests for ScreenCapture class."""

    @pytest.mark.asyncio
    async def test_init(self, screen_controller, mock_send) -> None:
        """Test ScreenCapture initialization."""
        assert screen_controller._send == mock_send

    @pytest.mark.asyncio
    async def test_capture_default(self, screen_controller, mock_send) -> None:
        """Test capturing with default parameters."""
        frame = await screen_controller.capture()

        assert isinstance(frame, FrameResponse)
        assert frame.width == 1920
        assert frame.height == 1080
        assert frame.format == 3

    @pytest.mark.asyncio
    async def test_capture_with_params(self, screen_controller) -> None:
        """Test capturing with specific parameters."""
        async def mock_send_with_check(request: FrameRequest):
            assert request.display_idx == 0
            assert request.width == 1280
            assert request.height == 720
            assert request.quality == 90
            return FrameResponse(
                data=b"",
                width=1280,
                height=720,
                format=3,
            )

        screen = ScreenCapture(mock_send_with_check)
        frame = await screen.capture(display_idx=0, width=1280, height=720, quality=90)

        assert frame.width == 1280
        assert frame.height == 720

    @pytest.mark.asyncio
    async def test_capture_primary(self, screen_controller) -> None:
        """Test capturing primary display."""
        frame = await screen_controller.capture_primary()

        assert frame.width == 1920
        assert frame.height == 1080

    @pytest.mark.asyncio
    async def test_capture_to_file(self, screen_controller, tmp_path) -> None:
        """Test capturing to a file."""
        # Mock response with actual JPEG data
        img = Image.new("RGB", (100, 100), color="red")
        import io

        buffer = io.BytesIO()
        img.save(buffer, format="JPEG")
        jpeg_data = buffer.getvalue()

        async def mock_send_jpeg(request: FrameRequest):
            return FrameResponse(
                data=jpeg_data,
                width=100,
                height=100,
                format=3,
            )

        screen = ScreenCapture(mock_send_jpeg)

        output_file = tmp_path / "screenshot.jpg"
        await screen.capture_to_file(str(output_file))

        assert output_file.exists()

        # Verify the image can be opened
        result_img = Image.open(output_file)
        assert result_img.size == (100, 100)

    @pytest.mark.asyncio
    async def test_capture_as_image(self, screen_controller) -> None:
        """Test capturing and returning as PIL Image."""
        # Create actual JPEG data
        img = Image.new("RGB", (50, 50), color="blue")
        import io

        buffer = io.BytesIO()
        img.save(buffer, format="JPEG")
        jpeg_data = buffer.getvalue()

        async def mock_send_jpeg(request: FrameRequest):
            return FrameResponse(
                data=jpeg_data,
                width=50,
                height=50,
                format=3,
            )

        screen = ScreenCapture(mock_send_jpeg)
        result_img = await screen.capture_as_image()

        assert isinstance(result_img, Image.Image)
        assert result_img.size == (50, 50)


class TestFrameToImage:
    """Tests for frame_to_image function."""

    def test_jpeg_format(self) -> None:
        """Test converting JPEG frame to image."""
        # Create actual JPEG data
        img = Image.new("RGB", (10, 10), color="red")
        import io

        buffer = io.BytesIO()
        img.save(buffer, format="JPEG")
        jpeg_data = buffer.getvalue()

        frame = FrameResponse(data=jpeg_data, width=10, height=10, format=3)
        result = frame_to_image(frame)

        assert isinstance(result, Image.Image)
        assert result.size == (10, 10)

    def test_png_format(self) -> None:
        """Test converting PNG frame to image."""
        # Create actual PNG data
        img = Image.new("RGB", (10, 10), color="blue")
        import io

        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        png_data = buffer.getvalue()

        frame = FrameResponse(data=png_data, width=10, height=10, format=4)
        result = frame_to_image(frame)

        assert isinstance(result, Image.Image)
        assert result.size == (10, 10)

    def test_raw_rgb_format(self) -> None:
        """Test converting raw RGB frame to image."""
        # 2x2 red pixels in RGB format
        rgb_data = b"\xff\x00\x00" * 4

        frame = FrameResponse(data=rgb_data, width=2, height=2, format=1)
        result = frame_to_image(frame)

        assert isinstance(result, Image.Image)
        assert result.size == (2, 2)
        assert result.mode == "RGB"

    def test_raw_rgba_format(self) -> None:
        """Test converting raw RGBA frame to image."""
        # 2x2 red pixels in RGBA format
        rgba_data = b"\xff\x00\x00\xff" * 4

        frame = FrameResponse(data=rgba_data, width=2, height=2, format=2)
        result = frame_to_image(frame)

        assert isinstance(result, Image.Image)
        assert result.size == (2, 2)
        assert result.mode == "RGBA"

    def test_unsupported_format(self) -> None:
        """Test converting frame with unsupported format."""
        frame = FrameResponse(data=b"", width=10, height=10, format=99)

        with pytest.raises(ValueError, match="Unsupported frame format"):
            frame_to_image(frame)

    @pytest.mark.asyncio
    async def test_capture_to_file_with_format(self, screen_controller, tmp_path) -> None:
        """Test capturing to file with explicit format."""
        img = Image.new("RGB", (100, 100), color="green")
        import io

        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        png_data = buffer.getvalue()

        async def mock_send_png(request: FrameRequest):
            return FrameResponse(
                data=png_data,
                width=100,
                height=100,
                format=4,
            )

        screen = ScreenCapture(mock_send_png)

        output_file = tmp_path / "screenshot.png"
        await screen.capture_to_file(str(output_file), image_format="PNG")

        assert output_file.exists()

    @pytest.mark.asyncio
    async def test_capture_to_file_with_jpeg_quality(self, screen_controller, tmp_path) -> None:
        """Test capturing to file with JPEG quality."""
        img = Image.new("RGB", (100, 100), color="yellow")
        import io

        buffer = io.BytesIO()
        img.save(buffer, format="JPEG")
        jpeg_data = buffer.getvalue()

        async def mock_send_jpeg(request: FrameRequest):
            return FrameResponse(
                data=jpeg_data,
                width=100,
                height=100,
                format=3,
            )

        screen = ScreenCapture(mock_send_jpeg)

        output_file = tmp_path / "screenshot.jpg"
        await screen.capture_to_file(str(output_file), quality=85, image_format="JPEG")

        assert output_file.exists()

    @pytest.mark.asyncio
    async def test_get_display_count_single(self, screen_controller) -> None:
        """Test getting display count with single display."""
        call_count = 0

        async def mock_send_fail_after_first(request: FrameRequest):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                # First call succeeds (display 0)
                return FrameResponse(data=b"", width=1, height=1, format=1)
            else:
                # Subsequent calls fail
                raise Exception("Display not found")

        screen = ScreenCapture(mock_send_fail_after_first)
        count = await screen.get_display_count()

        assert count == 1

    @pytest.mark.asyncio
    async def test_get_display_count_multiple(self, screen_controller) -> None:
        """Test getting display count with multiple displays."""
        call_count = 0

        async def mock_send_two_displays(request: FrameRequest):
            nonlocal call_count
            call_count += 1
            if call_count <= 2:
                # First two calls succeed (display 0 and 1)
                return FrameResponse(data=b"", width=1, height=1, format=1)
            else:
                # Third call fails
                raise Exception("Display not found")

        screen = ScreenCapture(mock_send_two_displays)
        count = await screen.get_display_count()

        assert count == 2

    @pytest.mark.asyncio
    async def test_get_display_count_error(self, screen_controller) -> None:
        """Test getting display count when first display fails."""
        async def mock_send_error(request: FrameRequest):
            raise Exception("No displays")

        screen = ScreenCapture(mock_send_error)
        count = await screen.get_display_count()

        # Should assume single display on error
        assert count == 1

    def test_frame_to_bytes_png(self) -> None:
        """Test converting frame to PNG bytes."""
        from rustdesk_client.screen import frame_to_bytes

        # Create actual image data
        img = Image.new("RGB", (5, 5), color="magenta")
        import io

        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        png_data = buffer.getvalue()

        frame = FrameResponse(data=png_data, width=5, height=5, format=4)
        result = frame_to_bytes(frame, "PNG")

        assert isinstance(result, bytes)
        assert len(result) > 0

    def test_frame_to_bytes_jpeg(self) -> None:
        """Test converting frame to JPEG bytes."""
        from rustdesk_client.screen import frame_to_bytes

        # Create actual image data
        img = Image.new("RGB", (5, 5), color="cyan")
        import io

        buffer = io.BytesIO()
        img.save(buffer, format="JPEG")
        jpeg_data = buffer.getvalue()

        frame = FrameResponse(data=jpeg_data, width=5, height=5, format=3)
        result = frame_to_bytes(frame, "JPEG")

        assert isinstance(result, bytes)
        assert len(result) > 0
