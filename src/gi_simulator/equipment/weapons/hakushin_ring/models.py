"""白辰之环：按元素记录 1 秒内置冷却状态。"""
from pydantic import Field

from gi_simulator.models.base import StrictModel


class HakushinRingState(StrictModel):
    """白辰之环持久状态：当前处于 1 秒内置冷却中的元素名列表。"""

    icd_elements: list[str] = Field(default_factory=list)
