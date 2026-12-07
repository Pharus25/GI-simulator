"""白雨心弦的装备状态。"""
from gi_simulator.models.base import StrictModel


class SilvershowerHeartstringsState(StrictModel):
    skill_stack: bool = False
    bond_stack: bool = False
    healing_stack: bool = False
    burst_cr_linger: bool = False

    @property
    def stacks(self) -> int:
        return int(self.skill_stack) + int(self.bond_stack) + int(self.healing_stack)
