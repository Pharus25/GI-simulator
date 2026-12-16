"""神射手之誓的显式输入与逐段输入模型。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class SharpshootersOathInputs(StrictModel):
    """本次命中是否命中要害（默认 False）。"""
    weak_point_hit: bool = Field(default=False, strict=True)
