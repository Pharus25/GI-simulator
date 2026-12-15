"""纯水流华的装备状态。"""
from pydantic import Field

from gi_simulator.models.base import StrictModel


class FlowingPurityState(StrictModel):
    """纯水流华持久状态：冷却就绪标记、契约激活标记与累计清除量。"""

    ready: bool = True
    bond_active: bool = False
    collected_debt: float = Field(default=0.0, ge=0.0)
