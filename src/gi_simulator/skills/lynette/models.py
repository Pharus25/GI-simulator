"""琳妮特的持久状态与显式输入。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, LYNETTE
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from gi_simulator.models.base import StrictModel

AbsorbedElement = Literal['cryo', 'pyro', 'hydro', 'electro']


class LynetteState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = LYNETTE
    source_id: CharacterId = LYNETTE.character_id
    a1_active: bool = False
    box_active: bool = False
    box_absorbed: AbsorbedElement | None = None
    a4_active: bool = False
    c6_active: bool = False
    battle_managed: bool = False


class LynetteInputs(StrictModel):
    skill_hit: bool = True
    drain_ticks: int = Field(default=0, strict=True, ge=0, le=4)
    absorb_element: AbsorbedElement | None = None
