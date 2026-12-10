"""Canonical state for Haran Geppaku Futsu; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_WAVESPIKE


class HaranState(StrictModel):
    """``wavespike`` 为积累的波穗层数，``ripping`` 为生效中的波乱层数（0 表示未生效），``ready`` 为波穗间隔已结束。"""
    wavespike: int = Field(default=0, ge=0, le=MAX_WAVESPIKE, strict=True)
    ripping: int = Field(default=0, ge=0, le=MAX_WAVESPIKE, strict=True)
    ready: bool = Field(default=True, strict=True)
