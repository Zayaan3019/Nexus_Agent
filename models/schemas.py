"""
Pydantic schemas for action validation.
"""
from pydantic import BaseModel, Field, validator
from typing import Literal, Optional


class ClickAction(BaseModel):
    """Click action schema."""
    action: Literal["click"]
    x: int = Field(..., ge=0, description="X coordinate")
    y: int = Field(..., ge=0, description="Y coordinate")
    button: Literal["left", "right", "middle"] = "left"
    clicks: int = Field(1, ge=1, le=3, description="Number of clicks")
    
    @validator('x', 'y')
    def validate_coords(cls, v):
        if v < 0 or v > 10000:  # Reasonable screen bounds
            raise ValueError(f"Coordinate {v} out of bounds")
        return v


class TypeAction(BaseModel):
    """Type text action schema."""
    action: Literal["type"]
    text: str = Field(..., min_length=1, max_length=1000)
    press_enter: bool = True
    
    @validator('text')
    def validate_text(cls, v):
        if not v.strip():
            raise ValueError("Text cannot be empty")
        return v


class ScrollAction(BaseModel):
    """Scroll action schema."""
    action: Literal["scroll"]
    direction: Literal["up", "down"] = "down"
    amount: int = Field(3, ge=1, le=20, description="Scroll amount")


class DoneAction(BaseModel):
    """Task completion action."""
    action: Literal["done"]
    summary: str = Field(..., description="Summary of completed task")


class HotkeyAction(BaseModel):
    """Hotkey action schema."""
    action: Literal["hotkey"]
    keys: list[str] = Field(..., min_items=1, max_items=4)
