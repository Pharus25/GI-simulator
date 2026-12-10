"""Canonical state for Nymph's Dream; no clock."""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class NymphsDreamState(StrictModel):
    """五种攻击来源各自的一层镜中水仙。"""
    normal: bool = Field(default=False, strict=True)
    charged: bool = Field(default=False, strict=True)
    plunge: bool = Field(default=False, strict=True)
    skill: bool = Field(default=False, strict=True)
    burst: bool = Field(default=False, strict=True)

    @property
    def stacks(self):
        return min(3, self.normal + self.charged + self.plunge + self.skill + self.burst)
