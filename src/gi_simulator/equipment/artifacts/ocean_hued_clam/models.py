"""Canonical state for Ocean-Hued Clam; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_RECORD


class OceanHuedClamState(StrictModel):
    """海染泡沫：是否存在、是否在 3.5 秒产生间隔内，以及记录的回复量。"""
    bubble: bool = Field(default=False, strict=True)
    ready: bool = Field(default=True, strict=True)
    recorded: float = Field(default=0, ge=0, le=MAX_RECORD, allow_inf_nan=False)
