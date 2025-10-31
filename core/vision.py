"""
Enhanced vision module with adaptive compression and multi-resolution support.
"""
import io
import base64
from typing import Tuple, Optional
from PIL import Image, ImageDraw, ImageFont

# Lazy/optional import for pyautogui to allow static analysis or environments
# without a display to import the package. If not available, we'll raise a
# clear error when screen capture is attempted.
try:
    import pyautogui
    _HAS_PYAUTOGUI = True
except Exception:  # pragma: no cover - environment dependent
    pyautogui = None
    _HAS_PYAUTOGUI = False
from dataclasses import dataclass


@dataclass
class ScreenCapture:
    """Structured screen capture result."""
    image_base64: str
    width: int
    height: int
    compression_ratio: float
    timestamp: float


class VisionEngine:
    """Production-grade screen capture with adaptive optimization."""
    
    def __init__(
        self,
        target_width: int = 1024,
        jpeg_quality: int = 75,
        enable_annotations: bool = False
    ):
        if not _HAS_PYAUTOGUI:
            raise ImportError(
                "pyautogui is required for VisionEngine but is not installed or not available in this environment."
            )
        self.target_width = target_width
        self.jpeg_quality = jpeg_quality
        self.enable_annotations = enable_annotations
        self._screen_size = pyautogui.size()
        
    def capture_screenshot(
        self,
        region: Optional[Tuple[int, int, int, int]] = None,
        add_cursor: bool = False
    ) -> ScreenCapture:
        """
        Capture and optimize screen with optional region selection.
        
        Args:
            region: (left, top, width, height) for partial capture
            add_cursor: Include cursor position indicator
            
        Returns:
            ScreenCapture object with base64 encoded image
        """
        import time
        start_time = time.time()
        
        # Capture screen
        if region:
            screenshot = pyautogui.screenshot(region=region)
        else:
            screenshot = pyautogui.screenshot()
        
        original_size = screenshot.size
        
        # Add cursor indicator if requested
        if add_cursor and not region:
            cursor_pos = pyautogui.position()
            draw = ImageDraw.Draw(screenshot)
            radius = 10
            draw.ellipse(
                [cursor_pos[0]-radius, cursor_pos[1]-radius,
                 cursor_pos[0]+radius, cursor_pos[1]+radius],
                outline='red', width=3
            )
        
        # Adaptive resizing
        if original_size[0] > self.target_width:
            aspect_ratio = original_size[1] / original_size[0]
            new_height = int(self.target_width * aspect_ratio)
            screenshot = screenshot.resize(
                (self.target_width, new_height),
                Image.Resampling.LANCZOS
            )
        
        # Compress to JPEG
        buffer = io.BytesIO()
        screenshot.save(buffer, format="JPEG", quality=self.jpeg_quality, optimize=True)
        buffer.seek(0)
        
        # Calculate compression ratio
        original_bytes = original_size[0] * original_size[1] * 3  # RGB
        compressed_bytes = len(buffer.getvalue())
        compression_ratio = compressed_bytes / original_bytes
        
        # Encode to base64
        image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        
        return ScreenCapture(
            image_base64=image_base64,
            width=screenshot.width,
            height=screenshot.height,
            compression_ratio=compression_ratio,
            timestamp=start_time
        )
    
    def get_screen_size(self) -> Tuple[int, int]:
        """Get current screen dimensions."""
        return self._screen_size
    
    def capture_element_region(
        self,
        x: int, y: int,
        width: int = 200,
        height: int = 200
    ) -> ScreenCapture:
        """Capture a specific UI element region."""
        region = (
            max(0, x - width // 2),
            max(0, y - height // 2),
            width,
            height
        )
        return self.capture_screenshot(region=region)
