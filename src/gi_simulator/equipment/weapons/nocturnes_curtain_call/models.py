"""Canonical state for Nocturne's Curtain Call; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class NocturnesState(StrictModel):
    """``wine_active``：丰饶海的神酒；``ready``：回能限频是否就绪。"""
    wine_active: bool = Field(default=False, strict=True)
    ready: bool = Field(default=True, strict=True)
