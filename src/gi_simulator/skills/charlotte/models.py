"""夏洛蒂的持久状态与显式输入。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CHARLOTTE, CharacterIdentity
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from gi_simulator.models.base import StrictModel


class CharlotteState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = CHARLOTTE
    source_id: CharacterId = CHARLOTTE.character_id
    mark: Literal['snappy', 'focused'] | None = None
    c4_energy_count: int = Field(default=0, strict=True, ge=0, le=5)
    verification_targets: list[CharacterId] = Field(default_factory=list)


class CharlotteInputs(StrictModel):
    skill_targets: int = Field(default=1, strict=True, ge=1)
