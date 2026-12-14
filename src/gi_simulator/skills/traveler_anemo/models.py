"""旅行者·风的持久状态与显式输入。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, TRAVELERANEMO
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState

AbsorbedElement = Literal['cryo', 'pyro', 'hydro', 'electro']


class TravelerAnemoState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = TRAVELERANEMO
    source_id: CharacterId = TRAVELERANEMO.character_id
    skill_absorbed: AbsorbedElement | None = None
    burst_active: bool = False
    burst_absorbed: AbsorbedElement | None = None
    a4_on_cooldown: bool = False
    battle_managed: bool = False


class TravelerAnemoInputs(StrictModel):
    """显式输入：击败敌人标记（按帧战斗单目标模型不会自动触发，默认 False，用后消费）。"""
    enemy_defeated: bool = Field(default=False, strict=True)
    absorb_element: AbsorbedElement | None = None
