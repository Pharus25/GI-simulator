"""以理服人的装备状态。"""
from gi_simulator.models.base import StrictModel


class DebateClubState(StrictModel):
    active: bool = False
    ready: bool = True
