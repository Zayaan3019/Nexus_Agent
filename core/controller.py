"""
Production-grade desktop controller with safety mechanisms and retry logic.
"""
import time
import logging
from typing import Optional, Tuple
try:
    import pyautogui
    _HAS_PYAUTOGUI = True
except Exception:  # pragma: no cover - environment dependent
    pyautogui = None
    _HAS_PYAUTOGUI = False

try:
    from tenacity import retry, stop_after_attempt, wait_exponential
    _HAS_TENACITY = True
except Exception:  # pragma: no cover - environment dependent
    _HAS_TENACITY = False

    # Provide a minimal retry decorator fallback that just calls the function.
    def retry(*args, **kwargs):
        def _decorator(func):
            return func
        return _decorator
    def stop_after_attempt(n):
        return None
    def wait_exponential(*args, **kwargs):
        return None
from .observability import ActionLogger


logger = logging.getLogger(__name__)


class OSController:
    """Safe and robust desktop automation controller."""
    
    def __init__(
        self,
        enable_failsafe: bool = True,
        action_delay: float = 0.5,
        typing_interval: float = 0.05
    ):
        if not _HAS_PYAUTOGUI:
            raise ImportError(
                "pyautogui is required for OSController but is not installed or not available in this environment."
            )
        pyautogui.FAILSAFE = enable_failsafe
        pyautogui.PAUSE = action_delay
        self.typing_interval = typing_interval
        self.screen_width, self.screen_height = pyautogui.size()
        self.action_logger = ActionLogger()
        
        # Safety thresholds
        self.max_consecutive_failures = 3
        self.consecutive_failures = 0
        
        logger.info(
            f"OSController initialized: screen={self.screen_width}x{self.screen_height}, "
            f"failsafe={enable_failsafe}"
        )
    
    def _validate_coords(self, x: int, y: int) -> Tuple[int, int]:
        """Validate and clamp coordinates to screen bounds."""
        x = max(0, min(x, self.screen_width - 1))
        y = max(0, min(y, self.screen_height - 1))
        return x, y
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=5),
        reraise=True
    )
    def click_at(
        self,
        x: int,
        y: int,
        button: str = 'left',
        clicks: int = 1,
        reason: str = ""
    ) -> bool:
        """
        Perform a mouse click with validation and retry.
        
        Args:
            x: X coordinate
            y: Y coordinate
            button: 'left', 'right', or 'middle'
            clicks: Number of clicks (1 for single, 2 for double)
            reason: Human-readable reason for logging
            
        Returns:
            True if successful
        """
        try:
            x, y = self._validate_coords(x, y)
            
            # Move to position first
            pyautogui.moveTo(x, y, duration=0.2)
            time.sleep(0.1)
            
            # Perform click
            pyautogui.click(x, y, clicks=clicks, button=button)
            
            self.action_logger.log_action(
                action_type="click",
                details={
                    "coordinates": [x, y],
                    "button": button,
                    "clicks": clicks,
                    "reason": reason
                },
                success=True
            )
            
            self.consecutive_failures = 0
            logger.info(f"Click at ({x}, {y}): {reason}")
            return True
            
        except Exception as e:
            self.consecutive_failures += 1
            self.action_logger.log_action(
                action_type="click",
                details={"coordinates": [x, y], "reason": reason},
                success=False,
                error=str(e)
            )
            logger.error(f"Click failed at ({x}, {y}): {e}")
            
            if self.consecutive_failures >= self.max_consecutive_failures:
                logger.critical("Max consecutive failures reached. Stopping agent.")
                raise
            
            raise
    
    @retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=1, max=3))
    def type_text(
        self,
        text: str,
        press_enter: bool = True,
        reason: str = ""
    ) -> bool:
        """
        Type text with optional Enter key press.
        
        Args:
            text: Text to type
            press_enter: Whether to press Enter after typing
            reason: Human-readable reason for logging
            
        Returns:
            True if successful
        """
        try:
            # Sanitize text
            text = str(text).strip()
            
            if not text:
                logger.warning("Empty text provided for typing")
                return False
            
            # Type with interval
            pyautogui.write(text, interval=self.typing_interval)
            
            if press_enter:
                time.sleep(0.1)
                pyautogui.press('enter')
            
            self.action_logger.log_action(
                action_type="type",
                details={
                    "text": text[:100],  # Limit logged text length
                    "press_enter": press_enter,
                    "reason": reason
                },
                success=True
            )
            
            self.consecutive_failures = 0
            logger.info(f"Typed text: {text[:50]}... ({reason})")
            return True
            
        except Exception as e:
            self.consecutive_failures += 1
            self.action_logger.log_action(
                action_type="type",
                details={"text": text[:100], "reason": reason},
                success=False,
                error=str(e)
            )
            logger.error(f"Type failed: {e}")
            raise
    
    def scroll(
        self,
        direction: str = "down",
        amount: int = 3,
        reason: str = ""
    ) -> bool:
        """
        Scroll the screen.
        
        Args:
            direction: 'up' or 'down'
            amount: Number of scroll units
            reason: Human-readable reason
            
        Returns:
            True if successful
        """
        try:
            scroll_amount = amount if direction == "down" else -amount
            pyautogui.scroll(scroll_amount)
            
            self.action_logger.log_action(
                action_type="scroll",
                details={
                    "direction": direction,
                    "amount": amount,
                    "reason": reason
                },
                success=True
            )
            
            logger.info(f"Scrolled {direction} by {amount}: {reason}")
            return True
            
        except Exception as e:
            self.action_logger.log_action(
                action_type="scroll",
                details={"direction": direction, "amount": amount, "reason": reason},
                success=False,
                error=str(e)
            )
            logger.error(f"Scroll failed: {e}")
            return False
    
    def hotkey(self, *keys: str, reason: str = "") -> bool:
        """Execute keyboard shortcut (e.g., 'ctrl', 'c' for copy)."""
        try:
            pyautogui.hotkey(*keys)
            self.action_logger.log_action(
                action_type="hotkey",
                details={"keys": list(keys), "reason": reason},
                success=True
            )
            logger.info(f"Hotkey executed: {'+'.join(keys)} ({reason})")
            return True
        except Exception as e:
            logger.error(f"Hotkey failed: {e}")
            return False
