"""伊法 的持久状态与显式输入。"""
from typing import ClassVar
from enka.enums.gi import Element
from pydantic import Field, field_validator
from gi_simulator.catalog.characters import CharacterIdentity, IFA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel, parse_element
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import NIGHTSOUL_MAX


class IfaState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = IFA
    source_id: CharacterId = IFA.character_id
    blessing: bool = False
    nightsoul: float = Field(default=0.0, ge=0.0, le=NIGHTSOUL_MAX, allow_inf_nan=False)
    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    skill_particles_done: bool = False
    a4_em: bool = False
    c4_em: bool = False


class IfaInputs(StrictModel):
    sedation_element: Element | None = None

    @field_validator('sedation_element', mode='before')
    @classmethod
    def _parse_element(cls, value):
        return None if value is None else parse_element(value)
