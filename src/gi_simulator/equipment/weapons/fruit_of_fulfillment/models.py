"""盈满之实：层数与 0.3 秒触发间隔状态。"""
from pydantic import Field

from gi_simulator.models.base import StrictModel


class FruitOfFulfillmentState(StrictModel):
    """盈满之实持久状态：当前「盈缺」层数与 0.3 秒间隔状态。"""

    stacks: int = Field(default=0, ge=0, le=5)
    icd_active: bool = False
