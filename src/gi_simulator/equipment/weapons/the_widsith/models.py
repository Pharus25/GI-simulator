"""Canonical state for The Widsith; no clock."""
from typing import Literal
from pydantic import Field
from gi_simulator.models.base import StrictModel


class TheWidsithState(StrictModel):
    """``theme`` 为生效中的主题曲；``ready`` 为三十秒冷却。"""
    theme: Literal['recitative', 'aria', 'interlude'] | None = None
    ready: bool = Field(default=True, strict=True)
