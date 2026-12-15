"""木棉之环：施放时算定的普通攻击增伤与激活状态。"""
from pydantic import Field

from gi_simulator.models.base import StrictModel


class RingOfYaxcheState(StrictModel):
    active: bool = False
    bonus: float = Field(default=0.0, ge=0.0, allow_inf_nan=False)
