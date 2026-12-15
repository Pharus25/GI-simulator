"""戍望谣歌的装备状态。"""
from gi_simulator.models.base import StrictModel


class SongOfTheVigilState(StrictModel):
    ready: bool = True
    atk_active: bool = False
