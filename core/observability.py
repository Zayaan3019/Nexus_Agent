"""
Observability and monitoring for production deployment.
"""
import logging
import json
import time
from typing import Dict, Any, Optional
from datetime import datetime
from dataclasses import dataclass, field
from collections import defaultdict
import threading


@dataclass
class Metrics:
    """Agent performance metrics."""
    total_actions: int = 0
    successful_actions: int = 0
    failed_actions: int = 0
    total_steps: int = 0
    total_duration: float = 0.0
    action_counts: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    error_counts: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    
    def success_rate(self) -> float:
        """Calculate success rate."""
        if self.total_actions == 0:
            return 0.0
        return self.successful_actions / self.total_actions
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "total_actions": self.total_actions,
            "successful_actions": self.successful_actions,
            "failed_actions": self.failed_actions,
            "success_rate": round(self.success_rate(), 3),
            "total_steps": self.total_steps,
            "total_duration": round(self.total_duration, 2),
            "action_counts": dict(self.action_counts),
            "error_counts": dict(self.error_counts)
        }


class ActionLogger:
    """Thread-safe action logger with metrics."""
    
    def __init__(self, log_file: Optional[str] = None):
        self.log_file = log_file
        self.metrics = Metrics()
        self._lock = threading.Lock()
        
        # Setup logger
        self.logger = logging.getLogger("nexus.actions")
        if log_file:
            handler = logging.FileHandler(log_file)
            handler.setFormatter(
                logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            )
            self.logger.addHandler(handler)
    
    def log_action(
        self,
        action_type: str,
        details: Dict[str, Any],
        success: bool = True,
        error: Optional[str] = None
    ):
        """Log an action with metrics update."""
        with self._lock:
            self.metrics.total_actions += 1
            self.metrics.action_counts[action_type] += 1
            
            if success:
                self.metrics.successful_actions += 1
            else:
                self.metrics.failed_actions += 1
                if error:
                    self.metrics.error_counts[error] += 1
            
            log_entry = {
                "timestamp": datetime.now().isoformat(),
                "action_type": action_type,
                "details": details,
                "success": success,
                "error": error
            }
            
            if self.log_file:
                self.logger.info(json.dumps(log_entry))
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get current metrics."""
        with self._lock:
            return self.metrics.to_dict()
    
    def reset_metrics(self):
        """Reset all metrics."""
        with self._lock:
            self.metrics = Metrics()


class PerformanceMonitor:
    """Monitor agent performance in real-time."""
    
    def __init__(self):
        self.step_start_times: Dict[int, float] = {}
        self.step_durations: Dict[int, float] = {}
    
    def start_step(self, step: int):
        """Mark step start time."""
        self.step_start_times[step] = time.time()
    
    def end_step(self, step: int):
        """Mark step end time and calculate duration."""
        if step in self.step_start_times:
            duration = time.time() - self.step_start_times[step]
            self.step_durations[step] = duration
            return duration
        return 0.0
    
    def get_average_step_time(self) -> float:
        """Get average step duration."""
        if not self.step_durations:
            return 0.0
        return sum(self.step_durations.values()) / len(self.step_durations)
