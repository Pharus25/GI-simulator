"""终末嗟叹之诗 的装备状态；无时钟。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import SIGILS_TO_TRIGGER


class ElegyForTheEndState(StrictModel):
    """``sigils`` 为追思之符；``sigil_ready`` 为 0.2 秒限频，``cooling`` 为 20 秒冷却。"""
    sigils: int = Field(default=0, ge=0, lt=SIGILS_TO_TRIGGER, strict=True)
    sigil_ready: bool = Field(default=True, strict=True)
    cooling: bool = Field(default=False, strict=True)
