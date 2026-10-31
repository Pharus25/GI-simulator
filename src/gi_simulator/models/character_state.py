"""Ownership validation shared by states tied to a particular character."""
from typing import ClassVar
from pydantic import field_validator
from .base import StrictModel
from gi_simulator.catalog.characters import CharacterIdentity
from gi_simulator.catalog.references import CharacterId


class OwnedCharacterState(StrictModel):
    owner: ClassVar[CharacterIdentity]
    source_id: CharacterId

    @field_validator('source_id')
    @classmethod
    def validate_owner(cls, value):
        if value != cls.owner.character_id:
            raise ValueError(f'Character state source must belong to {cls.owner.key}')
        return value
