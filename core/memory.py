"""
Memory and context management for multi-step reasoning.
"""
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from dataclasses import dataclass, asdict
from collections import deque


@dataclass
class ActionMemory:
    """Single action memory entry."""
    step: int
    action_type: str
    details: Dict[str, Any]
    reasoning: str
    timestamp: str
    success: bool
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class MemoryManager:
    """Manages agent memory with sliding window and summarization."""
    
    def __init__(self, max_history: int = 20, summary_threshold: int = 15):
        self.max_history = max_history
        self.summary_threshold = summary_threshold
        self.history: deque = deque(maxlen=max_history)
        self.summary: Optional[str] = None
        
    def add_action(
        self,
        step: int,
        action_type: str,
        details: Dict[str, Any],
        reasoning: str,
        success: bool = True
    ):
        """Add action to memory."""
        memory = ActionMemory(
            step=step,
            action_type=action_type,
            details=details,
            reasoning=reasoning,
            timestamp=datetime.now().isoformat(),
            success=success
        )
        self.history.append(memory)
        
        # Trigger summarization if needed
        if len(self.history) >= self.summary_threshold:
            self._create_summary()
    
    def _create_summary(self):
        """Create summary of old memories."""
        if len(self.history) < self.summary_threshold:
            return
        
        # Take first half of history for summarization
        to_summarize = list(self.history)[:len(self.history)//2]
        
        summary_parts = []
        for mem in to_summarize:
            summary_parts.append(
                f"Step {mem.step}: {mem.action_type} - {mem.reasoning}"
            )
        
        self.summary = "Previous actions summary:\n" + "\n".join(summary_parts)
    
    def get_context(self) -> str:
        """Get formatted context for prompt."""
        context_parts = []
        
        if self.summary:
            context_parts.append(self.summary)
            context_parts.append("\n--- Recent Actions ---")
        
        for mem in self.history:
            status = "✓" if mem.success else "✗"
            context_parts.append(
                f"{status} Step {mem.step} [{mem.action_type}]: {mem.reasoning}"
            )
        
        return "\n".join(context_parts) if context_parts else "No previous actions."
    
    def get_last_action(self) -> Optional[ActionMemory]:
        """Get the most recent action."""
        return self.history[-1] if self.history else None
    
    def clear(self):
        """Clear all memory."""
        self.history.clear()
        self.summary = None
    
    def export_to_json(self) -> str:
        """Export history to JSON."""
        return json.dumps([mem.to_dict() for mem in self.history], indent=2)
