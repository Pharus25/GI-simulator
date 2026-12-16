"""Canonical state for Tiny Miracle; no clock."""
from typing import Literal

from gi_simulator.models.base import StrictModel


class TinyMiracleState(StrictModel):
    """``element``：四件套抗性提升当前作用的元素；None 表示未生效（也不在冷却中）。"""
    element: Literal['pyro', 'hydro', 'electro', 'cryo', 'anemo', 'geo', 'dendro'] | None = None
