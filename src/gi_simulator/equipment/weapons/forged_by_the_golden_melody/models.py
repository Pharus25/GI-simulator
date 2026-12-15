"""金律铸影持久状态模型。"""
from typing import Literal

from gi_simulator.models.base import StrictModel

MovementType = Literal['attack', 'em', 'stellar']


class ForgedByTheGoldenMelodyState(StrictModel):
    movement: MovementType | None = None
    contra_movement: MovementType | None = None
    contra_ready: bool = True
