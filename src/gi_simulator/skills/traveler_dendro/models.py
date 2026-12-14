"""旅行者（草）的持久状态与显式输入。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, TRAVELERDENDRO
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState

TransfigElement = Literal['hydro', 'electro', 'pyro']


class TravelerDendroState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = TRAVELERDENDRO
    source_id: CharacterId = TRAVELERDENDRO.character_id
    lamp_active: bool = False
    lamp_transfig: TransfigElement | None = None
    lotuslight_stacks: int = Field(default=0, strict=True, ge=0, le=10)
    a1_target_id: CharacterId | None = None
    c6_target_id: CharacterId | None = None
    battle_managed: bool = False


class TravelerDendroInputs(StrictModel):
    skill_hit: bool = True
    transfig_element: TransfigElement | None = None
    lotuslight_stacks: int = Field(default=1, strict=True, ge=0, le=10)
    on_field_in_lamp: bool = True
