"""信使的显式输入与逐段输入模型。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class MessengerInputs(StrictModel):
    """要害命中标记（默认 False）与冷却就绪状态（``ready``）。"""
    weak_point_hit: bool = Field(default=False, strict=True)
    ready: bool | None = None
