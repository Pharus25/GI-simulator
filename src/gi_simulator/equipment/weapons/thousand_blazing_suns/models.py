"""Canonical state for A Thousand Blazing Suns; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class AThousandBlazingSunsState(StrictModel):
    active: bool = Field(default=False, strict=True)
    extensions: int = Field(default=0, ge=0, le=3, strict=True)
    ready: bool = Field(default=True, strict=True)
    extend_ready: bool = Field(default=True, strict=True)
