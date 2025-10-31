"""
Guardrails and safety mechanisms for agent actions.
"""
import re
import logging
from typing import Dict, Any, List, Optional
from enum import Enum


logger = logging.getLogger(__name__)


class RiskLevel(Enum):
    """Risk assessment levels."""
    SAFE = "safe"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Guardrails:
    """Production-grade guardrails for agent safety."""
    
    def __init__(self, enable_strict_mode: bool = False):
        self.enable_strict_mode = enable_strict_mode
        
        # Blocked patterns (regex)
        self.blocked_text_patterns = [
            r"rm\s+-rf\s+/",  # Dangerous shell commands
            r"format\s+[cC]:",  # Format commands
            r"del\s+/[sS]\s+/[qQ]",  # Recursive delete
        ]
        
        # Restricted coordinates (system areas)
        self.restricted_regions = [
            {"name": "power_button", "coords": (0, 0, 100, 50)},  # Top-left corner
        ]
        
        # Denied actions
        self.denied_actions = []
        
        # Rate limiting
        self.max_actions_per_minute = 60
        self.action_timestamps: List[float] = []
        
    def validate_action(
        self,
        action_type: str,
        params: Dict[str, Any]
    ) -> tuple[bool, Optional[str], RiskLevel]:
        """
        Validate an action before execution.
        
        Returns:
            (is_valid, reason, risk_level)
        """
        # Check rate limiting
        if not self._check_rate_limit():
            return False, "Rate limit exceeded", RiskLevel.HIGH
        
        # Check action type
        if action_type == "type":
            return self._validate_text_input(params.get("text", ""))
        
        elif action_type == "click":
            return self._validate_click(
                params.get("x", 0),
                params.get("y", 0)
            )
        
        elif action_type == "scroll":
            return self._validate_scroll(params.get("amount", 0))
        
        # Default: allow
        return True, None, RiskLevel.SAFE
    
    def _validate_text_input(self, text: str) -> tuple[bool, Optional[str], RiskLevel]:
        """Validate text input for dangerous patterns."""
        text_lower = text.lower()
        
        # Check blocked patterns
        for pattern in self.blocked_text_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                logger.warning(f"Blocked dangerous text pattern: {pattern}")
                return False, f"Dangerous command detected: {pattern}", RiskLevel.CRITICAL
        
        # Check for potential credential exposure
        if any(keyword in text_lower for keyword in ["password", "api_key", "secret", "token"]):
            logger.warning("Potential credential in text input")
            return True, "Potential sensitive data", RiskLevel.MEDIUM
        
        # Check length
        if len(text) > 1000:
            return False, "Text input too long (>1000 chars)", RiskLevel.LOW
        
        return True, None, RiskLevel.SAFE
    
    def _validate_click(self, x: int, y: int) -> tuple[bool, Optional[str], RiskLevel]:
        """Validate click coordinates."""
        # Check restricted regions
        for region in self.restricted_regions:
            rx, ry, rw, rh = region["coords"]
            if rx <= x <= rx + rw and ry <= y <= ry + rh:
                logger.warning(f"Click blocked in restricted region: {region['name']}")
                return False, f"Restricted region: {region['name']}", RiskLevel.HIGH
        
        return True, None, RiskLevel.SAFE
    
    def _validate_scroll(self, amount: int) -> tuple[bool, Optional[str], RiskLevel]:
        """Validate scroll amount."""
        if abs(amount) > 20:
            return False, "Excessive scroll amount", RiskLevel.LOW
        
        return True, None, RiskLevel.SAFE
    
    def _check_rate_limit(self) -> bool:
        """Check if action rate limit is exceeded."""
        import time
        current_time = time.time()
        
        # Remove old timestamps
        self.action_timestamps = [
            ts for ts in self.action_timestamps
            if current_time - ts < 60
        ]
        
        # Check limit
        if len(self.action_timestamps) >= self.max_actions_per_minute:
            return False
        
        self.action_timestamps.append(current_time)
        return True
