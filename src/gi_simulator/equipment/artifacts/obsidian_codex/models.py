"""Canonical state for Obsidian Codex; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class ObsidianCodexState(StrictModel):
    consumed: float = Field(default=0, ge=0, allow_inf_nan=False)
    crit: bool = Field(default=False, strict=True)
    ready: bool = Field(default=True, strict=True)
